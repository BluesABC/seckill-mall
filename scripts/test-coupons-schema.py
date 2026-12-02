"""WSL/Linux真实MySQL隔离库迁移及约束验证，不修改既有业务schema。"""
import argparse,json,platform,subprocess,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--container',default='seckill-mall-support-lab-mysql-1');a=p.parse_args()
if platform.system()!='Linux':raise SystemExit('Run with WSL/Linux Python')
database='coupon_test_'+uuid.uuid4().hex[:16]
def sql(source,success=True):
    command=['docker','exec','-i',a.container,'sh','-c','MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql -u root --default-character-set=utf8mb4 --batch --skip-column-names']
    result=subprocess.run(command,input=source.encode(),capture_output=True)
    if (result.returncode==0)!=success:raise RuntimeError('MYSQL_SCHEMA_CHECK_FAILED: '+result.stderr.decode(errors='replace')[-600:])
    return result.stdout.decode().strip()
sql('CREATE DATABASE '+database+' CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;')
def run(source,success=True):return sql('USE '+database+';\n'+source,success)
for path in sorted((ROOT/'scripts/sql').glob('*.sql')):
    if path.name.startswith('015_'):
        run("INSERT INTO users(id,username,password_hash,created_at_ms) VALUES(1,'coupon_fixture','not-a-login-hash',1);")
        run("INSERT INTO shop_orders(id,user_id,retry_key,fingerprint,recipient,phone,address,amount_fen,status,created_at_ms,expires_at_ms) VALUES('11111111-1111-1111-1111-111111111111',1,'22222222-2222-2222-2222-222222222222','fixture','fixture','fixture','fixture',1234,'CLOSED',1,2);")
    run(path.read_text(encoding='utf-8'))
assert run("SELECT CONCAT(goods_amount_fen,':',coupon_discount_fen,':',amount_fen) FROM shop_orders;")=='1234:0:1234'
run("INSERT INTO coupon_templates(id,title,kind,threshold_fen,face_fen,scope_kind,valid_from_ms,valid_until_ms,created_by,created_at_ms) VALUES(1,'fixture','AMOUNT',0,100,'ALL',1,9999999999999,1,1);")
run("INSERT INTO coupon_campaigns(id,template_id,mode,total_count,claim_from_ms,claim_until_ms,created_by,created_at_ms) VALUES(1,1,'PUBLIC',1,1,9999999999999,1,1);")
run('UPDATE coupon_campaigns SET issued_count=2 WHERE id=1;',False)
request='33333333-3333-3333-3333-333333333333'
run("INSERT INTO coupon_claims(request_id,campaign_id,user_id,state,created_at_ms,updated_at_ms) VALUES('"+request+"',1,1,'SUCCEEDED',1,1);")
run("INSERT INTO coupon_claims(request_id,campaign_id,user_id,state,created_at_ms,updated_at_ms) VALUES('44444444-4444-4444-4444-444444444444',1,1,'SUCCEEDED',1,1);",False)
report={'platform':platform.platform(),'database':database,'existing_business_schema_modified':False,'migrations_through':sorted((ROOT/'scripts/sql').glob('*.sql'))[-1].stem,'old_order_zero_discount':True,'campaign_oversupply_rejected':True,'duplicate_claim_rejected':True,'database_retained_for_diagnostics':True}
(ROOT/'tests/reports/wsl/coupons-schema.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report))
