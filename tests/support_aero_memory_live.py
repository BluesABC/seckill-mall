"""AERO/01多轮真实模型回归，只查询与生成确认，不执行加购。"""
import json,uuid
import httpx
from pathlib import Path
with httpx.Client(base_url='https://mall.zofolio.top',timeout=120,trust_env=False) as c:
    account={'username':'aero_memory_'+uuid.uuid4().hex[:10],'password':uuid.uuid4().hex}
    c.post('/api/auth/register',json=account).raise_for_status()
    r=c.post('/api/auth/login',json=account);r.raise_for_status()
    auth={'Authorization':'Bearer '+r.json()['token']};sid=str(uuid.uuid4());results=[]
    for text in ('我要买AERO/01','42码的','2双'):
        r=c.post('/api/support/chat',headers=auth,json={'session_id':sid,'messages':[{'role':'user','content':text}]});r.raise_for_status();d=r.json()
        results.append({'text':text,'product':d.get('decision',{}).get('product_name'),'size':d.get('decision',{}).get('size'),'missing':d.get('missing_slots'),'items':[x.get('title') for x in d.get('items',[])],'confirmation':bool(d.get('confirmation'))})
        if text!='我要买AERO/01':
            assert 'AERO/01' in d.get('decision',{}).get('product_name',''),results
            assert all(x.get('title','').split('·')[0].strip()=='AERO/01' for x in d.get('items',[])),results
            assert d.get('decision',{}).get('size')=='42',results
    assert results[-1]['confirmation'],results
    print(json.dumps({'passed':True,'turns':results,'cart_write_executed':False},ensure_ascii=False))
