"""真实状态库+故障HTTP：人工工单结果丢失后保持原业务幂等键。"""
import json
import httpx
from agent import Agent,Decision
from test_agent import Model,chat,TOKEN


def test_handoff_unknown_result_reuses_durable_key(tmp_path):
    keys=[]
    reasons=[]
    def handler(r):
        if r.url.path=='/api/auth/me':return httpx.Response(200,json={'userId':'1'})
        if r.method=='POST' and r.url.path=='/api/support/cases':
            reasons.append(json.loads(r.content)['reason'])
            keys.append(json.loads(r.content)['idempotencyKey'])
            if len(keys)==1:raise httpx.ReadTimeout('response lost')
            return httpx.Response(200,json={'id':'same-case'})
        return httpx.Response(200,json={})
    backend=httpx.Client(base_url='http://test',transport=httpx.MockTransport(handler))
    path=str(tmp_path/'state.sqlite')
    first=Agent(backend,Model(intent='escalate'),path)
    assert chat(first,'转人工')['error']
    restarted=Agent(backend,Model(intent='escalate'),path)
    assert chat(restarted,'投诉，请转人工')['data']['id']=='same-case'
    assert len(keys)==2 and keys[0]==keys[1] and reasons[0]==reasons[1]
    chat(restarted,'转人工')
    assert len(keys)==2
