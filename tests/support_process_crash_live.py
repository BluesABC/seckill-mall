"""真实Java工单写入后、Agent保存回执前硬退出，再启动验证持久幂等；仅独立18891。"""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import uuid
import httpx

base='http://127.0.0.1:18891'
with httpx.Client(base_url=base,timeout=30) as c, tempfile.TemporaryDirectory(prefix='support-crash-') as directory:
    account={'username':'crash_'+uuid.uuid4().hex[:10],'password':uuid.uuid4().hex}
    c.post('/api/auth/register',json=account).raise_for_status()
    r=c.post('/api/auth/login',json=account);r.raise_for_status()
    token=r.json()['token'];sid=str(uuid.uuid4());state=str(Path(directory)/'state.sqlite')
    worker=r'''
import json,os,sys,httpx
sys.path.insert(0,os.path.abspath('src/support'))
from agent import Agent,Chat
base='http://127.0.0.1:18891'
real=httpx.Client(base_url=base,timeout=30)
def transport(request):
 response=real.request(request.method,request.url.path,headers={'Authorization':'Bearer '+os.environ['TEST_TOKEN'],'Content-Type':'application/json'},content=request.content)
 if request.method=='POST' and request.url.path=='/api/support/cases' and os.environ['TEST_MODE']=='crash':
  response.raise_for_status()
  os._exit(42) # 不执行finally：工单已提交，但Agent尚未保存成功结果。
 return response
backend=httpx.Client(base_url=base,transport=httpx.MockTransport(transport))
a=Agent(backend,object(),os.environ['TEST_STATE'])
result=a.chat(Chat(session_id=os.environ['TEST_SESSION'],messages=[{'role':'user','content':'转人工' if os.environ['TEST_MODE']=='crash' else '投诉，请转人工'}]),'Bearer '+os.environ['TEST_TOKEN'])
assert not result.get('error'), 'restarted agent did not recover'
'''
    env={**os.environ,'TEST_TOKEN':token,'TEST_STATE':state,'TEST_SESSION':sid,'TEST_MODE':'crash'}
    first=subprocess.run([sys.executable,'-c',worker],env=env,capture_output=True)
    assert first.returncode==42,'crash point was not reached'
    with sqlite3.connect(state) as db:
        key,result=db.execute('SELECT operation_key,result FROM human_ops WHERE owner=?',(sid,)).fetchone()
        assert result is None
    auth={'Authorization':'Bearer '+token}
    cases=c.get('/api/support/cases',headers=auth);cases.raise_for_status();assert len(cases.json()['items'])==1
    env['TEST_MODE']='recover'
    second=subprocess.run([sys.executable,'-c',worker],env=env,capture_output=True)
    assert second.returncode==0,'restart recovery failed; private worker logs withheld'
    cases=c.get('/api/support/cases',headers=auth);cases.raise_for_status();assert len(cases.json()['items'])==1
    with sqlite3.connect(state) as db:
        recovered_key,result=db.execute('SELECT operation_key,result FROM human_ops WHERE owner=?',(sid,)).fetchone()
        assert recovered_key==key and result is not None
    Path('tests/reports/wsl/support-process-crash-real.json').write_text(json.dumps({'hard_exit_after_business_commit':42,'restart_exit':0,'durable_key_reused':True,'cases_before_restart':1,'cases_after_restart':1,'agent_receipt_recovered':True,'scope':'WSL process hard exit + real Java API + SQLite, isolated lab only'},indent=2))
    print('PASS real process crash after business commit and idempotent restart')
