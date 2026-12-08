"""优惠券只读工具只继承认证，不接受模型指定其他用户或管理员发券。"""
from unittest.mock import Mock
import pytest
from agent import Agent

def test_coupon_tool_is_owned_readonly():
    agent=object.__new__(Agent)
    agent.call=Mock(return_value={'items':[]})
    tools=agent.tools('Bearer fixture')
    tools['query_coupons'].invoke({'state':'AVAILABLE'})
    args=agent.call.call_args.args
    assert args[:2]==('Bearer fixture','GET')
    assert args[2].startswith('/api/me/coupons?')
    assert 'userId' not in tools['query_coupons'].args
    assert not any('issue' in name or 'claim' in name for name in tools)
    agent.call.reset_mock()
    with pytest.raises(ValueError):tools['query_coupons'].invoke({'state':'ADMIN'})
    agent.call.assert_not_called()

def test_eligibility_uses_server_cart_and_no_write_endpoint():
    agent=object.__new__(Agent)
    agent.call=Mock(side_effect=[{'items':[{'skuId':'9','quantity':'2','priceFen':'1'}]},{'items':[{'available':False,'reasonCode':'COUPON_THRESHOLD_NOT_MET'}]}])
    result=agent.tools('Bearer fixture')['query_coupon_eligibility'].invoke({})
    assert result['items'][0]['reasonCode']=='COUPON_THRESHOLD_NOT_MET'
    assert agent.call.call_args_list[0].args==('Bearer fixture','GET','/api/shop/cart')
    assert agent.call.call_args_list[1].args==('Bearer fixture','POST','/api/shop/checkout/coupons',{'items':[{'skuId':'9','quantity':'2'}]})

def test_coupon_chat_uses_authenticated_wallet_and_plan(tmp_path):
    import httpx,json
    from agent import Chat
    calls=[]
    def handler(request):
        calls.append((request.method,request.url.path,request.headers.get('authorization')))
        if request.url.path=='/api/auth/me':return httpx.Response(200,json={'userId':'7'})
        if request.url.path=='/api/me/coupons':return httpx.Response(200,json={'items':[{'title':'本人跑步券','faceFen':'5000','state':'AVAILABLE'}],'nextBefore':None})
        raise AssertionError('Unexpected business endpoint')
    model=Mock();model.invoke.side_effect=AssertionError('Deterministic coupon query needs no intent model')
    agent=Agent(httpx.Client(base_url='http://business',transport=httpx.MockTransport(handler)),model,str(tmp_path/'coupons.db'))
    auth='Bearer '+'a'*64
    result=agent.chat(Chat(messages=[{'role':'user','content':'查询我的优惠券'}]),auth)
    assert result['data']['items'][0]['faceFen']=='5000'
    assert '本人' in result['answer']
    assert result['data']['items'][0]['stateLabel']=='待使用'
    assert all(method=='GET' and token==auth for method,path,token in calls)
    with agent.db() as db:
        trace=json.loads(db.execute('SELECT summary FROM agent_runs ORDER BY rowid DESC LIMIT 1').fetchone()[0])
    assert trace['plan'][0]=='query_coupons'
    assert trace['observations'][0]['tool']=='query_coupons'
    # 下一轮模型只看到程序化答复，不应收到保存在会话结果中的本人券明细。
    from agent import Decision
    model.invoke.side_effect=None
    model.invoke.return_value=Decision(intent='clarify')
    agent.chat(Chat(session_id=result['session_id'],messages=[{'role':'user','content':'谢谢'}]),auth)
    assert model.invoke.called
    assert '本人跑步券' not in json.dumps(model.invoke.call_args_list,ensure_ascii=False,default=str)


def test_coupon_eligibility_answer_is_redacted_from_model_history():
    from agent import model_history_answer
    response={'answer':'私有券名：已被订单占用，面额50元','private_coupon_response':True}
    assert '私有券名' not in model_history_answer(response)
    assert '50' not in model_history_answer(response)
    assert model_history_answer({'answer':'公开规则'})=='公开规则'

def test_legacy_coupon_history_is_redacted_without_rewriting_response():
    from agent import model_history_answer
    old={'answer':'按当前购物车核对：私有券名称：未达到门槛。最终以结算复核为准。'}
    assert '私有券名称' not in model_history_answer(old)
    assert '私有券名称' in old['answer']
    wallet={'answer':'私有券名称','data':{'items':[{'userCouponId':'fixture'}]}}
    assert '私有券名称' not in model_history_answer(wallet)
    assert model_history_answer({'answer':'订单已查询','data':{'items':[{'id':'order'}]}})=='订单已查询'
