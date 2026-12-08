"""无网络、无业务卷验证候选镜像源码与本人券历史隐私边界。"""
import argparse,hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--image',default='seckill-mall-support:coupons-privacy-20261203');a=p.parse_args()
report=ROOT/'tests/reports/wsl/coupons-support-image-check.json'
report.write_text(json.dumps({'passed':False,'status':'RUNNING'}))
source='''import hashlib,json
from pathlib import Path
from agent import Agent,model_history_answer
samples=[{'answer':'PRIVATE_COUPON','private_coupon_response':True},{'answer':'按当前购物车核对：PRIVATE_COUPON'},{'answer':'PRIVATE_COUPON','data':{'items':[{'userCouponId':'fixture'}]}}]
assert all('PRIVATE_COUPON' not in model_history_answer(x) for x in samples)
assert model_history_answer({'answer':'public policy'})=='public policy'
tools=object.__new__(Agent).tools('Bearer fixture')
assert 'query_coupons' in tools and 'query_coupon_eligibility' in tools
assert not any('claim' in name or 'issue' in name for name in tools)
print('IMAGE_CHECK='+json.dumps({'files':{name:hashlib.sha256(Path('/app/'+name).read_bytes()).hexdigest() for name in ('agent.py','reasoning.py')},'privacySamples':len(samples),'toolNames':sorted(tools)}))
'''
try:
 r=subprocess.run(['docker','run','--rm','--network','none','--read-only','--tmpfs','/tmp:rw,nosuid,size=64m','--entrypoint','python',a.image,'-c',source],capture_output=True,text=True,timeout=120)
 if r.returncode:raise RuntimeError('ISOLATED_IMAGE_CHECK_FAILED')
 data=json.loads(next(x for x in r.stdout.splitlines() if x.startswith('IMAGE_CHECK=')).split('=',1)[1])
 for name,digest in data['files'].items():
  assert digest==hashlib.sha256((ROOT/'src/support'/name).read_bytes()).hexdigest(),'Image source mismatch'
 data.update(passed=True,image=a.image,scope='isolated import/source/privacy smoke; not live service acceptance')
except Exception as error:data={'passed':False,'status':'FAILED','errorType':type(error).__name__}
report.write_text(json.dumps(data,indent=2));print(json.dumps(data));raise SystemExit(0 if data['passed'] else 1)
