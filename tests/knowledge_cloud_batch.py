"""云端50在途闭环5分钟真实模型样本，只读专属账号；逐请求保存，无库存/资金写。"""
import concurrent.futures
import hashlib
import json
import os
import threading
import time
import uuid
from pathlib import Path
import httpx

report=Path('/tmp/knowledge-cloud-batch.json')
run_id=os.getenv('SUPPORT_SOAK_RUN_ID',uuid.uuid4().hex)
report.write_text(json.dumps({'run_id':run_id,'status':'STARTING','requests':[]}))
rows=[];lock=threading.Lock();barrier=threading.Barrier(50)
with httpx.Client(base_url='https://mall.zofolio.top',timeout=125,trust_env=False) as c:
    auths=[]
    for _ in range(5):
        account={'username':'soak_'+uuid.uuid4().hex[:12],'password':uuid.uuid4().hex}
        c.post('/api/auth/register',json=account).raise_for_status()
        r=c.post('/api/auth/login',json=account);r.raise_for_status()
        auths.append({'Authorization':'Bearer '+r.json()['token']})
    ids=[];stripes=set()
    while len(ids)<50:
        sid=str(uuid.uuid4());stripe=int(hashlib.sha256(sid.encode()).hexdigest()[:8],16)%256
        if stripe not in stripes:ids.append(sid);stripes.add(stripe)
    started=time.monotonic();until=started+120
    def worker(index):
        barrier.wait()
        for _ in range(1):
            begin=time.monotonic()
            try:
                r=c.post('/api/support/chat',headers=auths[index//10],json={'session_id':ids[index],'messages':[{'role':'user','content':'账号登录失效后需要重新注册吗？'}]})
                row={'worker':index,'start_ms':round((begin-started)*1000,2),'status':r.status_code,'error':bool(r.json().get('error',False)) or not bool(r.json().get('citations')),'elapsed_ms':round((time.monotonic()-begin)*1000,2)}
            except Exception:row={'worker':index,'start_ms':round((begin-started)*1000,2),'status':0,'error':True,'elapsed_ms':round((time.monotonic()-begin)*1000,2)}
            with lock:
                rows.append(row)
                tmp=report.with_suffix('.tmp');tmp.write_text(json.dumps({'run_id':run_id,'scope':'cloud real model 50 simultaneous knowledge requests, one batch','requests':rows}));tmp.replace(report)
            if row['status']!=200 or row['error']:
                break  # 负载失败保留证据，不以快速失败重试放大生产负载。
    with concurrent.futures.ThreadPoolExecutor(50) as pool:list(pool.map(worker,range(50)))
    result=json.loads(report.read_text())
    timings=sorted(r['elapsed_ms'] for r in rows)
    result['summary']={'requests':len(rows),'failures':sum(r['status']!=200 or r['error'] for r in rows),'p95_ms':timings[(95*len(timings)+99)//100-1],'maximum_ms':timings[-1],'elapsed_seconds':round(time.monotonic()-started,2)}
    result['gate_passed']=result['summary']['failures']==0 and result['summary']['p95_ms']<=60000
    report.write_text(json.dumps(result))
    print('KNOWLEDGE_BATCH='+json.dumps(result['summary']))
