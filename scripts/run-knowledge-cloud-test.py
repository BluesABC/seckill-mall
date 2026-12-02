"""运行已授权云端只读知识测试；测试异常保留证据，不自动重放负载。"""
import argparse,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('mode',choices=['live','batch']);a=p.parse_args()
ssh=['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ServerAliveInterval=15','root@1.12.76.148']
source=Path('tests/knowledge_agent_live.py' if a.mode=='live' else 'tests/knowledge_cloud_batch.py').read_bytes()
r=subprocess.run(ssh+['docker exec -i seckill-mall-cloud-support-1 python -'],input=source,capture_output=True)
if a.mode=='batch':
 checkpoint=subprocess.run(ssh+['docker exec seckill-mall-cloud-support-1 cat /tmp/knowledge-cloud-batch.json'],capture_output=True)
 if checkpoint.returncode:raise RuntimeError('Checkpoint unavailable; do not replay automatically')
 result=json.loads(checkpoint.stdout)
else:
 if r.returncode:raise RuntimeError('Live knowledge test failed; private response withheld')
 result=json.loads(r.stdout)
Path('tests/reports/KNOWLEDGE-agent-'+a.mode+'.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
if r.returncode:raise RuntimeError('Test failed; preserved report must be inspected before retry')
print(json.dumps(result.get('summary',{'passed':result.get('passed')})))
