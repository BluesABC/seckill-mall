"""候选真实HTTP五分钟50用户闭环，隔离客服库；业务调用只允许GET。"""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import threading
import time
import uuid
import httpx
import uvicorn
from start_support import bootstrap
bootstrap()
import agent

agent.instance=agent.Agent()
original=agent.instance.call
def readonly(auth,method,path,body=None):
    if method!='GET':raise AssertionError('BUSINESS_WRITE_ATTEMPTED')
    return original(auth,method,path,body)
agent.instance.call=readonly
server=uvicorn.Server(uvicorn.Config(agent.app,host='127.0.0.1',port=18099,access_log=False,log_level='critical'))
thread=threading.Thread(target=server.run,daemon=True);thread.start()
for _ in range(100):
    if server.started:break
    time.sleep(.1)
if not server.started:raise RuntimeError('CANDIDATE_HTTP_NOT_READY')
report=Path('/data/knowledge-soak.json');rows=[];lock=threading.Lock();barrier=threading.Barrier(50);stop=threading.Event()
questions=[('账号登录失效后需要重新注册吗？','无需重新注册'),('加购会占库存吗？','不预留库存'),('购物车能保证后续有货吗？','不能保证后续有货'),('支付方式应该以哪里为准？','收银台')]
with httpx.Client(timeout=125,trust_env=False,limits=httpx.Limits(max_connections=60,max_keepalive_connections=60)) as client:
    import os
    private=Path('/data/knowledge-test-private');private.mkdir(mode=0o700,exist_ok=True);os.chmod(private,0o700)
    pool_path=private/'accounts.json'
    pool=json.loads(pool_path.read_text()) if pool_path.exists() else []
    def persist_pool():
        temporary=pool_path.with_suffix('.tmp')
        descriptor=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
        with os.fdopen(descriptor,'w') as stream:json.dump(pool,stream)
        os.chmod(temporary,0o600);temporary.replace(pool_path)
    auths=[]
    for index in range(10):
        if index>=len(pool):
            pool.append({'username':'kbload_'+uuid.uuid4().hex[:12],'password':uuid.uuid4().hex,'registered':False});persist_pool()
        entry=pool[index];account={key:entry[key] for key in ('username','password')}
        if not entry['registered']:
            registration=client.post('https://mall.zofolio.top/api/auth/register',json=account)
            if registration.status_code!=409:registration.raise_for_status()
        response=client.post('https://mall.zofolio.top/api/auth/login',json=account);response.raise_for_status()
        if not entry['registered']:entry['registered']=True;persist_pool()
        auths.append({'Authorization':'Bearer '+response.json()['token']})
    ids=[];stripes=set()
    while len(ids)<50:
        sid=str(uuid.uuid4());stripe=int(hashlib.sha256(sid.encode()).hexdigest()[:8],16)%256
        if stripe not in stripes:ids.append(sid);stripes.add(stripe)
    started=time.monotonic();until=started+300
    def worker(index):
        barrier.wait();iteration=0
        while time.monotonic()<until and not stop.is_set():
            question,term=questions[(index+iteration)%len(questions)];begin=time.monotonic()
            try:
                response=client.post('http://127.0.0.1:18099/api/support/chat',headers=auths[index//5],json={'session_id':ids[index],'messages':[{'role':'user','content':question}]})
                body=response.json();ok=response.status_code==200 and bool(body.get('citations')) and term in body.get('answer','') and not body.get('error') and not body.get('confirmation')
                row={'worker':index,'iteration':iteration,'status':response.status_code,'correct_evidence':ok,'knowledge_status':body.get('knowledge_status'),'error':bool(body.get('error')),'citation_ids':[x.get('chunk_id') for x in body.get('citations',[])],'request_id':response.headers.get('X-Request-ID'),'start_ms':round((begin-started)*1000,2),'elapsed_ms':round((time.monotonic()-begin)*1000,2)}
            except Exception as exc:row={'worker':index,'iteration':iteration,'status':0,'correct_evidence':False,'error_type':type(exc).__name__,'start_ms':round((begin-started)*1000,2),'elapsed_ms':round((time.monotonic()-begin)*1000,2)}
            with lock:
                rows.append(row)
                temporary=report.with_suffix('.tmp');temporary.write_text(json.dumps({'status':'RUNNING','requests':rows}));temporary.replace(report)
            if not row['correct_evidence']:stop.set();break
            iteration+=1
            # 10账号各5并发，最短16秒间隔保持每账号不超过20次/分钟。
            stop.wait(max(0,min(until-time.monotonic(),16-(time.monotonic()-begin))))
    with concurrent.futures.ThreadPoolExecutor(50) as pool:list(pool.map(worker,range(50)))
elapsed=time.monotonic()-started;timings=sorted(x['elapsed_ms'] for x in rows)
summary={'requests':len(rows),'failures':sum(not x['correct_evidence'] for x in rows),'p95_ms':timings[(95*len(timings)+99)//100-1],'maximum_ms':timings[-1],'elapsed_seconds':round(elapsed,2),'workers':50,'target_seconds':300}
result={'summary':summary,'gate_passed':summary['failures']==0 and elapsed>=300 and summary['p95_ms']<=60000,'scope':'candidate actual HTTP; 4 execution slots / 50 admitted; real model and Java USER identities; isolated state; business GET only; excludes public gateway','requests':rows}
result['verification_failure_counts']=dict(agent.metrics.verification_failures) if 'agent' in globals() else {}
report.write_text(json.dumps(result));server.should_exit=True;thread.join(timeout=10)
print(json.dumps(result))
