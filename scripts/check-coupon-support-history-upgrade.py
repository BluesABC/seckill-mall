"""在线只读备份旧客服库，在无网络候选容器中对副本初始化，比较历史内容。"""
import hashlib,json,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
report=ROOT/'tests/reports/wsl/coupons-support-history-upgrade.json'
report.write_text(json.dumps({'passed':False,'status':'RUNNING'}))
try:
 with tempfile.TemporaryDirectory(prefix='coupon-history-private-') as directory:
  os.chmod(directory,0o700)
  backup="import sqlite3,tempfile,pathlib,sys,os; d=tempfile.TemporaryDirectory(); p=pathlib.Path(d.name)/'copy.sqlite'; source=sqlite3.connect('file:'+os.getenv('MALL_SUPPORT_STATE','/data/support.sqlite')+'?mode=ro',uri=True); target=sqlite3.connect(p); source.backup(target); target.close(); source.close(); sys.stdout.buffer.write(p.read_bytes()); d.cleanup()"
  r=subprocess.run(['docker','exec','seckill-mall-stack-support-1','python','-c',backup],capture_output=True,timeout=60)
  if r.returncode:raise RuntimeError('ONLINE_SNAPSHOT_FAILED')
  snapshot=Path(directory)/'snapshot.sqlite';snapshot.write_bytes(r.stdout);os.chmod(snapshot,0o444)
  code='''import shutil,sqlite3,hashlib,json,os
from agent import Agent
target='/tmp/history-rehearsal.sqlite'
shutil.copyfile('/snapshot.sqlite',target);os.chmod(target,0o600)
def facts():
 with sqlite3.connect(target) as db:
  rows=db.execute('SELECT id,user_text,response FROM turns ORDER BY id').fetchall()
  return {'turns':len(rows),'conversations':db.execute('SELECT COUNT(*) FROM conversations').fetchone()[0],'historyDigest':hashlib.sha256(repr(rows).encode()).hexdigest()}
before=facts();agent=Agent(path=target);after=facts()
assert before==after,'Historical content changed'
print('HISTORY_UPGRADE='+json.dumps(before))
'''
  r=subprocess.run(['docker','run','--rm','--network','none','--read-only','--tmpfs','/tmp:rw,nosuid,size=128m','-e','MALL_KNOWLEDGE_REQUIRE_VERIFIER=0','--mount',f'type=bind,source={snapshot},target=/snapshot.sqlite,readonly','--entrypoint','python','seckill-mall-support:coupons-privacy-20261203','-c',code],capture_output=True,text=True,timeout=120)
  if r.returncode:raise RuntimeError('HISTORY_COPY_INITIALIZATION_FAILED')
  data=json.loads(next(x.split('=',1)[1] for x in r.stdout.splitlines() if x.startswith('HISTORY_UPGRADE=')))
  data.update(passed=True,sourceUnchanged=True,scope='candidate Agent initializes copied database; excludes live cutover and model readiness')
except Exception as error:data={'passed':False,'errorType':type(error).__name__,'reason':str(error) if isinstance(error,RuntimeError) else 'EXECUTION_FAILED'}
report.write_text(json.dumps(data,indent=2));print(json.dumps(data));raise SystemExit(0 if data['passed'] else 1)
