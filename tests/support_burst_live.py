"""独立18891真实模型8并发只读突发；测拒绝和恢复，不是持续容量/生产SLA。"""
import os
import concurrent.futures
import hashlib
import json
import threading
import time
import uuid
from pathlib import Path
import httpx

base='http://127.0.0.1:18891'
count=int(os.getenv('SUPPORT_BURST_COUNT','8'))
assert 1<=count<=50
with httpx.Client(base_url=base,timeout=125) as c:
    auths=[]
    for _ in range((count+9)//10):
        account={'username':'burst_'+uuid.uuid4().hex[:10],'password':uuid.uuid4().hex}
        c.post('/api/auth/register',json=account).raise_for_status()
        response=c.post('/api/auth/login',json=account);response.raise_for_status()
        auths.append({'Authorization':'Bearer '+response.json()['token']})
    ids=[];stripes=set()
    while len(ids)<count:
        sid=str(uuid.uuid4());stripe=int(hashlib.sha256(sid.encode()).hexdigest()[:8],16)%256
        if stripe not in stripes:ids.append(sid);stripes.add(stripe)
    barrier=threading.Barrier(count)
    def request(index):
        sid=ids[index];auth=auths[index//10]
        barrier.wait();started=time.monotonic()
        try:
            r=c.post('/api/support/chat',headers=auth,json={'session_id':sid,'messages':[{'role':'user','content':'查询我的订单'}]})
            try:error=bool(r.json().get('error',False))
            except ValueError:error=True
            return {'status':r.status_code,'error':error,'elapsed_ms':round((time.monotonic()-started)*1000,2)}
        except httpx.RequestError:return {'status':0,'error':True,'elapsed_ms':round((time.monotonic()-started)*1000,2)}
    with concurrent.futures.ThreadPoolExecutor(count) as pool:results=list(pool.map(request,range(count)))
    output={'scope':f'WSL single burst {count} concurrent, real model, read-only, not sustained capacity','requests':results}
    Path('tests/reports/wsl/support-burst-real.json').write_text(json.dumps(output,indent=2))
    assert all(r['status'] in (200,429) for r in results),output
    assert all(r['status']==200 for r in results),output
    assert all(not r['error'] for r in results if r['status']==200),output
    r=c.post('/api/support/chat',headers=auths[0],json={'session_id':str(uuid.uuid4()),'messages':[{'role':'user','content':'查询我的订单'}]})
    output['recovery_status']=r.status_code
    output['recovery_ok']=r.status_code==200 and not r.json().get('error',False)
    Path('tests/reports/wsl/support-burst-real.json').write_text(json.dumps(output,indent=2))
    assert output['recovery_ok'],output
    print('PASS burst admission and recovery', {status:sum(x['status']==status for x in results) for status in (200,429)})
