"""本机真实HTTP秒杀用券验收；保留测试记录，不修改既有规则或清空库存。"""
import json,re,time,uuid,subprocess,os
from pathlib import Path
import httpx
ROOT=Path(__file__).resolve().parents[1]
report=ROOT/'tests/reports/wsl/coupons-seckill-http.json'
result={'passed':False,'status':'RUNNING'}
report.write_text(json.dumps(result))
def uid():return str(uuid.uuid4())
try:
 env=dict(line.split('=',1) for line in (ROOT/'deploy/.env.stack').read_text().splitlines() if line and not line.startswith('#') and '=' in line)
 runtime=json.loads(subprocess.check_output(['docker','inspect','seckill-mall-stack-order-1'],text=True))[0]
 env.update(dict(value.split('=',1) for value in runtime['Config']['Env'] if value.startswith(('MALL_ADMIN_USERNAME=','MALL_ADMIN_PASSWORD='))))
 for key in ('MALL_ADMIN_USERNAME','MALL_ADMIN_PASSWORD'):
  if key in os.environ:env[key]=os.environ[key]
 with httpx.Client(base_url='http://127.0.0.1:18080',timeout=40) as c:
  def call(path,body=None,token=None):
   r=c.request('GET' if body is None else 'POST',path,json=body,headers={'Authorization':'Bearer '+token} if token else {})
   if r.status_code>=400:raise RuntimeError('HTTP_'+str(r.status_code)+'_'+path+'_'+r.json().get('code','UNKNOWN'))
   return r.json()
  admin=call('/api/auth/login',{'username':env['MALL_ADMIN_USERNAME'].strip("\"'"),'password':env['MALL_ADMIN_PASSWORD'].strip("\"'")})['token']
  credentials={'username':'sc_coupon_'+uuid.uuid4().hex[:12],'password':uid()}
  call('/api/auth/register',credentials);token=call('/api/auth/login',credentials)['token']
  try:
   rows=call('/api/activities');rows=rows.get('items',[]) if isinstance(rows,dict) else rows
   a=next(x for x in rows if x.get('state',x.get('status'))=='ACTIVE' and int(x['availableStock'])>0)
   activity=str(a.get('activityId',a.get('id')));sku=str(a['skuId']);now=int(time.time()*1000)
   rule=call('/api/admin/coupon-templates',{'title':'HTTP acceptance '+uid()[:8],'kind':'AMOUNT','thresholdFen':'0','faceFen':'100','scopeKind':'ALL','scopeTargets':[],'allowSeckill':True,'validFromMs':str(now-60000),'validUntilMs':str(now+3600000)},admin)['templateId']
   campaign=call('/api/admin/coupon-campaigns',{'templateId':str(rule),'mode':'PUBLIC','totalCount':'1','claimFromMs':str(now-60000),'claimUntilMs':str(now+3600000)},admin)['campaignId']
   call('/api/admin/coupon-campaigns/'+str(campaign)+'/state',{'state':'ACTIVE'},admin)
   coupon=call('/api/coupons/campaigns/'+str(campaign)+'/claims',{'requestId':uid()},token)['userCouponId']
   address=call('/api/shop/addresses',{'recipient':'Fixture','phone':'13800000000','address':'HTTP fixture address'},token)['id']
   base={'activityId':activity,'skuId':sku}
   quote=call('/api/shop/seckill/quote',dict(base,userCouponId=coupon),token)
   assert int(quote['discountFen'])==100
   request=uid();call('/api/shop/seckill/checkout',dict(base,addressId=address,requestId=request,userCouponId=coupon,quoteHash=quote['quoteHash']),token)
   challenge=call('/api/seckill/captcha?activityId='+activity+'&skuId='+sku+'&mode=accessible',token=token)
   numbers=re.findall(r'\d+',challenge['challengeText']);assert len(numbers)==2
   proof=call('/api/seckill/token',dict(base,requestId=request,captchaId=challenge['captchaId'],captchaAnswer=str(sum(map(int,numbers)))),token)
   call('/api/seckill/buy',dict(base,requestId=request,captchaToken=proof['captchaToken'],activityToken=proof['activityToken']),token)
   deadline=time.monotonic()+120
   while True:
    state=call('/api/order/status?activityId='+activity+'&skuId='+sku+'&requestId='+request,token=token)
    if state.get('orderId'):break
    assert state['requestState'] not in ('FAILED','COMPENSATING'), 'ORDER_FAILED'
    if time.monotonic()>deadline:raise RuntimeError('ORDER_TIMEOUT')
    time.sleep(1)
   assert int(state['amountFen'])==int(quote['payableAmountFen'])
   order=state['orderId'];key=uid()
   call('/api/order/pay',{'orderId':order,'idempotencyKey':key},token)
   call('/api/order/pay',{'orderId':order,'idempotencyKey':key},token)
   wallet=call('/api/me/coupons?limit=20&state=ALL',token=token)
   assert next(x for x in wallet['items'] if x['userCouponId']==coupon)['state']=='USED'
   result={'passed':True,'scope':'local real HTTP/C++/RocketMQ/Java/MySQL; MOCK payment','activityId':activity,'orderId':order,'requestId':request,'discountFen':100,'payableFen':quote['payableAmountFen'],'couponUsed':True,'paymentReplay':True}
  finally:
   call('/api/auth/logout',{},token)
   call('/api/auth/logout',{},admin)
except Exception as e:
 result={'passed':False,'errorType':type(e).__name__,'reason':str(e) if isinstance(e,(AssertionError,RuntimeError,StopIteration)) else 'CHECK_FAILED'}
finally:report.write_text(json.dumps(result,indent=2));print(json.dumps(result));
raise SystemExit(0 if result['passed'] else 1)
