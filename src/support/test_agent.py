"""使用真实LangGraph和LangChain工具，业务HTTP替身只用于编排边界测试。"""
import json
import uuid
import httpx
import pytest
from agent import Agent, Chat, Decision

TOKEN = 'Bearer ' + 'a'*64
ORDER = str(uuid.uuid4())


class Model:
    def __init__(self, **values):
        self.value = Decision(**values)
    def invoke(self, _):
        return self.value


@pytest.fixture
def setup(tmp_path):
    calls = []
    def handler(r):
        calls.append((r.method, r.url.path, json.loads(r.content) if r.content else None))
        if r.url.path == '/api/auth/me':
            return httpx.Response(200, json={'userId': '1' if r.headers['authorization']==TOKEN else '2'})
        if r.url.path.startswith('/api/shop/orders'):
            return httpx.Response(200, json={'id': ORDER, 'status': 'PAID', 'amount_fen': '12345'})
        return httpx.Response(200, json={'status': 'SUBMITTED', 'id': 'case1'})
    client = httpx.Client(base_url='http://business', transport=httpx.MockTransport(handler))
    def make(**kwargs):
        return Agent(client, Model(**kwargs), str(tmp_path/'state.db'))
    return make, calls


def chat(agent, text='测试', auth=TOKEN, confirmation=None):
    return agent.chat(Chat(messages=[{'role':'user','content':text}], confirmation=confirmation),auth)


def test_order_data_comes_from_tool(setup):
    make,calls=setup
    result=chat(make(intent='query_order',order_id=ORDER))
    assert result['data']['amount_fen']=='12345'
    assert any(c[1]=='/api/shop/orders/'+ORDER for c in calls)


def test_cart_requires_confirmation_and_replay_is_safe(setup):
    make,calls=setup
    a=make(intent='add_to_cart',sku_id='12',quantity=2)
    proposed=chat(a)
    assert not any(c[0]=='PUT' for c in calls)
    token=proposed['confirmation']
    first=chat(a,confirmation=token)
    assert first==chat(a,confirmation=token)
    assert len([c for c in calls if c[0]=='PUT'])==1


def test_confirmation_is_owned_and_persistent(setup):
    make,calls=setup
    proposed=chat(make(intent='add_to_cart',sku_id='12',quantity=2))
    token=proposed['confirmation']
    assert chat(make(),auth='Bearer '+'b'*64,confirmation=token)['error']
    assert not any(c[0]=='PUT' for c in calls)
    assert not chat(make(),confirmation=token).get('error')


def test_refund_is_only_application(setup):
    make,calls=setup
    a=make(intent='request_refund',order_id=ORDER,reason='买错了')
    proposed=chat(a)
    assert calls[-1][0]=='GET'
    result=chat(a,confirmation=proposed['confirmation'])
    assert '申请已提交' in result['answer']
    assert calls[-1][1]=='/api/support/cases'
    assert calls[-1][2]['kind']=='REFUND'


def test_return_rejects_unreceived_order(setup):
    make,_=setup
    result=chat(make(intent='request_refund',order_id=ORDER,reason='退货',return_goods=True))
    assert 'confirmation' not in result


def test_missing_quantity_does_not_guess(setup):
    make,calls=setup
    assert 'confirmation' not in chat(make(intent='add_to_cart',sku_id='12'))
    assert not any(c[0]=='PUT' for c in calls)


def test_human_stops_automatic_actions(setup):
    make,calls=setup
    chat(make(),'请转人工')
    a=make(intent='add_to_cart',sku_id='12',quantity=1)
    assert 'confirmation' not in chat(a)
    assert len([c for c in calls if c[0]=='POST'])==1


def test_no_auth_no_business_call(setup):
    make,calls=setup
    with pytest.raises(Exception):chat(make(),auth='')
    assert not calls


def test_expired_confirmation_never_writes(setup):
    make,calls=setup
    a=make(intent='add_to_cart',sku_id='12',quantity=2)
    p=chat(a)
    with a.db() as db:db.execute('UPDATE pending SET expires=0')
    assert chat(a,confirmation=p['confirmation'])['error']
    assert not any(c[0]=='PUT' for c in calls)


def test_concurrent_confirmation_only_one_write(setup):
    from concurrent.futures import ThreadPoolExecutor
    make,calls=setup
    a=make(intent='add_to_cart',sku_id='12',quantity=2)
    p=chat(a)
    def confirm(_):
        from fastapi import HTTPException
        try:
            return chat(a,confirmation=p['confirmation'])
        except HTTPException as error:
            assert error.status_code==409
            return {'error':True}
    with ThreadPoolExecutor(2) as pool:
        results=list(pool.map(confirm,range(2)))
    assert any(not r.get('error') for r in results)
    assert len([c for c in calls if c[0]=='PUT'])==1


