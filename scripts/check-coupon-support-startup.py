"""复用本机已授权配置，在独立tmpfs数据目录验证候选服务启动，不切换网关。"""
import json,os,subprocess,tempfile,time,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
report=ROOT/'tests/reports/wsl/coupons-support-startup.json'
report.write_text(json.dumps({'passed':False,'status':'RUNNING'}))
name='coupon-support-probe-'+uuid.uuid4().hex[:12]
fd,private=tempfile.mkstemp(prefix='coupon-support-env-');os.chmod(private,0o600)
def run(args,timeout=30):return subprocess.run(args,capture_output=True,text=True,timeout=timeout)
try:
 source=run(['docker','inspect','seckill-mall-stack-support-1'])
 if source.returncode:raise RuntimeError('RUNNING_SUPPORT_UNAVAILABLE')
 config=json.loads(source.stdout)[0];network=next(iter(config['NetworkSettings']['Networks']))
 with os.fdopen(fd,'w') as f:f.write('\n'.join(config['Config']['Env'])+'\n')
 start=run(['docker','run','-d','--name',name,'--network',network,'--env-file',private,'--tmpfs','/data:rw,nosuid,uid=10001,gid=10001,mode=0700,size=128m','seckill-mall-support:coupons-privacy-20261203'])
 if start.returncode:raise RuntimeError('CANDIDATE_START_FAILED')
 deadline=time.monotonic()+90;healthy=False
 while time.monotonic()<deadline:
  probe=run(['docker','exec',name,'python','-c',"import urllib.request; r=urllib.request.urlopen('http://127.0.0.1:8090/health/ready',timeout=5); print(r.status)"])
  if probe.returncode==0 and probe.stdout.strip()=='200':healthy=True;break
  state=run(['docker','inspect','--format','{{.State.Running}}',name])
  if state.stdout.strip()!='true':raise RuntimeError('CANDIDATE_EXITED')
  time.sleep(1)
 if not healthy:raise RuntimeError('CANDIDATE_READINESS_TIMEOUT')
 chat_check='''import httpx,os,uuid,sqlite3,json
credentials={'username':'coupon_probe_'+uuid.uuid4().hex[:16],'password':uuid.uuid4().hex}
with httpx.Client(base_url=os.getenv('MALL_BUSINESS_URL','http://order:8082'),timeout=15) as business:
 r=business.post('/api/auth/register',json=credentials);r.raise_for_status()
 r=business.post('/api/auth/login',json=credentials);r.raise_for_status()
 auth={'Authorization':'Bearer '+r.json()['token']}
 try:
  with httpx.Client(base_url='http://127.0.0.1:8090',timeout=60) as support:
   r=support.post('/api/support/chat',headers=auth,json={'messages':[{'role':'user','content':'查询我的优惠券'}]});r.raise_for_status()
   answer=r.json();assert answer.get('private_coupon_response') is True
   assert answer['data']['items']==[]
   assert '当前查询页没有优惠券' in answer['answer']
   history=support.get('/api/support/sessions/'+answer['session_id'],headers=auth);history.raise_for_status()
   campaigns=business.get('/api/coupons/campaigns',headers=auth);campaigns.raise_for_status()
   available=[c for c in campaigns.json()['items'] if c['mode']=='PUBLIC' and int(c['issuedCount'])<int(c['totalCount']) and int(c['claimFromMs'])<=int(__import__('time').time()*1000)]
   assert available,'No active public campaign for real fixture'
   campaign=available[0]['campaignId']
   claim=business.post('/api/coupons/campaigns/'+campaign+'/claims',headers=auth,json={'requestId':str(uuid.uuid4())});claim.raise_for_status()
   coupon=claim.json()['userCouponId']
   r=support.post('/api/support/chat',headers=auth,json={'session_id':answer['session_id'],'messages':[{'role':'user','content':'查询我的优惠券'}]});r.raise_for_status()
   populated=r.json();assert populated.get('private_coupon_response') is True
   matched=[c for c in populated['data']['items'] if c['userCouponId']==coupon]
   assert len(matched)==1 and matched[0]['state']=='AVAILABLE'
   assert matched[0]['stateLabel']=='待使用'

  with sqlite3.connect(os.getenv('MALL_SUPPORT_STATE','/data/support.sqlite')) as db:
   tools=db.execute('SELECT tool,status FROM audit').fetchall()
  assert ('query_coupons','OK') in tools and all(row in (('chat','ACCEPTED'),('query_coupons','OK')) for row in tools),repr(tools)
  print('AUTHENTICATED_COUPON_CHAT_OK')
 finally:
  business.post('/api/auth/logout',headers=auth)
'''
 chat=run(['docker','exec',name,'python','-c',chat_check],timeout=180)
 if chat.returncode or 'AUTHENTICATED_COUPON_CHAT_OK' not in chat.stdout:raise RuntimeError('AUTHENTICATED_COUPON_CHAT_FAILED')
 result={'passed':True,'readyStatus':200,'authenticatedCouponChat':True,'nonemptyWalletMatchesClaim':True,'auditOnlyCouponRead':True,'isolatedData':True,'gatewayChanged':False,'scope':'candidate HTTP -> real Java auth/wallet; fresh account empty and real public-claim populated wallet; excludes upgrade history and model protocol checks'}
except Exception as error:result={'passed':False,'status':'FAILED','errorType':type(error).__name__,'reason':str(error) if isinstance(error,RuntimeError) else 'DEPENDENCY_FAILURE'}
finally:
 if 'result' in locals() and not result.get('passed'):
  logs=run(['docker','logs',name]);text=logs.stdout+'\n'+logs.stderr
  if 'chat' in locals():text+='\n'+chat.stderr
  for entry in locals().get('config',{}).get('Config',{}).get('Env',[]):
   value=entry.split('=',1)[-1]
   if len(value)>=8:text=text.replace(value,'[REDACTED]')
  log_fd,log_path=tempfile.mkstemp(prefix='coupon-support-start-error-',suffix='.log');os.chmod(log_path,0o600)
  with os.fdopen(log_fd,'w') as f:f.write(text)
  result['privateDiagnostic']=log_path
 Path(private).unlink(missing_ok=True)
 run(['docker','rm','-f',name])
report.write_text(json.dumps(result,indent=2));print(json.dumps(result));raise SystemExit(0 if result['passed'] else 1)
