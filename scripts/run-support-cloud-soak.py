import json,subprocess,uuid
from pathlib import Path
ssh=['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ServerAliveInterval=15','-o','ServerAliveCountMax=3','root@1.12.76.148']
run_id=uuid.uuid4().hex
code=Path('tests/support_cloud_soak.py').read_bytes()
r=subprocess.run(ssh+['docker exec -i -e SUPPORT_SOAK_RUN_ID='+run_id+' seckill-mall-cloud-support-1 python -'],input=code,capture_output=True)
# 无论回传状态如何先取持久报告，不自动重放负载。
report=subprocess.run(ssh+['docker exec seckill-mall-cloud-support-1 cat /tmp/support-cloud-soak.json'],capture_output=True)
if report.returncode:raise RuntimeError('cannot retrieve preserved cloud checkpoint; do not restart automatically')
result=json.loads(report.stdout)
if result.get('run_id')!=run_id:raise RuntimeError('stale checkpoint rejected')
Path('tests/reports/SUPPORT-cloud-soak.json').write_text(json.dumps(result,indent=2))
if r.returncode or 'summary' not in result:raise RuntimeError('soak incomplete; checkpoint saved, no automatic replay')
print(json.dumps(result['summary']));print('gate_passed',result['gate_passed'])
