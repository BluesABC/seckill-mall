"""计划、工具调用、观察、反思循环的失败边界。"""
import json
from types import SimpleNamespace
import httpx
from agent import Agent,Chat,Decision

class Model:
    def invoke(self,_):return Decision(intent='query_order')

def make(tmp_path,statuses):
    calls=[]
    def handler(r):
        if r.url.path=='/api/auth/me':return httpx.Response(200,json={'userId':'1'})
        calls.append(r.method)
        code=statuses[min(len(calls)-1,len(statuses)-1)]
        return httpx.Response(code,json={'items':[]} if code==200 else {'code':'FAILED'})
    a=Agent(httpx.Client(base_url='http://business',transport=httpx.MockTransport(handler)),Model(),str(tmp_path/'a.db'))
    return a,calls

def chat(a):return a.chat(Chat(messages=[{'role':'user','content':'查询我的订单'}]),'Bearer '+'a'*64)
def trace(a):
    with a.db() as db:return json.loads(db.execute('SELECT summary FROM agent_runs ORDER BY rowid DESC LIMIT 1').fetchone()[0])

def test_react_observes_failure_and_retries_read_once(tmp_path):
    a,calls=make(tmp_path,[503,200]);result=chat(a)
    assert not result.get('error') and calls==['GET','GET']
    assert [o['status'] for o in trace(a)['observations']]==['FAILED','OK']

def test_read_retry_budget_is_bounded(tmp_path):
    a,calls=make(tmp_path,[503]);assert chat(a)['error']
    assert calls==['GET','GET']

def test_forbidden_never_retried_even_if_critic_requests_retry(tmp_path):
    a,calls=make(tmp_path,[403]);a.critic=SimpleNamespace(invoke=lambda _: {'retry_read':True})
    assert chat(a)['error'];assert calls==['GET']

def test_invalid_model_tool_call_cannot_execute_write(tmp_path):
    a,calls=make(tmp_path,[200])
    a.tool_llm=SimpleNamespace(bind_tools=lambda *args,**kwargs:SimpleNamespace(invoke=lambda _:SimpleNamespace(tool_calls=[{'name':'submit_case','args':{}}])))
    assert not chat(a).get('error');assert calls==['GET']
    assert trace(a)['observations'][0]['protocol']=='validated_plan_fallback'

def test_model_plan_and_tool_call_are_executed_and_reflected(tmp_path):
    a,calls=make(tmp_path,[200])
    a.planner=SimpleNamespace(invoke=lambda _: {'steps':['query_order','validate_and_confirm_or_execute','verify_result']})
    a.tool_llm=SimpleNamespace(bind_tools=lambda *args,**kwargs:SimpleNamespace(invoke=lambda _:SimpleNamespace(tool_calls=[{'name':'query_order','args':{}}])))
    a.critic=SimpleNamespace(invoke=lambda _: {'retry_read':False,'stop':False})
    assert not chat(a).get('error');t=trace(a)
    assert t['planning']=='model_plan' and t['reflection']=='model_reflection'
    assert t['observations'][0]['protocol']=='model_tool_calls' and t['verified']
    assert calls==['GET']

def test_unsafe_plan_is_replaced_with_approved_plan(tmp_path):
    a,calls=make(tmp_path,[200]);a.planner=SimpleNamespace(invoke=lambda _: {'steps':['submit_case']})
    assert not chat(a).get('error')
    assert trace(a)['planning']=='validated_plan_fallback' and calls==['GET']

def test_refund_plan_reads_order_and_cases_before_confirmation(tmp_path):
    calls=[]
    def handler(r):
        if r.url.path=='/api/auth/me':return httpx.Response(200,json={'userId':'1'})
        calls.append(r.url.path)
        return httpx.Response(200,json={'status':'PAID'} if '/shop/orders/' in r.url.path else {'items':[]})
    a=Agent(httpx.Client(base_url='http://business',transport=httpx.MockTransport(handler)),Model(),str(tmp_path/'a.db'))
    a.model=SimpleNamespace(invoke=lambda _:Decision(intent='request_refund',order_id='12345678-1234-1234-1234-123456789012',reason='买错了'))
    result=a.chat(Chat(messages=[{'role':'user','content':'申请退款'}]),'Bearer '+'a'*64)
    assert result['requiresConfirmation']
    assert calls==['/api/shop/orders/12345678-1234-1234-1234-123456789012','/api/support/cases']
    assert [o['tool'] for o in trace(a)['observations']]==['query_order','query_cases']


def test_explicit_query_survives_model_routing_failure(tmp_path):
    a,calls=make(tmp_path,[200])
    def broken(_):raise TimeoutError()
    a.model=SimpleNamespace(invoke=broken)
    result=chat(a)
    assert result['decision']['intent']=='query_order' and not result.get('error')
    assert calls==['GET']
