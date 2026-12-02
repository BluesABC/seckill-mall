"""本机隔离环境：真实模型补齐商品尺码、数量并确认后执行。"""
import json
import uuid
from pathlib import Path
import httpx

base='http://127.0.0.1:18891'
c=httpx.Client(base_url=base,timeout=60)
credentials={'username':'followup_'+uuid.uuid4().hex[:12],'password':uuid.uuid4().hex}
r=c.post('/api/auth/register',json=credentials);r.raise_for_status()
r=c.post('/api/auth/login',json=credentials);r.raise_for_status()
c.headers['Authorization']='Bearer '+r.json()['token']
history=[]
def ask(text):
 history.append({'role':'user','content':text})
 r=c.post('/api/support/chat',json={'messages':history});r.raise_for_status()
 data=r.json();history.append({'role':'assistant','content':data['answer']})
 return data
ticket=ask('请转人工');assert ticket.get('data',{}).get('kind')=='HUMAN',ticket
first=ask('我要买 Nike Alphafly 4')
assert first.get('missing_slots')==['size'],first
second=ask('42码')
assert second.get('missing_slots')==['quantity'],second
assert c.get('/api/shop/cart').json()['items']==[]
third=ask('2双');assert third.get('requiresConfirmation'),third
assert c.get('/api/shop/cart').json()['items']==[]
r=c.post('/api/support/chat',json={'messages':[{'role':'user','content':'确认加购'}],'confirmation':third['confirmation']});r.raise_for_status();assert not r.json().get('error'),r.json()
cart=c.get('/api/shop/cart').json()['items']
assert len(cart)==1 and cart[0]['sizeEu']=='42' and cart[0]['quantity']=='2',cart
r=c.post('/api/support/chat',json={'messages':[{'role':'user','content':'查另一个订单'}]});r.raise_for_status();assert r.json().get('decision',{}).get('intent')=='query_order',r.json()
assert len(c.get('/api/support/cases').json()['items'])==1
sources=json.loads(Path('docs/NIKE-SOURCES.json').read_text())
assert len(sources)>=30
for item in sources:
 p=Path('src/web/public')/item['imageUrl'].lstrip('/')
 assert p.exists() and p.stat().st_size<500000,(str(p),p.stat().st_size)
report={'model':'real DeepSeek','topicSwitch':'human -> cart -> order query; original ticket retained','followup':['product only -> ask size','42 -> ask quantity','2 pairs -> confirmation','confirmed -> one real SKU size42 quantity2'],'sourcedStyles':len(sources),'assetChecks':'all <500KB'}
Path('tests/reports/wsl/support-topic-live.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print('PASS',report)
