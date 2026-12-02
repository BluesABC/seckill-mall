"""执行真实负载脚本中的账号准备段，验证429中断后的持久恢复。"""
import json
from pathlib import Path
import textwrap
import uuid
import httpx
import pytest

def test_account_pool_resumes_and_reuses_without_registration(tmp_path):
    source=(Path(__file__).parents[1]/'tests/knowledge_candidate_soak.py').read_text(encoding='utf-8')
    block=textwrap.dedent(source[source.index('    import os\n'):source.index('    ids=[];stripes=set()')])
    block=block.replace("Path('/data/knowledge-test-private')",'private_directory')
    users={};registered=[];limit=[3]
    def handler(request):
        payload=json.loads(request.content)
        if request.url.path.endswith('/register'):
            if len(registered)>=limit[0]:return httpx.Response(429)
            users[payload['username']]=payload['password'];registered.append(payload['username']);return httpx.Response(201)
        assert users[payload['username']]==payload['password']
        return httpx.Response(200,json={'token':uuid.uuid4().hex*2})
    private=tmp_path/'private'
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        def prepare():
            scope={'Path':Path,'json':json,'uuid':uuid,'client':client,'private_directory':private}
            exec(block,scope);return scope['auths']
        with pytest.raises(httpx.HTTPStatusError):prepare()
        saved=json.loads((private/'accounts.json').read_text())
        assert sum(x['registered'] for x in saved)==3 and len(saved)==4
        assert (private.stat().st_mode&0o777)==0o700
        assert ((private/'accounts.json').stat().st_mode&0o777)==0o600
        limit[0]=10
        assert len(prepare())==10 and len(registered)==10
        assert len(prepare())==10 and len(registered)==10
