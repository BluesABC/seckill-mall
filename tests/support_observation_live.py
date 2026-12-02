"""真实模型请求与容器日志关联检查；不输出私密日志正文。"""
import json
import subprocess
import uuid
from pathlib import Path
import httpx

with httpx.Client(base_url='http://127.0.0.1:18891',timeout=90) as c:
    account={'username':'obs_'+uuid.uuid4().hex[:12],'password':uuid.uuid4().hex}
    c.post('/api/auth/register',json=account).raise_for_status()
    response=c.post('/api/auth/login',json=account);response.raise_for_status()
    token=response.json()['token']
    response=c.post('/api/support/chat',headers={'Authorization':'Bearer '+token},json={'messages':[{'role':'user','content':'查询我的订单'}]})
    response.raise_for_status()
    assert not response.json().get('error'),response.text
    trace=response.headers['X-Request-ID']
    logs=subprocess.run(['docker','logs','--since','2m','seckill-mall-support-lab-support-1'],text=True,capture_output=True,check=True)
    events=[]
    for line in (logs.stdout+'\n'+logs.stderr).splitlines():
        start=line.find('{')
        if start<0:continue
        try:item=json.loads(line[start:])
        except ValueError:continue
        if item.get('request_id')==trace:events.append(item)
    assert any(x.get('event')=='support_request' for x in events)
    assert any(x.get('stage')=='model' for x in events)
    assert any(x.get('stage')=='tool' and x.get('status')=='OK' for x in events)
    encoded=json.dumps(events)
    assert token not in encoded and account['password'] not in encoded
    Path('tests/reports/wsl/support-observation-real.json').write_text(json.dumps({'request_correlated':True,'model_events':sum(x.get('stage')=='model' for x in events),'tool_events':sum(x.get('stage')=='tool' for x in events),'private_values_absent':True},indent=2))
    print('PASS real request/model/tool log correlation')
