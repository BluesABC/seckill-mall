"""独立18891真实网关/Java认证/Python持久化会话隔离验收。"""
import uuid
import httpx
from pathlib import Path

with httpx.Client(base_url='http://127.0.0.1:18891',timeout=90) as c:
    tokens=[]
    for _ in range(2):
        credentials={'username':'sess_'+uuid.uuid4().hex[:12],'password':uuid.uuid4().hex}
        c.post('/api/auth/register',json=credentials).raise_for_status()
        r=c.post('/api/auth/login',json=credentials);r.raise_for_status()
        tokens.append(r.json()['token'])
    auth=lambda i:{'Authorization':'Bearer '+tokens[i]}
    ids=[str(uuid.uuid4()),str(uuid.uuid4())]
    for sid in ids:
        r=c.post('/api/support/chat',headers=auth(0),json={'session_id':sid,'messages':[{'role':'user','content':'查询我的订单'}]})
        r.raise_for_status()
        assert r.json()['session_id']==sid and not r.json().get('error'),r.text
    for sid in ids:
        r=c.get('/api/support/sessions/'+sid,headers=auth(0));r.raise_for_status()
        assert len(r.json()['turns'])==1
        assert c.get('/api/support/sessions/'+sid,headers=auth(1)).status_code==404
        assert c.post('/api/support/chat',headers=auth(1),json={'session_id':sid,'messages':[{'role':'user','content':'查询'}]}).status_code==404
    listed=c.get('/api/support/sessions',headers=auth(0));listed.raise_for_status()
    assert {x['id'] for x in listed.json()['items']}==set(ids)
    assert c.get('/api/support/sessions',headers=auth(1)).json()['items']==[]
    Path('tests/reports/wsl/support-session-real.txt').write_text('PASS real gateway + Java identity + SQLite session history/list/ownership isolation\n')
    print('PASS real session isolation')
