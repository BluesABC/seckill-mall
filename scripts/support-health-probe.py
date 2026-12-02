#!/usr/bin/env python3
"""客服内网巡检：只读ready/metrics，输出无正文的结构化状态；不发送外部通知。"""
import argparse
import json
import os
import time
import shutil
import subprocess
import re
import urllib.request
from pathlib import Path


def evaluate(ready,metrics,previous,previous_business=0):
    match=re.search(r'mall_support_requests_total\{status_class="5xx"\} ([0-9]+)',metrics)
    errors=int(match.group(1)) if match else 0
    # 进程计数重置后从0重新计算，不能把负数误报或丢失本轮错误。
    delta=errors-previous if errors>=previous else errors
    business_match=re.search(r'mall_support_failures_total\{kind="business"\} ([0-9]+)',metrics)
    business=int(business_match.group(1)) if business_match else 0
    business_delta=business-previous_business if business>=previous_business else business
    reasons=[]
    if ready.get('status')!='UP':reasons.append('NOT_READY')
    if not ready.get('model_configured'):reasons.append('MODEL_NOT_CONFIGURED')
    if 'mall_support_stage_seconds_count' not in metrics:reasons.append('METRICS_INVALID')
    if delta>=3:reasons.append('HTTP_5XX_INCREASE')
    if business_delta>=3:reasons.append('BUSINESS_ERRORS_INCREASE')
    model_match=re.search(r'mall_support_failures_total\{kind="model"\} ([0-9]+)',metrics)
    verification_match=re.search(r'mall_support_knowledge_total\{outcome="verification_unavailable"\} ([0-9]+)',metrics)
    return {'model_current':int(model_match.group(1)) if model_match else 0,'knowledge_current':int(verification_match.group(1)) if verification_match else 0,'business_current':business,'business_error_delta':business_delta,'healthy':not reasons,'reasons':reasons,'http_5xx_delta':delta},errors


def probe(base,previous,previous_business=0):
    client=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with client.open(base+'/health/ready',timeout=3) as response:ready=json.load(response)
    with client.open(base+'/metrics',timeout=3) as response:metrics=response.read(1024*1024).decode()
    return evaluate(ready,metrics,previous,previous_business)


def storage_checks(free,total):
    return ['DISK_SPACE_LOW'] if free<max(2*1024**3,total*.1) else []


def evaluate_job_metadata(metadata,job,hours,now):
    reasons=[]
    if metadata.get('status')!='OK':reasons.append(job+'_JOB_FAILED')
    last=float(metadata.get('last_success',0))
    if not last or now-last>hours*3600:reasons.append(job+'_STALE')
    if last>now+300:reasons.append(job+'_CLOCK_SKEW')
    return reasons


def operation_checks():
    try:
        disk=shutil.disk_usage('/var/lib')
        reasons=storage_checks(disk.free,disk.total)
        for service,job,hours in [('backup','BACKUP',26),('retention','RETENTION',2),('knowledge-quality','KNOWLEDGE_QUALITY',26)]:
            metadata=json.loads((Path('/var/lib/seckill-mall-support-health')/(service+'.json')).read_text())
            reasons+=evaluate_job_metadata(metadata,job,hours,time.time())
        return sorted(set(reasons))
    except Exception:return ['OPERATIONS_PROBE_UNAVAILABLE']


def run_check(base,state_path,config=None,now=None,fetch=probe,notifier=None,operations=None):
    """探针失败仍进入告警状态机；状态原子持久化，重启不丢去重依据。"""
    if notifier is None:
        from support_alerts import transition
        notifier=transition
    now=time.time() if now is None else now
    previous=json.loads(state_path.read_text()) if state_path.exists() else {}
    try:
        result,current=fetch(base,previous.get('http_5xx',0),previous.get('business_errors',0))
    except Exception:
        result={'healthy':False,'reasons':['PROBE_UNAVAILABLE'],'business_current':previous.get('business_errors',0)}
        current=previous.get('http_5xx',0)
    for field,reason in [('model','MODEL_ERRORS_INCREASE'),('knowledge','KNOWLEDGE_VERIFICATION_ERRORS_INCREASE')]:
        counter=result.get(field+'_current',previous.get(field+'_errors',0));last=previous.get(field+'_errors',0)
        delta=counter-last if counter>=last else counter
        result[field+'_current']=counter;result[field+'_error_delta']=delta
        if delta>=3:result['reasons'].append(reason);result['healthy']=False
    if operations is not None:
        result['reasons']=sorted(set(result['reasons']+operations()))
        result['healthy']=not result['reasons']
    notification_state=previous.get('notification',{})
    status='NOT_CONFIGURED'
    if config and config.get('webhook'):
        notification_state,status=notifier(config,result,notification_state,now)
    temporary=state_path.with_suffix('.tmp')
    temporary.write_text(json.dumps({'http_5xx':current,'business_errors':result['business_current'],'model_errors':result['model_current'],'knowledge_errors':result['knowledge_current'],'notification':notification_state}))
    temporary.replace(state_path)
    return {**result,'notification':status}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',default='http://172.30.85.20:8090')
    p.add_argument('--state',type=Path,required=True)
    p.add_argument('--alert-config',type=Path)
    args=p.parse_args()
    try:
        config_path=args.alert_config
        if config_path is None and os.getenv('CREDENTIALS_DIRECTORY'):
            config_path=Path(os.environ['CREDENTIALS_DIRECTORY'])/'alert-config'
        config=json.loads(config_path.read_text()) if config_path and config_path.exists() else None
        result=run_check(args.base,args.state,config,operations=operation_checks)
    except Exception:
        result={'healthy':False,'reasons':['PROBE_STATE_OR_CONFIG_INVALID']}
    print(json.dumps({'event':'support_health_probe',**result}))
    raise SystemExit(0 if result['healthy'] and result.get('notification')!='SEND_FAILED' else 1)
