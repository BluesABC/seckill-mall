"""机器人协议和去重状态机使用发送替身，不发送外部消息。"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from support_alerts import payload,transition


def test_alarm_cooldown_recovery_and_delivery_failure():
    sent=[]
    sender=lambda c,t,n:sent.append(t)
    state,result=transition({}, {'healthy':False,'reasons':['NOT_READY']},{},1000,sender)
    assert result=='ALARM_SENT'
    state,result=transition({}, {'healthy':False,'reasons':['NOT_READY']},state,1030,sender)
    assert result=='COOLDOWN' and len(sent)==1
    state,result=transition({}, {'healthy':True},state,1031,sender)
    assert result=='RECOVERY_SENT' and not state['alarm_active']
    def fail(*_):raise RuntimeError('private endpoint details')
    failed,result=transition({}, {'healthy':False,'reasons':['NOT_READY']},{},1000,fail)
    assert result=='SEND_FAILED' and not failed.get('alarm_active')
    assert transition({}, {'healthy':False,'reasons':[]},failed,1030,sender)[1]=='COOLDOWN'


def test_platform_payloads_and_signing():
    assert payload({'kind':'wecom'},'test',100)['text']['content']=='test'
    result=payload({'kind':'feishu','secret':'fixture-secret'},'test',100)
    assert result['timestamp']=='100' and result['msg_type']=='text' and len(result['sign'])==44
