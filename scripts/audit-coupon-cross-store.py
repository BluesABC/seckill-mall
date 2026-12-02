"""单个已收敛活动的跨存储只读汇总；前后采样变化或仍有在途结果时不判通过。"""
import argparse,json,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--database',required=True);p.add_argument('--prefix',required=True);p.add_argument('--campaign',required=True,type=int)
# 容器名可覆盖：隔离演练默认support-lab，日常栈为seckill-mall-stack。
p.add_argument('--redis-container',default='seckill-mall-support-lab-redis-1');p.add_argument('--mysql-container',default='seckill-mall-support-lab-mysql-1');a=p.parse_args()
if not re.fullmatch(r'[A-Za-z0-9_]+',a.database) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',a.prefix) or a.campaign<1:raise SystemExit('Invalid audit identity')
report=ROOT/'tests/reports/wsl/coupons-cross-store.json'
report.write_text(json.dumps({'passed':False,'status':'RUNNING'}))
def run(cmd,source=None):
 r=subprocess.run(cmd,input=source,text=True,capture_output=True,timeout=60)
 if r.returncode:raise RuntimeError('DEPENDENCY_COMMAND_FAILED')
 return r.stdout.strip()
key=a.prefix+':coupon:{'+str(a.campaign)+'}:ledger'
def redis_snapshot():
 script=(ROOT/'scripts/coupon-ledger-audit.lua').read_text()
 raw=run(['docker','exec',a.redis_container,'redis-cli','--raw','EVAL',script,'1',key,'10000','requests'])
 return json.loads(raw)
try:
 before=redis_snapshot()
 query=f'''USE `{a.database}`;
 SET TRANSACTION ISOLATION LEVEL REPEATABLE READ;
 START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY;
 SELECT r.epoch,r.initial_count,c.issued_count,
 (SELECT COUNT(*) FROM user_coupons u WHERE u.campaign_id=c.id),
 (SELECT COUNT(*) FROM coupon_reservation_results x WHERE x.campaign_id=c.id AND x.state='SUCCEEDED'),
 (SELECT COUNT(*) FROM coupon_reservation_results x WHERE x.campaign_id=c.id AND x.mirrored=0)
 FROM coupon_flash_runtime r JOIN coupon_campaigns c ON c.id=r.campaign_id WHERE c.id={a.campaign};
 SELECT JSON_OBJECT('requestId',request_id,'reservationId',reservation_id,'userId',CAST(user_id AS CHAR),'epoch',epoch,'state',state,'userCouponId',user_coupon_id,'failureCode',failure_code) FROM coupon_reservation_results WHERE campaign_id={a.campaign};
 COMMIT;'''
 raw=run(['docker','exec','-i',a.mysql_container,'sh','-c','MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql -u root --batch --skip-column-names'],query)
 records=raw.splitlines()
 epoch,initial,issued,wallet,succeeded,unmirrored=records[0].split('\t')
 terminal={r['requestId']:r for r in map(json.loads,records[1:])}
 after=redis_snapshot()
 redis_epoch=run(['docker','exec',a.redis_container,'redis-cli','--raw','HGET',key,'epoch'])
 requests=after.pop('requests',{})
 earlier_requests=before.pop('requests',{})
 stable=before==after and earlier_requests==requests
 mismatches=0
 if set(terminal)!=set(requests):mismatches+=1
 for request_id,row in terminal.items():
  cached=json.loads(requests.get(request_id,'{}'))
  if any((cached.get(field) or '')!=(row.get(field) or '') for field in ('requestId','reservationId','userId','epoch','state','userCouponId','failureCode')):mismatches+=1
 converged=stable and after['processing']==0 and int(unmirrored)==0
 passed=mismatches==0 and converged and after['passed'] and epoch==redis_epoch and int(initial)==after['initial'] and int(issued)==int(wallet)==int(succeeded)==after['succeeded']
 result={'passed':passed,'database':a.database,'campaign':a.campaign,'readOnly':True,'reservationMismatches':mismatches,'reservationsChecked':len(terminal),'stableCounters':stable,'converged':converged,'redis':after,'mysql':{'initial':int(initial),'issued':int(issued),'wallet':int(wallet),'succeeded':int(succeeded),'unmirrored':int(unmirrored)},'scope':'quiescent campaign aggregate and reservation comparison; not an atomic distributed snapshot'}
except Exception as error:result={'passed':False,'status':'EXECUTION_FAILED','errorType':type(error).__name__}
report.write_text(json.dumps(result,indent=2));print(json.dumps(result));raise SystemExit(0 if result['passed'] else 1)
