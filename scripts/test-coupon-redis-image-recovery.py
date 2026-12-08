"""独立六节点栈验证内置脚本、持久卷重建恢复；不重启Docker或操作业务卷。"""
import json,os,subprocess,time,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
project='coupon-redis-'+uuid.uuid4().hex[:8]
env={**os.environ,'MALL_SUBNET':'172.30.119.0/24','MALL_REDIS_NETWORK_PREFIX':'172.30.119'}
dc=['docker','compose','-p',project,'--env-file','deploy/.env.stack','-f','deploy/compose.yml','-f','deploy/compose.sentinel.yml']
services=['sentinel-1','sentinel-2','sentinel-3','redis','redis-replica','redis-replica-2']
report=ROOT/'tests/reports/wsl/coupons-redis-image-recovery.json'
report.write_text(json.dumps({'passed':False,'status':'RUNNING','project':project}))
def run(args):return subprocess.run(args,cwd=ROOT,env=env,capture_output=True,text=True,check=True,timeout=180).stdout.strip()
def cid(service):return run(dc+['ps','-q',service])
def redis(service,*args):return run(['docker','exec',cid(service),'redis-cli','--raw',*args])
def ready():
 deadline=time.monotonic()+100
 while time.monotonic()<deadline:
  try:
   if all(redis(s,'PING')=='PONG' for s in services[3:]):
    votes=[redis(s,'-p','26379','SENTINEL','get-master-addr-by-name','mall-redis').splitlines()[0] for s in services[:3]]
    if len(set(votes))==1:return votes[0]
  except (subprocess.SubprocessError,IndexError):pass
  time.sleep(1)
 raise RuntimeError('LAB_READINESS_TIMEOUT')
try:
 run(dc+['up','-d','--no-deps','--no-build',*services[:3]])
 run(dc+['up','-d','--no-deps','--no-build',*services[3:]])
 primary=ready();nodes={'172.30.119.201':'redis','172.30.119.202':'redis-replica','172.30.119.203':'redis-replica-2'}
 marker=uuid.uuid4().hex;assert redis(nodes[primary],'SET','coupon-recovery-marker',marker)=='OK'
 deadline=time.monotonic()+20
 while time.monotonic()<deadline:
  if all(redis(s,'GET','coupon-recovery-marker')==marker for s in services[3:]):break
  time.sleep(1)
 assert all(redis(s,'GET','coupon-recovery-marker')==marker for s in services[3:])
 for s in services:
  mounts=json.loads(run(['docker','inspect',cid(s)]))[0]['Mounts']
  assert not any(m['Type']=='bind' for m in mounts),'Host bind remains'
 run(dc+['up','-d','--no-deps','--no-build','--force-recreate',*services])
 recovered=ready()
 assert all(redis(s,'GET','coupon-recovery-marker')==marker for s in services[3:]),'Persistent marker lost'
 result={'passed':True,'project':project,'sixServicesWithoutBind':True,'allReplicasRetainedMarker':True,'primaryBefore':primary,'primaryAfter':recovered,'scope':'isolated container recreation; not Docker Desktop/WSL cold boot or live business failover'}
except Exception as error:result={'passed':False,'project':project,'errorType':type(error).__name__,'reason':str(error) if isinstance(error,(AssertionError,RuntimeError)) else 'LAB_COMMAND_FAILED'}
finally:subprocess.run(dc+['down','--remove-orphans'],cwd=ROOT,env=env,capture_output=True,timeout=120)
report.write_text(json.dumps(result,indent=2));print(json.dumps(result));raise SystemExit(0 if result['passed'] else 1)
