"""隔离库事务内注入明细实付错误并回滚，验证只读对账SQL实际能检出异常。"""
import json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
database=json.loads((ROOT/'tests/reports/wsl/coupons-schema.json').read_text())['database']
if not database.startswith('coupon_test_') or not database.replace('_','').isalnum():raise SystemExit('Isolated database required')
source=(ROOT/'scripts/sql/coupon-audit.sql.txt').read_text(encoding='utf-8')
checks=source[source.index("SELECT 'campaign_quota'"):source.rindex('COMMIT;')]
query='USE `'+database+'`; START TRANSACTION; UPDATE shop_items SET paid_amount_fen=paid_amount_fen+1 LIMIT 1;\n'+checks+'\nROLLBACK;'
r=subprocess.run(['docker','exec','-i','seckill-mall-support-lab-mysql-1','sh','-c','MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql -u root --batch --skip-column-names'],input=query,text=True,capture_output=True,timeout=120)
if r.returncode:raise SystemExit('Audit detection execution failed')
values=dict(line.split('\t') for line in r.stdout.splitlines() if '\t' in line)
assert int(values['shop_item_paid_amounts'])==1,'Injected payment mismatch must be detected'
report={'passed':True,'database':database,'injectedItemPaidMismatchDetected':True,'transactionRolledBack':True,'scope':'one negative fixture; not full reconciliation acceptance'}
(ROOT/'tests/reports/wsl/coupons-audit-detection.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
