"""安装每日质量抽检，保留既有通知配置和旧运维脚本。"""
import base64,json,shlex,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
files={}
for name in ('support_job_status.py','support-health-probe.py','support-knowledge-quality.py'):
    files['/usr/local/libexec/seckill-mall/'+name]=base64.b64encode((ROOT/'scripts'/name).read_bytes()).decode()
for extension in ('service','timer'):
    name='seckill-mall-support-knowledge-quality.'+extension
    files['/etc/systemd/system/'+name]=base64.b64encode((ROOT/'deploy/systemd'/name).read_bytes()).decode()
remote=r'''
import base64,datetime,json,os,pathlib,subprocess,sys
archive=pathlib.Path('/opt/seckill-mall/incoming/knowledge-production')/('quality-operations-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'));archive.mkdir(mode=0o700)
for name,data in json.loads(sys.stdin.read()).items():
    target=pathlib.Path(name)
    if target.exists():(archive/target.name).write_bytes(target.read_bytes())
    temporary=target.with_name(target.name+'.new');temporary.write_bytes(base64.b64decode(data));os.chmod(temporary,0o755 if name.endswith('.py') else 0o644);temporary.replace(target)
unit='seckill-mall-support-knowledge-quality'
for command in (['systemd-analyze','verify','/etc/systemd/system/'+unit+'.service','/etc/systemd/system/'+unit+'.timer'],['systemctl','daemon-reload'],['systemctl','start',unit+'.service'],['systemctl','enable','--now',unit+'.timer'],['systemctl','start','seckill-mall-support-probe.service']):
    result=subprocess.run(command,capture_output=True)
    if result.returncode:raise RuntimeError('QUALITY_DEPLOYMENT_STEP_FAILED')
metadata=json.loads(pathlib.Path('/var/lib/seckill-mall-support-health/knowledge-quality.json').read_text())
print(json.dumps({'status':metadata['status'],'timer':subprocess.check_output(['systemctl','is-active',unit+'.timer'],text=True).strip(),'probe_result':subprocess.check_output(['systemctl','show','seckill-mall-support-probe.service','--property=Result','--value'],text=True).strip(),'archive':str(archive),'private_notification_configuration_changed':False}))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','root@1.12.76.148','python3 -c '+shlex.quote(remote)],input=json.dumps(files).encode(),capture_output=True)
if r.returncode:raise RuntimeError('Quality deployment failed; private logs withheld')
report=json.loads(r.stdout);(ROOT/'tests/reports/KNOWLEDGE-production-quality-job.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report))
