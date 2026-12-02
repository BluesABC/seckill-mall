"""巡检告警分类、计数重置及模型配置检查。"""
import importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location('support_probe',Path(__file__).parents[1]/'scripts/support-health-probe.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def test_knowledge_quality_failure_staleness_and_recovery():
    now=200000
    assert module.evaluate_job_metadata({'status':'FAILED','last_success':now},'KNOWLEDGE_QUALITY',26,now)==['KNOWLEDGE_QUALITY_JOB_FAILED']
    assert module.evaluate_job_metadata({'status':'OK','last_success':1},'KNOWLEDGE_QUALITY',26,now)==['KNOWLEDGE_QUALITY_STALE']
    assert not module.evaluate_job_metadata({'status':'OK','last_success':now},'KNOWLEDGE_QUALITY',26,now)


def test_probe_health_and_error_reset():
    healthy={'status':'UP','model_configured':True}
    metric='mall_support_stage_seconds_count{stage="request"} 1\nmall_support_requests_total{status_class="5xx"} 5'
    result,current=module.evaluate(healthy,metric,4)
    assert result['healthy'] and current==5
    result,_=module.evaluate(healthy,metric,0)
    assert result['reasons']==['HTTP_5XX_INCREASE']
    result,_=module.evaluate(healthy,metric,100)
    assert result['http_5xx_delta']==5 and not result['healthy']
    result,_=module.evaluate({'status':'UP','model_configured':False},metric,5)
    assert 'MODEL_NOT_CONFIGURED' in result['reasons']


def test_http_200_business_errors_trigger_probe():
    metrics='mall_support_stage_seconds_count{stage="request"} 10\nmall_support_failures_total{kind="business"} 4'
    result,_=module.evaluate({'status':'UP','model_configured':True},metrics,0,0)
    assert result['reasons']==['BUSINESS_ERRORS_INCREASE']


def test_unavailable_probe_notifies_and_persists_state(tmp_path):
    import json
    calls=[]
    def fail(*_):raise ConnectionError('private endpoint')
    def notify(config,health,state,now):
        calls.append(health)
        return {'alarm_active':True},'ALARM_SENT'
    path=tmp_path/'state.json'
    result=module.run_check('http://fixture',path,{'webhook':'fixture'},1000,fail,notify)
    assert result['reasons']==['PROBE_UNAVAILABLE'] and result['notification']=='ALARM_SENT'
    assert calls and json.loads(path.read_text())['notification']['alarm_active']


def test_storage_limits_and_retention_age():
    gib=1024**3
    assert module.storage_checks(10*gib,40*gib)==[]
    assert module.storage_checks(3*gib,40*gib)==['DISK_SPACE_LOW']
    assert 'RETENTION_STALE' in module.evaluate_job_metadata({'status':'OK','last_success':1000},'RETENTION',2,1000+3*3600)


def test_durable_job_metadata_survives_systemd_runtime_reset():
    assert module.evaluate_job_metadata({'status':'OK','last_success':1000},'BACKUP',26,2000)==[]
    assert 'BACKUP_STALE' in module.evaluate_job_metadata({'status':'OK','last_success':1000},'BACKUP',26,1000+27*3600)
    assert 'RETENTION_JOB_FAILED' in module.evaluate_job_metadata({'status':'FAILED','last_success':1000},'RETENTION',2,2000)


def test_knowledge_verification_failures_alert_even_http_200(tmp_path):
 calls=[]
 def fetch(*_):return {'healthy':True,'reasons':[],'business_current':0,'model_current':0,'knowledge_current':4},0
 def notify(config,health,state,now):calls.append(health);return {},'ALARM_SENT'
 path=tmp_path/'state.json';result=module.run_check('http://fixture',path,{'webhook':'fixture'},1000,fetch,notify)
 assert 'KNOWLEDGE_VERIFICATION_ERRORS_INCREASE' in result['reasons'] and calls
 second=module.run_check('http://fixture',path,None,1030,fetch,notify)
 assert second['healthy'] and second['knowledge_error_delta']==0
