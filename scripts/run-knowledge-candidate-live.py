"""共享现有客服网络身份、使用隔离状态卷运行候选验收，私有模型配置不落报告。"""
import argparse,base64,json,os,shlex,subprocess
from pathlib import Path
from knowledge_report import save_report
ROOT=Path(__file__).resolve().parents[1]
candidate=json.loads((ROOT/'tests/reports/KNOWLEDGE-production-candidate.json').read_text())
p=argparse.ArgumentParser();group=p.add_mutually_exclusive_group();group.add_argument('--soak',action='store_true');group.add_argument('--admin',action='store_true');args=p.parse_args()
payload={'image':candidate['image'],'soak':args.soak,'test':base64.b64encode((ROOT/('tests/knowledge_candidate_soak.py' if args.soak else 'tests/knowledge_candidate_live.py')).read_bytes()).decode()}
if args.admin:
    payload['test']=base64.b64encode((ROOT/'tests/knowledge_candidate_admin.py').read_bytes()).decode()
    payload['credentials']={key:os.environ[key] for key in ('KNOWLEDGE_TEST_USERNAME','KNOWLEDGE_TEST_PASSWORD')}
remote=r'''
import base64,json,pathlib,subprocess,sys,tempfile,uuid,os
payload=json.loads(sys.stdin.read());volume='knowledge-live-'+uuid.uuid4().hex
active=json.loads(subprocess.check_output(['docker','inspect','seckill-mall-cloud-support-1'],text=True))[0]
env=[x for x in active['Config']['Env'] if x.split('=',1)[0] in ('MALL_SUPPORT_MODEL','MALL_SUPPORT_API_KEY','MALL_SUPPORT_ENDPOINT','MALL_BUSINESS_URL')]
assert any(x.startswith('MALL_SUPPORT_API_KEY=') for x in env)
env.extend(key+'='+value for key,value in payload.get('credentials',{}).items())
descriptor,name=tempfile.mkstemp(prefix='knowledge-private-');os.chmod(name,0o600)
try:
    with os.fdopen(descriptor,'w') as stream:stream.write('\n'.join(env)+'\n')
    subprocess.run(['docker','volume','create',volume],check=True,capture_output=True)
    args=['docker','run','--rm','-i','--network','container:seckill-mall-cloud-support-1','--mount','source='+volume+',target=/data','--env-file',name,'--entrypoint','python',payload['image'],'-']
    result=subprocess.run(args,input=base64.b64decode(payload['test']),capture_output=True,timeout=480 if payload['soak'] else 240)
    if result.returncode:raise RuntimeError('LIVE_CANDIDATE_FAILED')
    print(json.dumps(json.loads(result.stdout)))
finally:
    pathlib.Path(name).unlink(missing_ok=True)
    subprocess.run(['docker','volume','rm',volume],capture_output=True)
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','root@1.12.76.148','python3 -c '+shlex.quote(remote)],input=json.dumps(payload).encode(),capture_output=True)
if r.returncode:raise RuntimeError('Candidate live test failed; private logs withheld')
report=json.loads(r.stdout)
report['candidate_image']=candidate['image']
save_report(ROOT/('tests/reports/KNOWLEDGE-production-candidate-soak.json' if args.soak else 'tests/reports/KNOWLEDGE-production-candidate-admin.json' if args.admin else 'tests/reports/KNOWLEDGE-production-candidate-live.json'),report)
passed=report['gate_passed'] if args.soak else report['passed']
print(json.dumps(report['summary'] if args.soak else {'passed':passed,'cases':len(report['cases'])}))
if not passed:raise SystemExit(1)
