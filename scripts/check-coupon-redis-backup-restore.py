"""隔离Redis加载已校验RDB，绝不导入业务实例；过期键按恢复时刻正常淘汰。"""
import hashlib,json,subprocess,time,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
report=ROOT/'tests/reports/wsl/coupons-redis-backup-restore.json'
report.write_text(json.dumps({'passed':False,'status':'RUNNING'}))
name='coupon-rdb-restore-'+uuid.uuid4().hex[:10]
def run(args):return subprocess.run(args,capture_output=True,text=True,check=True,timeout=30).stdout.strip()
try:
 metadata=json.loads((ROOT/'tests/reports/wsl/coupons-redis-preupdate-backup.json').read_text())
 assert metadata['passed'],'Backup not verified'
 snapshot=Path(metadata['file']).resolve()
 assert snapshot.is_file() and hashlib.sha256(snapshot.read_bytes()).hexdigest()==metadata['sha256'],'Backup hash changed'
 run(['docker','run','-d','--name',name,'--network','none','--read-only','--user','1000:1000','--tmpfs','/tmp:rw,nosuid,size=32m','--mount',f'type=bind,source={snapshot},target=/restore/dump.rdb,readonly','--entrypoint','redis-server','seckill-mall-redis-sentinel:local','--dir','/restore','--dbfilename','dump.rdb','--port','0','--unixsocket','/tmp/restore.sock','--save','','--appendonly','no'])
 deadline=time.monotonic()+30
 while time.monotonic()<deadline:
  try:
   if run(['docker','exec',name,'redis-cli','-s','/tmp/restore.sock','PING'])=='PONG':break
  except subprocess.SubprocessError:pass
  time.sleep(1)
 else:raise RuntimeError('ISOLATED_RESTORE_NOT_READY')
 persistence=run(['docker','exec',name,'redis-cli','-s','/tmp/restore.sock','INFO','persistence'])
 assert 'loading:0' in persistence,'RDB still loading'
 keys=int(run(['docker','exec',name,'redis-cli','-s','/tmp/restore.sock','DBSIZE']))
 assert hashlib.sha256(snapshot.read_bytes()).hexdigest()==metadata['sha256'],'Source modified'
 result={'passed':True,'redisLoadedRdb':True,'db0KeysAtRestore':keys,'sourceHashUnchanged':True,'network':'none','businessInstanceChanged':False,'scope':'isolated RDB startup; not application rollback or full Sentinel recovery'}
except Exception as error:result={'passed':False,'errorType':type(error).__name__,'reason':str(error) if isinstance(error,(AssertionError,RuntimeError)) else 'RESTORE_DEPENDENCY_FAILED'}
finally:subprocess.run(['docker','rm','-f',name],capture_output=True,timeout=30)
report.write_text(json.dumps(result,indent=2));print(json.dumps(result));raise SystemExit(0 if result['passed'] else 1)
