"""真实support-lab卷在线快照→独立临时路径恢复；不覆盖活跃状态库，不发起业务写。"""
import base64
import json
import subprocess
from pathlib import Path

module=base64.b64encode(Path('src/support/maintenance.py').read_bytes()).decode()
program=r'''
import base64,json,sqlite3,tempfile,time,os,sys
from pathlib import Path
sys.path.insert(0,'/app')
import httpx
from agent import Agent
scope={'__name__':'maintenance_library'}
assert Path('/app/maintenance.py').read_bytes()==base64.b64decode(MODULE), 'deployed maintenance differs from worktree'
exec(compile(base64.b64decode(MODULE),'<maintenance>','exec'),scope)
started=time.monotonic()
with tempfile.TemporaryDirectory(prefix='support-restore-') as root:
    backup=Path(root)/'snapshot.sqlite'
    scope['backup']('/data/support.sqlite',backup)
    snapshot_ms=round((time.monotonic()-started)*1000,2)
    db=sqlite3.connect(backup)
    assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    assert db.execute("SELECT count(*) FROM pending WHERE state='PENDING'").fetchone()[0]==0
    session=db.execute('SELECT id,user_id FROM conversations WHERE id IN (SELECT session_id FROM turns) LIMIT 1').fetchone()
    assert session,'real history required'
    db.close()
    def identity(req):return httpx.Response(200,json={'userId':session[1]})
    restored=Agent(httpx.Client(base_url='http://identity',transport=httpx.MockTransport(identity)),model=object(),path=str(backup))
    history=restored.history(session[0],'Bearer '+'a'*64)
    assert history['turns']
    assert session[0] in {r['id'] for r in restored.list_sessions('Bearer '+'a'*64)['items']}
    restored.backend=httpx.Client(base_url='http://identity',transport=httpx.MockTransport(lambda req:httpx.Response(200,json={'userId':'other-owner'})))
    from fastapi import HTTPException
    try:
        restored.history(session[0],'Bearer '+'a'*64)
        raise AssertionError('ownership isolation lost during restore')
    except HTTPException as error:
        assert error.status_code==404
    assert backup.stat().st_mode & 0o777 == 0o600
    print(json.dumps({'integrity':'ok','history_restored':True,'pending_cancelled':True,'permissions':'0600','snapshot_ms':snapshot_ms,'validation_ms':round((time.monotonic()-started)*1000,2),'scope':'live SQLite snapshot, isolated restore, identity HTTP stub, no business writes'}))
'''.replace('MODULE',repr(module))
r=subprocess.run(['docker','exec','-i','seckill-mall-support-lab-support-1','python','-'],input=program,text=True,capture_output=True,check=True)
result=json.loads(r.stdout)
Path('tests/reports/wsl/support-restore-real.json').write_text(json.dumps(result,indent=2))
print('PASS real state snapshot and isolated restoration',result['snapshot_ms'],result['validation_ms'])
