"""隔离商城真实HTTP/MySQL售后闭环；禁止指向日常或公网商城。"""
import json
import os
from pathlib import Path
import sys
import uuid
import httpx

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/support'))
from agent import Agent, Chat, Decision

BASE=os.getenv('SUPPORT_TEST_BASE','http://127.0.0.1:18891')
assert BASE in ('http://127.0.0.1:18891','http://gateway'), 'Only isolated lab is allowed'
env=dict(line.split('=',1) for line in Path('build/wsl/support-lab.env').read_text().splitlines() if '=' in line)
client=httpx.Client(base_url=BASE,timeout=60)
checks=[]
def call(method,path,body=None,token='',expected=200):
 r=client.request(method,path,json=body,headers={'Authorization':'Bearer '+token} if token else {})
 assert r.status_code==expected,(path,r.status_code,r.text[:200])
 return r.json()
def key():return str(uuid.uuid4())
admin=call('POST','/api/auth/login',{'username':'admin','password':os.getenv('SUPPORT_TEST_ADMIN_PASSWORD',env['MALL_ADMIN_PASSWORD'])})['token']
for previous in call('GET','/api/admin/goods',token=admin)['items']:
 if previous['title']=='Agent test shoe':
  call('PATCH','/api/admin/goods/'+previous['goodsId'],{'title':previous['title'],'description':'isolated test','imageUrl':'/assets/nike/CZ0176-503.webp','enabled':True},admin)
users=[]
for i in range(2):
 credentials={'username':'agent_'+uuid.uuid4().hex[:12],'password':uuid.uuid4().hex}
 call('POST','/api/auth/register',credentials,expected=201)
 users.append(call('POST','/api/auth/login',credentials)['token'])
user,other=users
goods=call('POST','/api/admin/goods',{'title':'Agent test shoe','description':'isolated test','imageUrl':'/assets/nike/CZ0176-503.webp','priceFen':'12900','stock':'30'},admin,201)
sku=goods['skuId']
address=call('POST','/api/shop/addresses',{'recipient':'test','phone':'13800138000','address':'isolated test address'},user)['id']
def order():
 o=call('POST','/api/shop/checkout',{'items':[{'skuId':sku,'quantity':'1'}],'addressId':address,'idempotencyKey':key()},user)
 call('POST',f"/api/shop/orders/{o['id']}/pay",{'idempotencyKey':key()},user)
 return o['id']
class Model:
 def __init__(self,**kwargs):self.value=Decision(**kwargs)
 def invoke(self,_):return self.value
def agent(**kwargs):return Agent(client,Model(**kwargs),'build/wsl/support-live.sqlite')
def chat(a,token=user,confirmation=None,text='test'):
 return a.chat(Chat(messages=[{'role':'user','content':text}],confirmation=confirmation),'Bearer '+token)

a=agent(intent='add_to_cart',sku_id=sku,quantity=2)
p=chat(a)
assert call('GET','/api/shop/cart',token=user)['items']==[]
assert chat(a,other,p['confirmation']).get('error')
result=chat(a,confirmation=p['confirmation']);assert not result.get('error'),result
chat(a,confirmation=p['confirmation'])
assert call('GET','/api/shop/cart',token=user)['items'][0]['quantity']=='2'
checks.append('confirmed cart and replay')

oid=order()
call('GET','/api/shop/orders/'+oid,token=other,expected=404)
a=agent(intent='request_refund',order_id=oid,reason='wrong size')
p=chat(a);r=chat(a,confirmation=p['confirmation']);assert not r.get('error'),r
case=r['data'];cid=case['id']
call('GET','/api/support/cases/'+cid,token=other,expected=404)
call('POST',f'/api/admin/support/cases/{cid}/approve',{'returnAddress':''},user,403)
call('POST',f'/api/admin/support/cases/{cid}/approve',{'returnAddress':''},admin)
for _ in range(2):call('POST',f'/api/admin/support/cases/{cid}/settle',{},admin)
assert call('GET','/api/shop/orders/'+oid,token=user)['status']=='REFUNDED'
checks.append('refund application authorization and idempotent settlement')

oid=order()
call('POST',f'/api/admin/shop/orders/{oid}/ship',{'carrier':'test','tracking':'outbound'},admin)
call('POST',f'/api/shop/orders/{oid}/receive',{'idempotencyKey':key()},user)
a=agent(intent='request_refund',order_id=oid,reason='return',return_goods=True)
p=chat(a);r=chat(a,confirmation=p['confirmation']);assert not r.get('error'),r
cid=r['data']['id']
call('POST',f'/api/support/cases/{cid}/tracking',{'carrier':'test','tracking':'return123'},user,409)
call('POST',f'/api/admin/support/cases/{cid}/approve',{'returnAddress':'isolated return address'},admin)
for _ in range(2):call('POST',f'/api/support/cases/{cid}/tracking',{'carrier':'test','tracking':'return123'},user)
call('POST',f'/api/admin/support/cases/{cid}/receive',{'returnAddress':''},admin)
call('POST',f'/api/admin/support/cases/{cid}/refund-request',{'returnAddress':''},admin)
for _ in range(2):call('POST',f'/api/admin/support/cases/{cid}/settle',{},admin)
assert call('GET','/api/shop/orders/'+oid,token=user)['status']=='REFUNDED'
assert call('GET','/api/goods/'+goods['goodsId'])['items'][0]['unallocatedStock']=='30'
checks.append('return approval tracking receipt and refund')

r=chat(agent(),text='转人工');assert not r.get('error'),r
assert r['data']['kind']=='HUMAN'
checks.append('human ticket persistence')
# 容器入口真实模型调用，单独使用未升级人工的第二个用户。
r=call('POST','/api/support/chat',{'messages':[{'role':'user','content':'查询我的订单'}]},other)
assert r.get('decision',{}).get('intent')=='query_order' and not r.get('error'),r
checks.append('DeepSeek LangGraph HTTP end to end')
Path('tests/reports/wsl/support-live.json').write_text(json.dumps({'checks':checks,'passed':len(checks)},ensure_ascii=False,indent=2))
print('PASS',checks)