def test_escalation_revokes_pending_actions(setup):
    make,calls=setup
    a=make(intent='add_to_cart',sku_id='12',quantity=2)
    p=chat(a)
    chat(a,'转人工')
    chat(a,confirmation=p['confirmation'])
    assert not any(c[0]=='PUT' for c in calls)


def test_tool_error_does_not_claim_success_or_retry_write(tmp_path):
    count=[]
    def handler(r):
        if r.url.path=='/api/auth/me':return httpx.Response(200,json={'userId':'1'})
        count.append(r.method)
        return httpx.Response(503,json={'code':'DOWN'})
    a=Agent(httpx.Client(base_url='http://business',transport=httpx.MockTransport(handler)),Model(intent='add_to_cart',sku_id='12',quantity=1),str(tmp_path/'a.db'))
    p=chat(a)
    assert chat(a,confirmation=p['confirmation'])['error']
    assert chat(a,confirmation=p['confirmation'])['error']
    assert count==['PUT']


def test_user_cannot_supply_identity():
    with pytest.raises(Exception):Chat(messages=[{'role':'user','content':'hi'}],user_id='999')


def test_product_card_parameters_do_not_depend_on_model(setup):
    make,calls=setup
    a=make(intent='add_to_cart',sku_id='999',quantity=9)
    p=a.chat(Chat(messages=[{'role':'user','content':'确认选中商品'}],cart_choice={'sku_id':'12','quantity':2}),TOKEN)
    assert not any(c[0]=='PUT' for c in calls)
    chat(a,confirmation=p['confirmation'])
    assert [c[2] for c in calls if c[0]=='PUT']==[{'skuId':'12','quantity':'2','mode':'minimum'}]


def test_asks_size_then_quantity_and_keeps_product(tmp_path):
    writes=[]
    def handler(r):
        if r.url.path=='/api/auth/me':return httpx.Response(200,json={'userId':'1'})
        if r.url.path=='/api/goods/catalog':return httpx.Response(200,json={'items':[]})
        if r.url.path=='/api/support/knowledge':return httpx.Response(200,json={'items':[{'skuId':'12','sizeEu':'42','title':'Nike Test'}]})
        writes.append(json.loads(r.content));return httpx.Response(200,json={'status':'SAVED'})
    a=Agent(httpx.Client(base_url='http://business',transport=httpx.MockTransport(handler)),Model(intent='add_to_cart',product_name='Nike Test'),str(tmp_path/'a.db'))
    first=chat(a,'我要买Nike Test');assert first['missing_slots']==['size']
    a.model=Model(intent='clarify',size='42')
    second=chat(a,'42码');assert second['missing_slots']==['quantity']
    a.model=Model(intent='clarify',quantity=2)
    third=chat(a,'2双');assert third['requiresConfirmation']
    assert not writes
    chat(a,confirmation=third['confirmation'])
    assert writes==[{'skuId':'12','quantity':'2','mode':'minimum'}]


def test_new_cart_command_interrupts_human_and_revokes_old_confirmation(setup):
    make,calls=setup
    a=make(intent='add_to_cart',sku_id='12',quantity=2)
    old=chat(a)['confirmation']
    chat(a,'请转人工')
    new=chat(a,'把商品加入购物车')
    assert new.get('requiresConfirmation')
    assert chat(a,confirmation=old).get('error')
    assert not chat(a,confirmation=new['confirmation']).get('error')
    assert len([c for c in calls if c[0]=='PUT'])==1
    assert len([c for c in calls if c[1]=='/api/support/cases'])==1


def test_new_order_query_interrupts_failure_escalation(setup):
    make,calls=setup
    a=make(intent='query_order',order_id=ORDER)
    chat(a,'转人工')
    with a.db() as db:db.execute('UPDATE sessions SET failures=2')
    result=chat(a,'查另一个订单')
    assert result['decision']['intent']=='query_order'
    assert result['data']['id']==ORDER


def test_refund_remembers_order_and_only_asks_reason(setup):
    make,calls=setup
    a=make(intent='request_refund')
    assert chat(a,'我要退款')['missing_slots']==['order_id','reason']
    a.model=Model(intent='clarify')
    r=chat(a,ORDER)
    assert r['missing_slots']==['reason'] and r['decision']['order_id']==ORDER
    r=chat(a,'订单号：'+ORDER)
    assert r['missing_slots']==['reason']
    a.model=Model(intent='request_refund',reason='尺码不合适')
    r=chat(a,'尺码不合适')
    assert r['requiresConfirmation']
    assert any(c[1]=='/api/shop/orders/'+ORDER for c in calls)


