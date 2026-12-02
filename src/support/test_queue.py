"""真实ASGI排队边界：50受理上限、排队超时不启动业务、容量恢复。"""
import asyncio
import httpx
import agent


def test_fifty_waiters_and_timeout_cleanup(monkeypatch):
    calls=[]
    monkeypatch.setattr(agent,'QUEUE_TIMEOUT_SECONDS',0.2)
    monkeypatch.setattr(agent,'chat',lambda *args:calls.append(1) or {'answer':'ok'})
    async def run():
        async with agent.app.router.lifespan_context(agent.app):
            agent.app.state.execution_slots=asyncio.Semaphore(0)
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=agent.app),base_url='http://test') as c:
                async def send():return await c.post('/api/support/chat',headers={'Authorization':'Bearer '+'a'*64},json={'messages':[{'role':'user','content':'测试'}]})
                responses=await asyncio.gather(*(send() for _ in range(51)))
                assert sum(r.status_code==429 for r in responses)==1
                assert sum(r.status_code==503 for r in responses)==50
                assert calls==[]
                agent.app.state.execution_slots=asyncio.Semaphore(4)
                assert (await send()).status_code==200
                assert calls==[1]
    asyncio.run(run())


def test_cancelled_http_keeps_slot_until_business_finishes(monkeypatch):
    import threading
    from types import SimpleNamespace
    from fastapi import Request
    started,finish=threading.Event(),threading.Event()
    def business(*_):
        started.set()
        assert finish.wait(5)
        return {'answer':'ok'}
    monkeypatch.setattr(agent,'chat',business)
    async def run():
        async with agent.app.router.lifespan_context(agent.app):
            agent.app.state.execution_slots=asyncio.Semaphore(1)
            async def connected():return False
            request=SimpleNamespace(app=agent.app,is_disconnected=connected)
            body=agent.Chat(messages=[{'role':'user','content':'测试'}])
            task=asyncio.create_task(agent.queued_chat(request,body,'Bearer '+'a'*64))
            try:
                assert await asyncio.to_thread(started.wait,2)
                task.cancel()
                try:await task
                except asyncio.CancelledError:pass
                assert agent.app.state.execution_slots.locked()
                assert len(agent.app.state.running_tasks)==1
            finally:
                finish.set()
            await asyncio.gather(*agent.app.state.running_tasks)
            await asyncio.sleep(0)
            assert not agent.app.state.execution_slots.locked()
            assert not agent.app.state.running_tasks
    asyncio.run(run())
