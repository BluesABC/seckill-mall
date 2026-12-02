"""构建经过质量门禁的云端候选镜像；不切换运行服务，不输出私有配置。"""
import base64
import hashlib
import json
from pathlib import Path
import shlex
import subprocess

ROOT=Path(__file__).resolve().parents[1]
sources={name:'src/support/'+name for name in ('agent.py','reasoning.py','knowledge_runtime.py','knowledge_lifecycle.py','start_support.py','observability.py')}
sources.update({'knowledge_index.py':'scripts/knowledge.py','knowledge.sqlite':'deploy/knowledge-release/knowledge.sqlite','knowledge-evaluation.json':'deploy/knowledge-release/knowledge-evaluation.json'})
payload={}
for name,path in sources.items():
    data=(ROOT/path).read_bytes()
    payload[name]={'content':base64.b64encode(data).decode(),'sha256':hashlib.sha256(data).hexdigest()}
remote=r'''
import base64,hashlib,json,pathlib,subprocess,sys
payload=json.loads(sys.stdin.read())
expected={'agent.py','reasoning.py','knowledge_runtime.py','knowledge_lifecycle.py','start_support.py','observability.py','knowledge_index.py','knowledge.sqlite','knowledge-evaluation.json'}
assert set(payload)==expected
release=hashlib.sha256(json.dumps({k:v['sha256'] for k,v in payload.items()},sort_keys=True).encode()).hexdigest()
directory=pathlib.Path('/opt/seckill-mall/incoming/knowledge-production')/release
directory.mkdir(parents=True,exist_ok=True)
for name,item in payload.items():
    data=base64.b64decode(item['content']);assert hashlib.sha256(data).hexdigest()==item['sha256']
    (directory/name).write_bytes(data);(directory/name).chmod(0o644)
active=json.loads(subprocess.check_output(['docker','inspect','seckill-mall-cloud-support-1'],text=True))[0]
base='seckill-mall-support:knowledge-production-base-'+active['Image'].split(':')[1][:12]
subprocess.run(['docker','tag',active['Image'],base],check=True,capture_output=True)
image='seckill-mall-support:knowledge-production-'+release[:12]
dockerfile='FROM '+base+'\nCOPY --chown=10001:10001 '+ ' '.join(sorted(expected))+' /app/\n'
dockerfile+='RUN python -c "import json; from knowledge_lifecycle import validate_gate; r=json.load(open(\'knowledge-evaluation.json\')); validate_gate(\'knowledge.sqlite\',r,model=r[\'model\'])"\n'
dockerfile+='ENV MALL_KNOWLEDGE_INDEX=/data/knowledge/current.sqlite MALL_KNOWLEDGE_REQUIRE_VERIFIER=1\n'
dockerfile+='CMD ["python","start_support.py","uvicorn","agent:app","--host","0.0.0.0","--port","8090","--no-access-log","--workers","1","--timeout-graceful-shutdown","110"]\n'
(directory/'Dockerfile').write_text(dockerfile)
build=subprocess.run(['docker','build','-t',image,str(directory)],capture_output=True)
if build.returncode:raise RuntimeError('CANDIDATE_BUILD_FAILED')
after=json.loads(subprocess.check_output(['docker','inspect','seckill-mall-cloud-support-1'],text=True))[0]
assert after['Id']==active['Id'] and after['Image']==active['Image']
print(json.dumps({'staged':True,'activated':False,'image':image,'previous_image_id':active['Image'],'directory':str(directory),'files':{k:v['sha256'] for k,v in payload.items()}}))
'''
result=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','root@1.12.76.148','python3 -c '+shlex.quote(remote)],input=json.dumps(payload).encode(),capture_output=True)
if result.returncode:raise RuntimeError('Candidate staging failed; private logs withheld')
report=json.loads(result.stdout)
(ROOT/'tests/reports/KNOWLEDGE-production-candidate.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps({'staged':report['staged'],'activated':report['activated'],'image':report['image']}))
