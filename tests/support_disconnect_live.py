"""真实客户端中断等待后，验证已启动的只读任务最终持久化；不重发原请求。"""
import json
import time
import uuid
from pathlib import Path
import httpx

with httpx.Client(base_url='http://127.0.0.1:18891',timeout=10) as c:
    account={'username':'disconnect_'+uuid.uuid4().hex[:10],'password':uuid.uuid4().hex}
    c.post('/api/auth/register',json=account).raise_for_status()
    r=c.post('/api/auth/login',json=account);r.raise_for_status()
    auth={'Authorization':'Bearer '+r.json()['token']}
    sid=str(uuid.uuid4())
    try:
        c.post('/api/support/chat',headers=auth,json={'session_id':sid,'messages':[{'role':'user','content':'查询我的订单'}]},timeout=.5)
        raise AssertionError('request finished before disconnect; test did not exercise cancellation')
    except httpx.ReadTimeout:pass
    started=time.monotonic()
    for _ in range(60):
        r=c.get('/api/support/sessions/'+sid,headers=auth)
        if r.status_code==200 and r.json()['turns']:break
        time.sleep(.5)
    else:raise AssertionError('in-flight request did not persist after disconnection')
    assert len(r.json()['turns'])==1 and not r.json()['turns'][0]['response'].get('error')
    Path('tests/reports/wsl/support-disconnect-real.json').write_text(json.dumps({'client_read_timeout':True,'request_not_replayed':True,'persisted_turns':1,'convergence_ms':round((time.monotonic()-started)*1000,2)},indent=2))
    print('PASS real disconnect and persisted in-flight result')
