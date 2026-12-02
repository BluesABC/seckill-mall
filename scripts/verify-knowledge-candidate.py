"""用隔离卷验证候选镜像首次初始化、重启保留与质量门禁，不触及业务卷。"""
import json
from pathlib import Path
import shlex
import subprocess

ROOT=Path(__file__).resolve().parents[1]
candidate=json.loads((ROOT/'tests/reports/KNOWLEDGE-production-candidate.json').read_text())
remote=r'''
import json,subprocess,sys,uuid
candidate=json.loads(sys.stdin.read());image=candidate['image'];volume='knowledge-rehearsal-'+uuid.uuid4().hex
subprocess.run(['docker','volume','create',volume],check=True,capture_output=True)
def run(code):
    r=subprocess.run(['docker','run','--rm','--network','none','--user','10001:10001','--mount','source='+volume+',target=/data','-e','MALL_SUPPORT_MODEL=deepseek-flash','--entrypoint','python',image,'-c',code],capture_output=True)
    if r.returncode:raise RuntimeError('ISOLATED_REHEARSAL_FAILED')
    return json.loads(r.stdout)
try:
    first=run("from start_support import bootstrap; from knowledge_lifecycle import digest; import json; bootstrap(); print(json.dumps({'hash':digest('/data/knowledge/current.sqlite')}))")
    second=run("from start_support import bootstrap; from knowledge_lifecycle import digest; import json; bootstrap(); print(json.dumps({'hash':digest('/data/knowledge/current.sqlite')}))")
    assert first==second and first['hash']==candidate['files']['knowledge.sqlite']
    backup=run("import os,json,shutil; os.environ['MALL_KNOWLEDGE_REQUIRE_VERIFIER']='0'; from agent import Agent; from maintenance import backup; a=Agent(); db=a.db(); c=db.__enter__(); c.execute(\"INSERT INTO conversations(id,user_id) VALUES('restore-fixture','fixture')\"); c.execute(\"INSERT INTO turns(session_id,user_text,response,created,knowledge_query) VALUES('restore-fixture','账号问题','{}',1,'账号问题')\"); db.__exit__(None,None,None); backup('/data/support.sqlite','/data/backup.sqlite'); shutil.copyfile('/data/knowledge/current.sqlite','/data/knowledge-backup.sqlite'); print(json.dumps({'backup':True}))")
    restored=run("import json,sqlite3; from maintenance import backup; from knowledge_lifecycle import publish_index,engine,digest; backup('/data/backup.sqlite','/data/restored.sqlite'); publish_index('/data/knowledge-backup.sqlite','/data/restored-knowledge','/app/knowledge-evaluation.json'); db=sqlite3.connect('/data/restored.sqlite'); assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'; assert db.execute('SELECT knowledge_query FROM turns').fetchone()[0]=='账号问题'; hits=engine().search('/data/restored-knowledge/current.sqlite','账号登录失效'); assert hits and hits[0]['id']=='shopping-help'; print(json.dumps({'restored':True,'hash':digest('/data/restored-knowledge/current.sqlite')}))")
    assert restored['hash']==first['hash']
    print(json.dumps({'isolated_bootstrap':True,'restart_preserves_index':True,'state_backup_restore':backup['backup'] and restored['restored'],'knowledge_backup_restore':True,'restored_query_verified':True,'index_sha256':first['hash'],'business_volume_touched':False,'image':image}))
finally:
    subprocess.run(['docker','volume','rm',volume],check=True,capture_output=True)
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','root@1.12.76.148','python3 -c '+shlex.quote(remote)],input=json.dumps(candidate).encode(),capture_output=True)
if r.returncode:raise RuntimeError('Candidate rehearsal failed; private logs withheld')
report=json.loads(r.stdout)
(ROOT/'tests/reports/KNOWLEDGE-production-rehearsal.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report))
