"""发布客服知识检索补丁；保留会话卷，仅重建support，有健康失败回退。"""
import base64,hashlib,json,shlex,subprocess
from pathlib import Path
paths={'agent.py':'src/support/agent.py','reasoning.py':'src/support/reasoning.py','knowledge_runtime.py':'src/support/knowledge_runtime.py','knowledge_index.py':'scripts/knowledge.py','knowledge.sqlite':'build/wsl/knowledge-runtime.sqlite'}
files={name:Path(path).read_bytes() for name,path in paths.items()}
payload={name:{'content':base64.b64encode(data).decode(),'sha256':hashlib.sha256(data).hexdigest()} for name,data in files.items()}
remote=r"""
import base64,datetime,hashlib,json,pathlib,subprocess,sys
payload=json.loads(sys.stdin.read());root=pathlib.Path('/opt/seckill-mall');stage=root/'incoming/support-release-20261120';patch=stage/'knowledge-agent';patch.mkdir(exist_ok=True)
for name,item in payload.items():
 assert name in ('agent.py','reasoning.py','knowledge_runtime.py','knowledge_index.py','knowledge.sqlite')
 data=base64.b64decode(item['content']);assert hashlib.sha256(data).hexdigest()==item['sha256'];(patch/name).write_bytes(data);(patch/name).chmod(0o644)
active=json.loads(subprocess.check_output(['docker','inspect','seckill-mall-cloud-support-1'],text=True))[0]
base='seckill-mall-support:kb-base-'+active['Image'].split(':')[1][:12];subprocess.run(['docker','tag',active['Image'],base],check=True)
digest=hashlib.sha256(json.dumps({name:item['sha256'] for name,item in payload.items()},sort_keys=True).encode()).hexdigest()
new='seckill-mall-support:knowledge-'+digest[:12]
(patch/'Dockerfile').write_text('FROM '+base+'\nCOPY --chown=10001:10001 agent.py reasoning.py knowledge_runtime.py knowledge_index.py knowledge.sqlite /app/\nENV MALL_KNOWLEDGE_INDEX=/app/knowledge.sqlite\n')
build=subprocess.run(['docker','build','-t',new,str(patch)],capture_output=True);assert build.returncode==0,'image build failed'
backup='/data/pre-knowledge-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.sqlite'
r=subprocess.run(['docker','exec','seckill-mall-cloud-support-1','python','maintenance.py','backup','--state','/data/support.sqlite','--destination',backup],capture_output=True);assert r.returncode==0,'state backup failed'
images=stage/'deploy/compose.support.images.json';original=images.read_bytes();config=json.loads(original);old=config['services']['support']['image'];config['services']['support']['image']=new;images.write_text(json.dumps(config))
args=['docker','compose','-p','seckill-mall-cloud','--env-file','deploy/.env.stack','--env-file',str(stage/'.env.support'),'-f','deploy/compose.yml','-f','deploy/compose.domain.yml','-f',str(stage/'deploy/compose.support.yml'),'-f',str(images),'-f',str(stage/'deploy/compose.support.paths.json'),'up','-d','--no-deps','--no-build','--pull','never','--wait','--wait-timeout','120','support']
r=subprocess.run(args,cwd=root,capture_output=True)
if r.returncode:
 images.write_bytes(original);rollback=subprocess.run(args,cwd=root,capture_output=True);raise RuntimeError('health failed; rollback exit='+str(rollback.returncode))
print(json.dumps({'healthy':True,'image':new,'previous':old,'backup':backup,'files':{name:item['sha256'] for name,item in payload.items()},'only_support_recreated':True}))
"""
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','root@1.12.76.148','python3 -c '+shlex.quote(remote)],input=json.dumps(payload).encode(),capture_output=True)
if r.returncode:raise RuntimeError('Knowledge patch failed; private logs withheld')
result=json.loads(r.stdout);Path('tests/reports/KNOWLEDGE-agent-release.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
