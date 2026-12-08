"""本机网关真实身份/客服券查询冒烟，不记录凭据或聊天正文。"""
import json,uuid
from pathlib import Path
import httpx
ROOT=Path(__file__).resolve().parents[1]
report=ROOT/'tests/reports/wsl/coupons-support-gateway.json'
report.write_text(json.dumps({'passed':False,'status':'RUNNING'}))
try:
 with httpx.Client(base_url='http://127.0.0.1:18080',timeout=90) as client:
  credentials={'username':'coupon_gateway_'+uuid.uuid4().hex[:12],'password':uuid.uuid4().hex}
  r=client.post('/api/auth/register',json=credentials);r.raise_for_status()
  r=client.post('/api/auth/login',json=credentials);r.raise_for_status()
  headers={'Authorization':'Bearer '+r.json()['token']}
  try:
   r=client.post('/api/support/chat',headers=headers,json={'messages':[{'role':'user','content':'查询我的优惠券'}]});r.raise_for_status()
   data=r.json();assert data.get('private_coupon_response') is True
   assert data['data']['items']==[]
   r=client.get('/api/support/sessions/'+data['session_id'],headers=headers);r.raise_for_status()
   assert r.json()['turns'][-1]['response']['private_coupon_response'] is True
   result={'passed':True,'gatewayChatStatus':200,'historyReadStatus':200,'privateCouponMarker':True,'scope':'local gateway authenticated empty-wallet and history smoke'}
  finally:client.post('/api/auth/logout',headers=headers)
except Exception as error:result={'passed':False,'errorType':type(error).__name__,'httpStatus':getattr(getattr(error,'response',None),'status_code',None)}
report.write_text(json.dumps(result,indent=2));print(json.dumps(result));raise SystemExit(0 if result['passed'] else 1)
