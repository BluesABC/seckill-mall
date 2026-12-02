"""独立support-lab真实模型在途优雅停止/重启；只读查询，不删除卷。"""
import concurrent.futures
import datetime
import json
import subprocess
import time
import uuid
from pathlib import Path
import httpx

name='seckill-mall-support-lab-support-1'
with httpx.Client(base_url='http://127.0.0.1:18891',timeout=120) as c:
    account={'username':'drain_'+uuid.uuid4().hex[:10],'password':uuid.uuid4().hex}
    c.post('/api/auth/register',json=account).raise_for_status()
    r=c.post('/api/auth/login',json=account);r.raise_for_status()
    auth={'Authorization':'Bearer '+r.json()['token']}
    sid=str(uuid.uuid4())
    since=datetime.datetime.now(datetime.timezone.utc).isoformat()
    with concurrent.futures.ThreadPoolExecutor(1) as pool:
        future=pool.submit(c.post,'/api/support/chat',headers=auth,json={'session_id':sid,'messages':[{'role':'user','content':'查询我的订单'}]})
        stopped=False
        started=time.monotonic()
        try:
            for _ in range(80):
                log=subprocess.run(['docker','logs','--since',since,name],text=True,capture_output=True,check=True)
                if '"stage": "queue"' in log.stdout+log.stderr:break
                time.sleep(.1)
            else:raise AssertionError('request did not enter execution')
            assert not future.done(),'request already finished; no in-flight proof'
            subprocess.run(['docker','stop','-t','120',name],capture_output=True,text=True,check=True)
            stopped=True
            stop_ms=round((time.monotonic()-started)*1000,2)
            response=future.result();response.raise_for_status()
            assert not response.json().get('error'),response.text
            exit_code=subprocess.check_output(['docker','inspect',name,'--format','{{.State.ExitCode}}'],text=True).strip()
            assert exit_code=='0',exit_code
        finally:
            subprocess.run(['docker','start',name],capture_output=True,text=True,check=True)
        for _ in range(80):
            try:
                r=c.get('/api/support/sessions/'+sid,headers=auth)
                if r.status_code==200:break
            except httpx.RequestError:pass
            time.sleep(.25)
        r.raise_for_status()
        assert r.json()['turns']
    Path('tests/reports/wsl/support-graceful-real.json').write_text(json.dumps({'in_flight_observed':True,'request_completed':True,'container_exit_code':int(exit_code),'stop_and_request_ms':stop_ms,'history_after_restart':True,'scope':'real read-only model request, single lab container, no volume deletion'},indent=2))
    print('PASS real in-flight graceful stop and persisted history',stop_ms)
