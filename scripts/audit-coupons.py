"""在指定MySQL容器执行只读优惠券快照对账，不输出凭据、不修改业务数据。"""
import argparse,json,platform,subprocess,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--database',required=True);p.add_argument('--container',default='seckill-mall-support-lab-mysql-1');a=p.parse_args()
if platform.system()!='Linux':raise SystemExit('WSL/Linux required')
if not a.database.replace('_','').isalnum():raise SystemExit('Invalid database name')
query='USE `'+a.database+'`;\n'+(ROOT/'scripts/sql/coupon-audit.sql.txt').read_text(encoding='utf-8')
report=ROOT/'tests/reports/wsl/coupons-audit.json'
def fail(reason,code=2):
    report.write_text(json.dumps({'passed':False,'status':'EXECUTION_FAILED','database':a.database,'readOnly':True,'reason':reason}),encoding='utf-8')
    raise SystemExit(reason)
report.write_text(json.dumps({'passed':False,'status':'RUNNING','database':a.database}),encoding='utf-8')
if shutil.which('docker') is None:fail('DOCKER_CLI_MISSING_IN_WSL')
try:
    dependency=subprocess.run(['docker','inspect','--format','{{.State.Running}}',a.container],capture_output=True,text=True,timeout=20)
except subprocess.TimeoutExpired:fail('DOCKER_INSPECT_TIMEOUT')
if dependency.returncode or dependency.stdout.strip()!='true':fail('MYSQL_CONTAINER_UNAVAILABLE')
try:
    r=subprocess.run(['docker','exec','-i',a.container,'sh','-c','MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql -u root --batch --skip-column-names'],input=query,text=True,capture_output=True,timeout=120)
except subprocess.TimeoutExpired:fail('MYSQL_AUDIT_TIMEOUT')
if r.returncode:fail('MYSQL_AUDIT_FAILED_EXIT_'+str(r.returncode))
checks=dict(line.split('\t') for line in r.stdout.splitlines() if '\t' in line)
result={'database':a.database,'readOnly':True,'checks':{k:int(v) for k,v in checks.items()},'scope':'SQL snapshot; Redis, payment facts and refund reconciliation require additional checks'}
expected={'campaign_quota','successful_claim_without_coupon','locked_coupon_order','used_coupon_order','order_amounts','shop_item_allocation','seckill_coupon_payment','mock_refund_bounds'}
expected.update({'shop_coupon_payment','shop_refund_evidence','shop_item_paid_amounts'})
result['passed']=set(checks)==expected and all(v==0 for v in result['checks'].values())
(ROOT/'tests/reports/wsl/coupons-audit.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result));raise SystemExit(0 if result['passed'] else 1)
