"""Linux真实Redis原子抢券验证，仅操作随机测试账本，无Python Redis依赖。"""
import concurrent.futures,json,platform,subprocess,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if platform.system()!='Linux':raise SystemExit('WSL/Linux required')
container='seckill-mall-support-lab-redis-1';key='coupon-test:{'+uuid.uuid4().hex+'}:ledger'
def command(*args,source=None):
    result=subprocess.run(['docker','exec','-i',container,'redis-cli','--json',*args],input=source,capture_output=True)
    if result.returncode:raise RuntimeError('REDIS_TEST_FAILED')
    return json.loads(result.stdout)
sha=command('-x','SCRIPT','LOAD',source=(ROOT/'src/seckill/lua/coupon_claim.lua').read_bytes())
clock=command('TIME');now=int(clock[0])*1000+int(clock[1])//1000
preload=command('-x','SCRIPT','LOAD',source=(ROOT/'src/seckill/lua/coupon_preload.lua').read_bytes())
control=command('-x','SCRIPT','LOAD',source=(ROOT/'src/seckill/lua/coupon_control.lua').read_bytes())
initial=['1','1','1',str(now-1000),str(now+3600000),'5']
assert command('EVALSHA',preload,'1',key,*initial)[0]=='INITIALIZED'
assert command('EVALSHA',control,'1',key,'1','ACTIVE')[0]=='UPDATED'
requests=[(str(i+1),str(uuid.uuid4()),str(uuid.uuid4())) for i in range(40)]
def claim(item):return command('EVALSHA',sha,'1',key,*item,'1')
with concurrent.futures.ThreadPoolExecutor(8) as pool:results=list(pool.map(claim,requests))
assert sum(row[0]=='ACCEPTED' for row in results)==5
assert sum(row[0]=='SOLD_OUT' for row in results)==35
winner=next(item for item,result in zip(requests,results) if result[0]=='ACCEPTED')
assert claim(winner)[0]=='REPLAY'
assert claim((winner[0],str(uuid.uuid4()),str(uuid.uuid4())))[0]=='ALREADY_CLAIMED'
assert claim(('999',winner[1],str(uuid.uuid4())))[0]=='REQUEST_CONFLICT'
assert command('HGET',key,'remaining')=='0'
assert command('HGET',key,'pendingCount')=='5'
assert command('EVALSHA',preload,'1',key,*initial)[0]=='REPLAY'
assert command('HGET',key,'remaining')=='0'
assert command('EVALSHA',preload,'1',key,'1','1','different-epoch',*initial[3:])[0]=='LEDGER_CONFLICT'
fields=command('HKEYS',key);assert len([x for x in fields if x.startswith('pending:')])==5
mirror=command('-x','SCRIPT','LOAD',source=(ROOT/'src/seckill/lua/coupon_result.lua').read_bytes())
send=command('-x','SCRIPT','LOAD',source=(ROOT/'src/seckill/lua/coupon_send.lua').read_bytes())
assert command('EVALSHA',send,'1',key,winner[2],'1','10000')[0]=='SEND'
assert command('EVALSHA',send,'1',key,winner[2],'1','10000')[0]=='WAIT'
coupon=str(uuid.uuid4());success=['1',winner[0],winner[1],winner[2],'SUCCEEDED',coupon,'']
assert command('EVALSHA',mirror,'1',key,*success)[0]=='UPDATED'
assert command('EVALSHA',mirror,'1',key,*success)[0]=='REPLAY'
assert command('EVALSHA',send,'1',key,winner[2],'1','10000')[0]=='FINISHED'
assert command('HGET',key,'remaining')=='0'
failed=next(item for item,result in zip(requests,results) if result[0]=='ACCEPTED' and item!=winner)
failure=['1',failed[0],failed[1],failed[2],'FAILED','','TEST_TERMINAL_FAILURE']
assert command('EVALSHA',mirror,'1',key,*failure)[0]=='UPDATED'
assert command('EVALSHA',mirror,'1',key,*failure)[0]=='REPLAY'
assert command('HGET',key,'remaining')=='1'
new=(failed[0],str(uuid.uuid4()),str(uuid.uuid4()));assert claim(new)[0]=='ACCEPTED'
assert command('EVALSHA',mirror,'1',key,*failure)[0]=='REPLAY'
assert command('HGET',key,'user:'+failed[0])==new[1]
assert command('EVALSHA',mirror,'1',key,'1',failed[0],failed[1],failed[2],'SUCCEEDED',str(uuid.uuid4()),'')[0]=='TERMINAL_CONFLICT'
command('EXPIRE',key,'86400')
report={'passed':True,'platform':platform.platform(),'contenders':40,'accepted':5,'sold_out':35,'initial_pending_events':5,'same_request_replay':True,'same_user_duplicate':True,'cross_user_request_rejected':True,'preload_preserves_reservations':True,'different_epoch_rejected':True,'send_lease':True,'success_no_restock':True,'failure_restock_once':True,'old_result_preserves_new_claim':True,'scope':'Redis scripts only; trusted DB terminal decision simulated, not actual MQ','test_key':key}
(ROOT/'tests/reports/wsl/coupons-claim-lua.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report))
