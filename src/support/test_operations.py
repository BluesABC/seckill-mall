"""HTTP边界的就绪和隐私测试，真实依赖用受控替身。"""
import logging
import httpx
from fastapi.testclient import TestClient
import agent
from test_agent import setup


def test_ready_and_private_observation(setup,monkeypatch,caplog):
    make,_=setup
    a=make()
    monkeypatch.setattr(agent,'instance',a)
    with TestClient(agent.app) as client:
        caplog.set_level(logging.INFO,logger='uvicorn.error')
        response=client.get('/health/ready?private=secret',headers={'Authorization':'Bearer hidden'})
        assert response.status_code==200
        assert response.headers['X-Request-ID']
        assert response.headers['Cache-Control']=='no-store'
        assert 'secret' not in caplog.text and 'hidden' not in caplog.text
        def fail(*args,**kwargs):raise httpx.ConnectError('private host')
        monkeypatch.setattr(a.backend,'get',fail)
        response=client.get('/health/ready')
        assert response.status_code==503
        assert 'private host' not in response.text
        assert client.get('/health/live').status_code==200


def test_capacity_rejection_does_not_touch_business(setup,monkeypatch):
    from threading import BoundedSemaphore
    make,calls=setup
    a=make()
    gate=BoundedSemaphore(1)
    gate.acquire()
    monkeypatch.setattr(agent,'capacity',gate)
    monkeypatch.setattr(agent,'instance',a)
    with TestClient(agent.app) as client:
        response=client.post('/api/support/chat',headers={'Authorization':'Bearer '+'a'*64},json={'messages':[{'role':'user','content':'查询订单'}]})
        assert response.status_code==429 and calls==[]
        gate.release()
        # 拒绝分支不能错误释放未取得的容量。
        assert gate.acquire(blocking=False)
        gate.release()


def test_tool_log_uses_request_id_without_arguments(setup,monkeypatch,caplog):
    import json
    from test_agent import TOKEN
    make,_=setup
    monkeypatch.setattr(agent,'instance',make(intent='query_order'))
    caplog.set_level(logging.INFO,logger='uvicorn.error')
    with TestClient(agent.app) as client:
        response=client.post('/api/support/chat',headers={'Authorization':TOKEN},json={'messages':[{'role':'user','content':'查询订单'}]})
        assert response.status_code==200
    events=[json.loads(r.message) for r in caplog.records if r.message.startswith('{')]
    tools=[e for e in events if e.get('stage')=='tool']
    assert tools and all(e['request_id']==response.headers['X-Request-ID'] for e in tools)
    assert TOKEN not in caplog.text and 'amount_fen' not in caplog.text


def test_http_200_business_failure_is_counted(monkeypatch):
    from types import SimpleNamespace
    from observability import Metrics
    m=Metrics()
    monkeypatch.setattr(agent,'metrics',m)
    monkeypatch.setattr(agent,'instance',SimpleNamespace(chat=lambda *args:{'answer':'暂不可用','error':True}))
    with TestClient(agent.app) as client:
        r=client.post('/api/support/chat',headers={'Authorization':'Bearer '+'a'*64},json={'messages':[{'role':'user','content':'测试'}]})
        assert r.status_code==200 and r.json()['error']
    assert 'mall_support_failures_total{kind="business"} 1' in m.render()
