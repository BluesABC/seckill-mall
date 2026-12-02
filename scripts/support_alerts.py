"""机器人告警协议、冷却与恢复状态机；配置和响应正文均不得进入日志。"""
import base64
import hashlib
import hmac
import json
import urllib.parse
import urllib.request


def payload(config,text,now):
    kind=config['kind']
    if kind=='wecom':return {'msgtype':'text','text':{'content':text}}
    if kind!='feishu':raise ValueError('UNSUPPORTED_BOT')
    result={'msg_type':'text','content':{'text':text}}
    if config.get('secret'):
        timestamp=str(int(now))
        key=(timestamp+'\n'+config['secret']).encode()
        result.update(timestamp=timestamp,sign=base64.b64encode(hmac.new(key,digestmod=hashlib.sha256).digest()).decode())
    return result


def send(config,text,now):
    url=urllib.parse.urlsplit(config['webhook'])
    allowed={'wecom':('qyapi.weixin.qq.com','/cgi-bin/webhook/send'),'feishu':('open.feishu.cn','/open-apis/bot/v2/hook/')}
    host,path=allowed[config['kind']]
    if url.scheme!='https' or url.hostname!=host or not url.path.startswith(path) or url.username or url.password or url.port not in (None,443):
        raise ValueError('INVALID_WEBHOOK')
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):raise ValueError('WEBHOOK_REDIRECT_REJECTED')
    client=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    body=json.dumps(payload(config,text,now),ensure_ascii=False).encode()
    request=urllib.request.Request(config['webhook'],data=body,headers={'Content-Type':'application/json'})
    with client.open(request,timeout=5) as response:result=json.loads(response.read(65536))
    field='errcode' if config['kind']=='wecom' else 'code'
    if type(result.get(field)) is not int or result[field]!=0:raise RuntimeError('BOT_REJECTED')


def transition(config,health,state,now,sender=send):
    """成功后记送达；失败保留原告警状态且冷却，避免每30秒重复轰炸。"""
    state=dict(state)
    healthy=bool(health['healthy'])
    recovered=healthy and state.get('alarm_active',False)
    if healthy and not recovered:return state,'NO_CHANGE'
    attempt_kind='recovery' if recovered else 'alarm'
    if now-state.get('last_attempt',-600)<600 and state.get('last_attempt_kind')==attempt_kind:return state,'COOLDOWN'
    reasons=sorted(set(health.get('reasons',[])))
    if any(not isinstance(r,str) or len(r)>60 or not all(c.isupper() or c=='_' or c.isdigit() for c in r) for r in reasons):
        raise ValueError('INVALID_REASON')
    text='[商城客服] '+('服务已恢复' if recovered else '服务异常：'+','.join(reasons))
    state['last_attempt']=now
    state['last_attempt_kind']=attempt_kind
    try:sender(config,text,now)
    except Exception:return state,'SEND_FAILED'
    state['alarm_active']=not healthy
    state['last_delivered']=now
    return state,'RECOVERY_SENT' if recovered else 'ALARM_SENT'
