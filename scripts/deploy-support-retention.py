"""部署用户批准的30天聊天正文保留任务；不删除确认或工单。"""
import base64,json,shlex,subprocess
from pathlib import Path
items={
 '/usr/local/libexec/seckill-mall/support_job_status.py':Path('scripts/support_job_status.py').read_bytes(),
 '/usr/local/libexec/seckill-mall/support-retention.py':Path('scripts/support-retention.py').read_bytes(),
 '/etc/systemd/system/seckill-mall-support-retention.service':Path('deploy/systemd/seckill-mall-support-retention.service').read_bytes(),
 '/etc/systemd/system/seckill-mall-support-retention.timer':Path('deploy/systemd/seckill-mall-support-retention.timer').read_bytes()}
remote=r'''
import base64,json,os,pathlib,subprocess,sys
for name,encoded in json.loads(sys.stdin.read()).items():
 p=pathlib.Path(name);p.parent.mkdir(parents=True,exist_ok=True)
 tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_bytes(base64.b64decode(encoded));os.chmod(tmp,0o755 if name.endswith('.py') else 0o644);tmp.replace(p)
health=pathlib.Path('/var/lib/seckill-mall-support-health');health.mkdir(exist_ok=True);os.chmod(health,0o755)
commands=[['systemd-analyze','verify','/etc/systemd/system/seckill-mall-support-retention.service','/etc/systemd/system/seckill-mall-support-retention.timer'],['systemctl','daemon-reload'],['systemctl','start','seckill-mall-support-retention.service'],['systemctl','enable','--now','seckill-mall-support-retention.timer']]
for command in commands:
 r=subprocess.run(command,capture_output=True,text=True)
 if r.returncode:raise RuntimeError('probe deployment step failed: '+command[0])
active=subprocess.check_output(['systemctl','is-active','seckill-mall-support-retention.timer'],text=True).strip()
result=subprocess.check_output(['systemctl','show','seckill-mall-support-retention.service','--property=Result','--value'],text=True).strip()
print(json.dumps({'timer':active,'last_result':result,'retention_days':30,'schedule':'hourly'}))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','root@1.12.76.148','python3 -c '+shlex.quote(remote)],input=json.dumps({k:base64.b64encode(v).decode() for k,v in items.items()}).encode(),capture_output=True)
if r.returncode:raise RuntimeError('cloud probe deployment failed; inspect systemd status')
report=json.loads(r.stdout);Path('tests/reports/SUPPORT-cloud-retention.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
