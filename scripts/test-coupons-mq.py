"""WSL真实Broker优惠券链路；仅新建隔离Topic/消费组、临时容器和独立缓存前缀。"""
import json,os,platform,subprocess,tempfile,time,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if platform.system()!='Linux':raise SystemExit('WSL/Linux required')
report=ROOT/'tests/reports/wsl/coupons-mq.json'
report.write_text(json.dumps({'passed':False,'status':'RUNNING'}))
token=uuid.uuid4().hex[:16];prefix='couponmq_'+token;topic=prefix;group=prefix+'_consumer'
broker='seckill-mall-wechat-demo-broker-1';mysql='seckill-mall-support-lab-mysql-1'
def run(command,**kwargs):
    return subprocess.run(command,check=True,capture_output=True,text=True,timeout=180,**kwargs).stdout
def network(container):return next(iter(json.loads(run(['docker','inspect',container]))[0]['NetworkSettings']['Networks']))
schema=json.loads((ROOT/'tests/reports/wsl/coupons-schema.json').read_text())['database']
if not schema.startswith('coupon_test_'):raise RuntimeError('ISOLATED_DATABASE_REQUIRED')
inspection=json.loads(run(['docker','inspect',mysql]))[0]
password=next(v.split('=',1)[1] for v in inspection['Config']['Env'] if v.startswith('MYSQL_ROOT_PASSWORD='))
fd,private=tempfile.mkstemp(prefix='coupon-mq-private-');os.chmod(private,0o600)
names=[]
try:
    with os.fdopen(fd,'w') as f:
        f.write('\n'.join(['COUPON_TEST_DATABASE='+schema,'COUPON_TEST_PASSWORD='+password,'MALL_KEY_PREFIX='+prefix,'MALL_MQ_TOPIC='+topic,'COUPON_TEST_GROUP='+group,'MALL_MQ_ENDPOINT='+broker+':8081','MALL_REDIS_HOST=seckill-mall-support-lab-redis-1','MALL_REDIS_PORT=6379','MALL_LUA_DIR=/app/lua'])+'\n')
    for action,arguments in [('updateTopic',['-t',topic,'-r','1','-w','1','-a','+message.type=NORMAL']),('updateSubGroup',['-g',group])]:
        run(['docker','exec',broker,'sh','mqadmin',action,'-n','namesrv:9876','-b','127.0.0.1:10911',*arguments])
    def create(name,image,entry,mounts,args):
        names.append(name)
        command=['docker','create','--name',name,'--network',network(mysql),'--env-file',private]
        for source,target in mounts:command+=['--mount',f'type=bind,source={source},target={target},readonly']
        run(command+['--entrypoint',entry,image,*args])
        run(['docker','network','connect',network(broker),name])
    java=prefix+'_java';relay=prefix+'_relay'
    create(java,'seckill-mall-order:local','java',[(ROOT/'build/wsl/order-coupons','/workspace'),(ROOT/'src/seckill/lua','/app/lua')],['-cp','/workspace/test-classes:/workspace/classes:/workspace/dependency/*','com.seckillmall.order.business.CouponMqProbe'])
    run(['docker','start',java]);deadline=time.monotonic()+100
    while True:
        logs=run(['docker','logs',java])
        if 'COUPON_MQ_READY' in logs:break
        state=json.loads(run(['docker','inspect',java]))[0]['State']
        if not state['Running'] or time.monotonic()>deadline:raise RuntimeError('JAVA_RECEIVER_NOT_READY')
        time.sleep(1)
    create(relay,'seckill-mall-cpp:local','/probe/relay',[(ROOT/'build/wsl/coupons-rocketmq/src/mq/mall_relay_worker','/probe/relay'),(ROOT/'src/seckill/lua','/app/lua')],['--once'])
    run(['docker','start','-a',relay])
    relay_state=json.loads(run(['docker','inspect',relay]))[0]['State']
    if relay_state['ExitCode']!=0:raise RuntimeError('CPP_RELAY_FAILED')
    deadline=time.monotonic()+130
    while True:
        state=json.loads(run(['docker','inspect',java]))[0]['State']
        if not state['Running']:break
        if time.monotonic()>deadline:raise RuntimeError('JAVA_CONSUMER_TIMEOUT')
        time.sleep(1)
    logs=run(['docker','logs',java])
    if state['ExitCode']!=0:raise RuntimeError('JAVA_CONSUMER_FAILED')
    line=next(line for line in logs.splitlines() if line.startswith('COUPON_MQ_RESULT='))
    result=json.loads(line.split('=',1)[1]);result.update(database=schema,topic=topic,group=group,platform=platform.platform())
    report.write_text(json.dumps(result,indent=2));print(json.dumps(result))
except Exception as error:
    report.write_text(json.dumps({'passed':False,'status':'FAILED','errorType':type(error).__name__,'reason':str(error) if isinstance(error,RuntimeError) else 'SEE_PRIVATE_DIAGNOSTICS'}))
    fd,diagnostic=tempfile.mkstemp(prefix='coupon-mq-error-',suffix='.log');os.chmod(diagnostic,0o600)
    with os.fdopen(fd,'w') as f:
        for name in names:
            data=subprocess.run(['docker','logs',name],capture_output=True,text=True)
            f.write((data.stdout+data.stderr).replace(password,'[REDACTED]'))
    raise RuntimeError('Coupon MQ test failed; private diagnostics: '+diagnostic) from None
finally:
    Path(private).unlink(missing_ok=True)
    for name in reversed(names):subprocess.run(['docker','rm','-f',name],capture_output=True)
