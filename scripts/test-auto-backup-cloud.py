"""最新自动快照在云端容器私有临时副本恢复；不覆盖/data，不打印用户信息。"""
import json,shlex,subprocess
from pathlib import Path
inner=r'''
import json,sqlite3,sys,tempfile,pathlib,httpx
from agent import Agent
from fastapi import HTTPException
with tempfile.TemporaryDirectory() as directory:
 p=pathlib.Path(directory)/'restore.sqlite'
 with p.open('wb') as f:
  while True:
   chunk=sys.stdin.buffer.read(1024*1024)
   if not chunk:break
   f.write(chunk)
 with sqlite3.connect(p) as db:
  assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
  assert db.execute("SELECT count(*) FROM pending WHERE state='PENDING'").fetchone()[0]==0
  sample=db.execute('SELECT id,user_id FROM conversations WHERE id IN (SELECT session_id FROM turns) LIMIT 1').fetchone()
 assert sample
 client=httpx.Client(base_url='http://identity',transport=httpx.MockTransport(lambda req:httpx.Response(200,json={'userId':sample[1]})))
 restored=Agent(client,object(),str(p))
 assert restored.history(sample[0],'Bearer '+'a'*64)['turns']
 restored.backend=httpx.Client(base_url='http://identity',transport=httpx.MockTransport(lambda req:httpx.Response(200,json={'userId':'not-owner'})))
 try:restored.history(sample[0],'Bearer '+'a'*64);raise AssertionError('owner check bypassed')
 except HTTPException as e:assert e.status_code==404
print(json.dumps({'integrity':'ok','history_restored':True,'ownership_preserved':True,'pending_cancelled':True}))
'''
remote=r'''
import json,pathlib,subprocess,sys
p=sorted(pathlib.Path('/var/lib/seckill-mall-support-backups').glob('support-*.sqlite'))[-1]
assert p.stat().st_mode & 0o777 == 0o600
code=json.loads(sys.stdin.read())['code']
with p.open('rb') as f:
 r=subprocess.run(['docker','exec','-i','seckill-mall-cloud-support-1','python','-c',code],stdin=f,capture_output=True)
if r.returncode:raise RuntimeError('isolated automatic snapshot restore failed')
result=json.loads(r.stdout);result.update(backup_name=p.name,mode='0600',active_database_modified=False)
print(json.dumps(result))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','root@1.12.76.148','python3 -c '+shlex.quote(remote)],input=json.dumps({'code':inner}).encode(),capture_output=True)
if r.returncode:raise RuntimeError('automatic backup restore verification failed')
result=json.loads(r.stdout);Path('tests/reports/SUPPORT-cloud-auto-backup-restore.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