def test_session_history_is_owned_and_survives_restart(setup):
    make,_=setup
    sid=str(uuid.uuid4())
    a=make()
    a.chat(Chat(messages=[{'role':'user','content':'第一轮'}],session_id=sid),TOKEN)
    assert make().history(sid,TOKEN)['turns'][0]['question']=='第一轮'
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as error:
        a.history(sid,'Bearer '+'b'*64)
    assert error.value.status_code==404
    with pytest.raises(HTTPException):
        a.chat(Chat(messages=[{'role':'user','content':'越权'}],session_id=sid),'Bearer '+'b'*64)


def test_session_confirmation_does_not_cross_sessions(setup):
    make,calls=setup
    a=make(intent='add_to_cart',sku_id='12',quantity=2)
    one,two=str(uuid.uuid4()),str(uuid.uuid4())
    result=a.chat(Chat(messages=[{'role':'user','content':'测试'}],session_id=one),TOKEN)
    other=a.chat(Chat(messages=[{'role':'user','content':'确认'}],session_id=two,confirmation=result['confirmation']),TOKEN)
    assert other['error']
    assert not any(c[0]=='PUT' for c in calls)


def test_session_list_contains_only_owned_conversations(setup):
    make,_=setup
    a=make()
    one,two=str(uuid.uuid4()),str(uuid.uuid4())
    for sid,auth in [(one,TOKEN),(two,'Bearer '+'b'*64)]:
        a.chat(Chat(messages=[{'role':'user','content':'测试'}],session_id=sid),auth)
    assert [x['id'] for x in a.list_sessions(TOKEN)['items']]==[one]
    assert a.list_sessions(TOKEN)['items'][0]['turn_count']==1


def test_session_lock_released_after_graph_failure(setup):
    from types import SimpleNamespace
    make,_=setup
    a=make()
    sid=str(uuid.uuid4())
    original=a.graph
    def fail(_):
        raise RuntimeError('injected graph failure')
    a.graph=SimpleNamespace(invoke=fail)
    with pytest.raises(RuntimeError):
        a.chat(Chat(messages=[{'role':'user','content':'测试'}],session_id=sid),TOKEN)
    a.graph=original
    assert a.chat(Chat(messages=[{'role':'user','content':'恢复'}],session_id=sid),TOKEN)['session_id']==sid


def test_existing_state_permissions_are_restricted(setup):
    import os
    make,_=setup
    a=make()
    os.chmod(a.path,0o644)
    make()
    assert os.stat(a.path).st_mode & 0o777==0o600


@pytest.mark.parametrize('reply',['42码','42码的','我要42码的'])
def test_size_followup_cannot_replace_selected_style(tmp_path,reply):
    queries=[]
    def handler(r):
        if r.url.path=='/api/auth/me':return httpx.Response(200,json={'userId':'1'})
        if r.url.path=='/api/goods/catalog':return httpx.Response(200,json={'items':[]})
        queries.append(json.loads(r.content)['messages'][-1]['content'])
        return httpx.Response(200,json={'items':[{'skuId':'12','sizeEu':'42','title':'AERO/01'}]})
    a=Agent(httpx.Client(base_url='http://business',transport=httpx.MockTransport(handler)),Model(intent='add_to_cart',product_name='AERO/01'),str(tmp_path/'a.db'))
    chat(a,'我要买AERO/01')
    a.model=Model(intent='clarify',product_name='其他42码鞋款',size='42',quantity=2)
    result=chat(a,reply)
    assert result['decision']['product_name']=='AERO/01'
    assert result['missing_slots']==['quantity']
    assert all('AERO/01' in q for q in queries)


def test_exact_style_reads_all_sizes_without_prefix_collision(tmp_path):
    def handler(r):
        if r.url.path=='/api/auth/me':return httpx.Response(200,json={'userId':'1'})
        if r.url.path=='/api/goods/catalog':
            return httpx.Response(200,json={'items':[
                {'goodsId':'1','title':'AERO/01 WOMEN · 跑步鞋'},
                {'goodsId':'2','title':'AERO/01 · 竞速跑鞋'}]})
        assert r.url.path=='/api/goods/2'
        return httpx.Response(200,json={'items':[
            {'skuId':'21','title':'AERO/01 · 竞速跑鞋','sizeEu':'42','unallocatedStock':'10'},
            {'skuId':'22','title':'AERO/01 · 竞速跑鞋','sizeEu':'43','unallocatedStock':'0'}]})
    a=Agent(httpx.Client(base_url='http://business',transport=httpx.MockTransport(handler)),Model(intent='add_to_cart',product_name='AERO/01'),str(tmp_path/'a.db'))
    first=chat(a,'我要买AERO/01')
    assert 'items' in first, first
    assert [x['skuId'] for x in first['items']]==['21']
    a.model=Model(intent='add_to_cart',size='42')
    result=chat(a,'42码的')
    assert result['decision']['sku_id']=='21'
    assert result['missing_slots']==['quantity']
