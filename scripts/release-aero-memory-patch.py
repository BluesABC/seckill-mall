import base64,hashlib,json,shlex,subprocess
from pathlib import Path
source=Path('src/support/agent.py').read_bytes();digest=hashlib.sha256(source).hexdigest()
reasoning=Path('src/support/reasoning.py').read_bytes();reasoning_digest=hashlib.sha256(reasoning).hexdigest()
remote=r'''
import base64,hashlib,json,pathlib,subprocess,sys,datetime
payload=json.loads(sys.stdin.read());data=base64.b64decode(payload['source']);assert hashlib.sha256(data).hexdigest()==payload['sha256']
root=pathlib.Path('/opt/seckill-mall');stage=root/'incoming/support-release-20261120';patch=stage/'aero-memory';patch.mkdir(exist_ok=True)
(patch/'agent.py').write_bytes(data);(patch/'agent.py').chmod(0o644)
reasoning=base64.b64decode(payload['reasoning']);assert hashlib.sha256(reasoning).hexdigest()==payload['reasoning_sha256']
(patch/'reasoning.py').write_bytes(reasoning);(patch/'reasoning.py').chmod(0o644)
current=json.loads(subprocess.check_output(['docker','inspect','seckill-mall-cloud-support-1'],text=True))[0]
base='seckill-mall-support:aero-base-'+current['Image'].split(':')[1][:12]
subprocess.run(['docker','tag',current['Image'],base],check=True)
(patch/'Dockerfile').write_text('FROM '+base+'\nCOPY --chown=10001:10001 agent.py reasoning.py /app/\n')
new='seckill-mall-support:aero-memory-'+payload['sha256'][:12]
r=subprocess.run(['docker','build','-t',new,str(patch)],capture_output=True);assert r.returncode==0,'patch build failed'
images=stage/'deploy/compose.support.images.json';config=json.loads(images.read_text());old=config['services']['support']['image']
config['services']['support']['image']=new;images.write_text(json.dumps(config))
args=['docker','compose','-p','seckill-mall-cloud','--env-file','deploy/.env.stack','--env-file',str(stage/'.env.support'),'-f','deploy/compose.yml','-f','deploy/compose.domain.yml','-f',str(stage/'deploy/compose.support.yml'),'-f',str(images),'-f',str(stage/'deploy/compose.support.paths.json'),'up','-d','--no-deps','--no-build','--pull','never','--wait','--wait-timeout','120','support']
r=subprocess.run(args,cwd=root,capture_output=True)
if r.returncode:
 config['services']['support']['image']=old;images.write_text(json.dumps(config));subprocess.run(args,cwd=root,capture_output=True);raise RuntimeError('patch health failed; rollback attempted')
print(json.dumps({'healthy':True,'new_tag':new,'previous_tag':old,'agent_sha256':payload['sha256'],'reasoning_sha256':payload['reasoning_sha256'],'only_support_recreated':True}))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ServerAliveInterval=15','root@1.12.76.148','python3 -c '+shlex.quote(remote)],input=json.dumps({'source':base64.b64encode(source).decode(),'sha256':digest,'reasoning':base64.b64encode(reasoning).decode(),'reasoning_sha256':reasoning_digest}).encode(),capture_output=True)
if r.returncode:raise RuntimeError('AERO patch deployment failed; private logs withheld')
result=json.loads(r.stdout);Path('tests/reports/SUPPORT-aero-memory-release.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
