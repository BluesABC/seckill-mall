"""核对运行代码和运维脚本哈希，不读取任何模型凭据。"""
import hashlib,json,shlex,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sources={name:'src/support/'+name for name in ('agent.py','reasoning.py','knowledge_runtime.py','knowledge_lifecycle.py','start_support.py','observability.py')}
sources['knowledge_index.py']='scripts/knowledge.py'
expected={name:hashlib.sha256((ROOT/path).read_bytes()).hexdigest() for name,path in sources.items()}
operations={name:hashlib.sha256((ROOT/'scripts'/name).read_bytes()).hexdigest() for name in ('support-backup.py','support-health-probe.py','support_job_status.py','support-knowledge-quality.py')}
remote=r'''
import hashlib,json,pathlib,subprocess,sys
payload=json.loads(sys.stdin.read())
code="import hashlib,json,pathlib; from start_support import bootstrap; bootstrap(); print(json.dumps({name:hashlib.sha256(pathlib.Path('/app',name).read_bytes()).hexdigest() for name in "+repr(list(payload['expected']))+"}))"
r=subprocess.run(['docker','exec','seckill-mall-cloud-support-1','python','-c',code],capture_output=True);assert r.returncode==0
actual=json.loads(r.stdout);ops={name:hashlib.sha256((pathlib.Path('/usr/local/libexec/seckill-mall')/name).read_bytes()).hexdigest() for name in payload['operations']}
assert actual==payload['expected'] and ops==payload['operations'],'RUNNING_FILES_MISMATCH'
active=json.loads(subprocess.check_output(['docker','inspect','seckill-mall-cloud-support-1'],text=True))[0]
print(json.dumps({'matched':True,'application_files':actual,'operations_files':ops,'image':active['Config']['Image'],'health':active['State']['Health']['Status']}))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','root@1.12.76.148','python3 -c '+shlex.quote(remote)],input=json.dumps({'expected':expected,'operations':operations}).encode(),capture_output=True)
if r.returncode:raise RuntimeError('Running audit failed; private logs withheld')
report=json.loads(r.stdout);(ROOT/'tests/reports/KNOWLEDGE-production-running-audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps({'matched':report['matched'],'health':report['health']}))
