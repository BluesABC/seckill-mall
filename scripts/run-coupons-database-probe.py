"""在现有网络的临时Java容器运行真实优惠券事务测试，仅访问coupon_test隔离库。"""
import argparse,json,os,platform,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--checkout',action='store_true');args=p.parse_args()
if platform.system()!='Linux':raise SystemExit('WSL/Linux required')
report_path=ROOT/('tests/reports/wsl/coupons-checkout-probe.json' if args.checkout else 'tests/reports/wsl/coupons-database-probe.json')
# 先撤销旧结论；即使依赖检查或容器启动失败，也不能留下此前绿色报告冒充本次结果。
report_path.write_text(json.dumps({'passed':False,'status':'RUNNING','scope':'checkout' if args.checkout else 'database'}),encoding='utf-8')
schema=json.loads((ROOT/'tests/reports/wsl/coupons-schema.json').read_text())['database']
inspection=json.loads(subprocess.check_output(['docker','inspect','seckill-mall-support-lab-mysql-1'],text=True))[0]
password=next(value.split('=',1)[1] for value in inspection['Config']['Env'] if value.startswith('MYSQL_ROOT_PASSWORD='))
network=next(iter(inspection['NetworkSettings']['Networks']))
descriptor,name=tempfile.mkstemp(prefix='coupon-probe-private-');os.chmod(name,0o600)
try:
    with os.fdopen(descriptor,'w') as stream:stream.write('COUPON_TEST_DATABASE='+schema+'\nCOUPON_TEST_PASSWORD='+password+'\n')
    target=ROOT/'build/wsl/order-coupons'
    command=['docker','run','--rm','--network',network,'--env-file',name,'--mount','type=bind,source='+str(target)+',target=/workspace,readonly','--entrypoint','java','seckill-mall-order:local','-cp','/workspace/test-classes:/workspace/classes:/workspace/dependency/*','com.seckillmall.order.business.'+('CouponCheckoutProbe' if args.checkout else 'CouponDatabaseProbe')]
    command[2:2]=['--mount','type=bind,source='+str(ROOT/'src/seckill/lua')+',target=/app/lua,readonly']
    result=subprocess.run(command,capture_output=True,timeout=180)
    if result.returncode:
        # 错误输出可能带JDBC连接信息，只保存到系统临时目录的私有文件。
        error_fd,error_name=tempfile.mkstemp(prefix='coupon-probe-error-',suffix='.log')
        os.chmod(error_name,0o600)
        with os.fdopen(error_fd,'wb') as error_file:
            error_file.write((result.stdout+b'\n'+result.stderr).replace(password.encode(),b'[REDACTED]'))
        raise RuntimeError('Coupon database probe failed; private diagnostic file: '+error_name)
    line=next(line for line in result.stdout.decode().splitlines() if line.startswith('COUPON_DATABASE_PROBE='))
    report=json.loads(line.split('=',1)[1]);report.update({'database':schema,'platform':platform.platform(),'existing_business_schema_modified':False})
    race=next((line for line in result.stdout.decode().splitlines() if line.startswith('COUPON_PAYMENT_RACE=')),None)
    if args.checkout:
        if race is None:raise RuntimeError('Payment race evidence missing; rebuild test classes')
        report['paymentCloseRace']=json.loads(race.split('=',1)[1])
    report_path.write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report))
except Exception as error:
    report_path.write_text(json.dumps({'passed':False,'status':'FAILED','errorType':type(error).__name__,'database':schema}),encoding='utf-8')
    raise
finally:Path(name).unlink(missing_ok=True)
