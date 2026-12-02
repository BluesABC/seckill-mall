"""升级既有备份与巡检脚本，保留定时器、私有通知配置及旧脚本。"""
import base64,json,shlex,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
files={name:base64.b64encode((ROOT/'scripts'/name).read_bytes()).decode() for name in ('support-backup.py','support-health-probe.py')}
remote=r'''
import base64,datetime,json,os,pathlib,subprocess,sys
files=json.loads(sys.stdin.read());root=pathlib.Path('/usr/local/libexec/seckill-mall')
archive=pathlib.Path('/opt/seckill-mall/incoming/knowledge-production')/('operations-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'));archive.mkdir(mode=0o700)
for name,data in files.items():
    assert name in ('support-backup.py','support-health-probe.py')
    target=root/name;(archive/name).write_bytes(target.read_bytes())
    temporary=root/(name+'.new');temporary.write_bytes(base64.b64decode(data));os.chmod(temporary,0o755);temporary.replace(target)
results={}
for job in ('backup','probe'):
    service='seckill-mall-support-'+job+'.service'
    r=subprocess.run(['systemctl','start',service],capture_output=True)
    results[job]={'started':r.returncode==0,'result':subprocess.check_output(['systemctl','show',service,'--property=Result','--value'],text=True).strip(),'timer':subprocess.check_output(['systemctl','is-active','seckill-mall-support-'+job+'.timer'],text=True).strip()}
print(json.dumps({'archive':str(archive),'jobs':results,'private_notification_configuration_changed':False}))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','root@1.12.76.148','python3 -c '+shlex.quote(remote)],input=json.dumps(files).encode(),capture_output=True)
if r.returncode:raise RuntimeError('Operations upgrade failed; private logs withheld')
report=json.loads(r.stdout);(ROOT/'tests/reports/KNOWLEDGE-production-operations.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report))
if any(not job['started'] or job['result']!='success' for job in report['jobs'].values()):raise SystemExit(1)
