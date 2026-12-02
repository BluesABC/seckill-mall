"""已授权发布后的云端只读客服功能烟测；仅创建专属测试账号，不下单或退款。"""
import json,time,uuid
from pathlib import Path
import httpx

base='https://mall.zofolio.top'
with httpx.Client(base_url=base,timeout=120,trust_env=False) as c:
    checks=[]
    for path in ('/','/health/live','/health/order','/health/seckill','/api/goods/catalog'):
        r=c.get(path);r.raise_for_status();checks.append(path)
    credentials={'username':'support_smoke_'+uuid.uuid4().hex[:10],'password':uuid.uuid4().hex}
    c.post('/api/auth/register',json=credentials).raise_for_status()
    r=c.post('/api/auth/login',json=credentials);r.raise_for_status()
    auth={'Authorization':'Bearer '+r.json()['token']}
    sid=str(uuid.uuid4());started=time.monotonic()
    r=c.post('/api/support/chat',headers=auth,json={'session_id':sid,'messages':[{'role':'user','content':'查询我的订单'}]});r.raise_for_status()
    assert not r.json().get('error'), 'cloud agent returned error'
    assert r.headers.get('X-Request-ID')
    elapsed=round((time.monotonic()-started)*1000,2)
    r=c.get('/api/support/sessions/'+sid,headers=auth);r.raise_for_status();assert len(r.json()['turns'])==1
    r=c.get('/api/support/sessions',headers=auth);r.raise_for_status();assert sid in {x['id'] for x in r.json()['items']}
    assert c.get('/api/support/sessions/'+sid).status_code==401
    study=c.get('https://study.zofolio.top/');assert study.status_code<500
    report={'tls_verified':True,'existing_public_routes':checks,'agent_query_success':True,'history_and_list':True,'unauthenticated_history':401,'study_route_status':study.status_code,'query_ms':elapsed,'scope':'dedicated account, no orders/refunds/stock mutation'}
    Path('tests/reports/wsl/support-cloud-smoke.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report))
