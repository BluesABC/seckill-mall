"""在完整客服图中验证工具选择、只读参数、按码推荐和失败降级。"""
import json
from unittest.mock import Mock

import httpx
import pytest
from agent import Agent, Chat, RankingArgs, ranking_request


@pytest.mark.parametrize("args", [{"limit":11},{"limit":True},{"window":"90d"},{"userId":"7"}])
def test_invalid_args(args):
    with pytest.raises(ValueError):
        RankingArgs.model_validate(args)


@pytest.mark.parametrize("text", ["上个季度的销售排行","2026Q3热卖鞋款","销量排行规则","查订单"])
def test_other_intents(text):
    assert ranking_request(text) is None


@pytest.mark.parametrize("case", ["ok","tampered","empty","offline","missing"])
def test_ranking_graph(tmp_path, monkeypatch, case):
    monkeypatch.setenv("MALL_KNOWLEDGE_INDEX","unused")
    calls = []
    def respond(request):
        if request.url.path == "/api/auth/me":
            return httpx.Response(200,json={"userId":"7"})
        assert request.method == "GET" and request.url.path == "/api/goods/rankings"
        assert dict(request.url.params) == {"window":"30d","limit":"2"}
        calls.append(request.url)
        if case == "offline":
            return httpx.Response(503)
        items = [{"rank":1,"title":"COURT/02","soldUnits":"9","availableSizes":["40"],"inStock":True},
                 {"rank":2,"title":"AERO/01","soldUnits":"8","availableSizes":["42"],"inStock":True}]
        return httpx.Response(200,json={"demo":True,"items":[] if case=="empty" else items})

    agent = Agent(httpx.Client(base_url="http://business",transport=httpx.MockTransport(respond)),
                  Mock(),str(tmp_path/"support.sqlite"))
    # 单步查榜只让模型选择一次工具，计划和结果校验在服务端完成。
    agent.planner = Mock()
    agent.critic = Mock()
    agent.tool_llm = Mock()
    bound = agent.tool_llm.bind_tools.return_value
    bound.invoke.return_value.tool_calls = [{"name":"query_goods_rankings",
        "args":{"window":"30d","limit":9 if case=="tampered" else 2}}]
    size = "43" if case=="missing" else "42"
    result = agent.chat(Chat(messages=[{"role":"user","content":f"近30天销量排行榜前二，推荐{size}码"}]),
                        "Bearer "+"a"*64)
    agent.planner.invoke.assert_not_called()
    agent.critic.invoke.assert_not_called()
    assert agent.tool_llm.bind_tools.call_args.args[0][0].name == "query_goods_rankings"
    assert len(calls) == (2 if case=="offline" else 1)
    with agent.db() as db:
        trace = json.loads(db.execute("SELECT summary FROM agent_runs").fetchone()[0])
    protocol = trace["observations"][0]["protocol"]
    assert protocol == ("validated_plan_fallback" if case=="tampered" else "model_tool_calls")
    answer = result["answer"]
    assert "COURT/02" not in answer
    if case=="offline":
        assert result["error"] and "推荐" not in answer
    elif case in ("empty","missing"):
        assert "暂无" in answer and "AERO/01" not in answer
    else:
        assert "演示销量榜" in answer and "第2名 AERO/01，售出 8 双" in answer
    if case=="ok":
        follow = agent.chat(Chat(session_id=result["session_id"],
            messages=[{"role":"user","content":"那43码呢？"}]),"Bearer "+"a"*64)
        assert "暂无 43 码" in follow["answer"] and len(calls)==2
        assert ranking_request("那43码呢？") is None
