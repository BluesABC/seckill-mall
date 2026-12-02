"""独立客服真实模型60秒0.5请求/秒稳态样本；保存逐请求证据，不代表生产容量。"""
import concurrent.futures
import json
import threading
import time
import uuid
from pathlib import Path
import httpx

report=Path('tests/reports/wsl/support-sustained-real.json')
results=[]
lock=threading.Lock()
with httpx.Client(base_url='http://127.0.0.1:18891',timeout=125) as c:
    auths=[]
    for _ in range(3):
        account={'username':'steady_'+uuid.uuid4().hex[:10],'password':uuid.uuid4().hex}
        c.post('/api/auth/register',json=account).raise_for_status()
        r=c.post('/api/auth/login',json=account);r.raise_for_status()
        auths.append({'Authorization':'Bearer '+r.json()['token']})
    started=time.monotonic()
    def save():
        payload={'scope':'WSL real model, 60-second arrival window, 0.5 requests/s, read-only','requests':results}
        tmp=report.with_suffix('.tmp')
        tmp.write_text(json.dumps(payload,indent=2));tmp.replace(report)
    def request(index):
        begin=time.monotonic()
        try:
            r=c.post('/api/support/chat',headers=auths[index%3],json={'session_id':str(uuid.uuid4()),'messages':[{'role':'user','content':'查询我的订单'}]})
            row={'index':index,'status':r.status_code,'error':bool(r.json().get('error',False)),'elapsed_ms':round((time.monotonic()-begin)*1000,2)}
        except Exception:row={'index':index,'status':0,'error':True,'elapsed_ms':round((time.monotonic()-begin)*1000,2)}
        with lock:results.append(row);save()
    with concurrent.futures.ThreadPoolExecutor(10) as pool:
        jobs=[]
        for index in range(30):
            delay=started+index*2-time.monotonic()
            if delay>0:time.sleep(delay)
            jobs.append(pool.submit(request,index))
        for job in jobs:job.result()
    assert len(results)==30 and all(r['status']==200 and not r['error'] for r in results), 'see report'
    print('PASS steady arrival: 30/30 successful real model queries')
