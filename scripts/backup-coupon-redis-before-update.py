"""更新前只读确认主节点并导出一致RDB；不清卷、不切主、不改库存。"""
import hashlib,json,os,subprocess,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
directory=Path.home()/'.local/state/seckill-mall/redis-backups'
directory.mkdir(parents=True,exist_ok=True,mode=0o700);os.chmod(directory,0o700)
report=ROOT/'tests/reports/wsl/coupons-redis-preupdate-backup.json'
report.write_text(json.dumps({'passed':False,'status':'RUNNING'}))
def run(args):return subprocess.run(args,capture_output=True,text=True,check=True,timeout=90).stdout.strip()
def primary():
 votes=[run(['docker','exec',f'seckill-mall-stack-sentinel-{i}-1','redis-cli','-p','26379','--raw','SENTINEL','get-master-addr-by-name','mall-redis']).splitlines() for i in (1,2)]
 assert votes[0]==votes[1] and votes[0][1]=='6379','Sentinel quorum differs'
 return votes[0][0]
container=None;temporary='/tmp/coupon-backup-'+uuid.uuid4().hex+'.rdb'
try:
 address=primary()
 nodes={'172.30.85.201':'seckill-mall-stack-redis-1','172.30.85.202':'seckill-mall-stack-redis-replica-1','172.30.85.203':'seckill-mall-stack-redis-replica-2-1'}
 container=nodes[address]
 assert run(['docker','exec',container,'redis-cli','--raw','ROLE']).splitlines()[0]=='master','Role differs'
 run(['docker','exec',container,'redis-cli','--rdb',temporary])
 run(['docker','exec',container,'redis-check-rdb',temporary])
 expected=run(['docker','exec',container,'sha256sum',temporary]).split()[0]
 destination=directory/Path(temporary).name
 run(['docker','cp',container+':'+temporary,str(destination)]);os.chmod(destination,0o600)
 digest=hashlib.sha256(destination.read_bytes()).hexdigest()
 assert digest==expected and primary()==address,'Snapshot hash or primary changed'
 result={'passed':True,'primary':address,'sha256':digest,'bytes':destination.stat().st_size,'file':str(destination),'redisCheckRdb':True,'scope':'consistent point-in-time RDB; later writes not included; restore drill pending'}
except Exception as error:result={'passed':False,'errorType':type(error).__name__}
finally:
 if container:subprocess.run(['docker','exec',container,'rm','-f',temporary],capture_output=True,timeout=15)
report.write_text(json.dumps(result,indent=2));print(json.dumps(result));raise SystemExit(0 if result['passed'] else 1)
