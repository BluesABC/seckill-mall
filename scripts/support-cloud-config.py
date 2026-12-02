"""云端有效配置只读审计；仅输出配置结构及模型密钥是否存在，不输出env值。"""
import json,shlex,subprocess
from pathlib import Path
remote=r'''
import json,subprocess
command=['docker','compose','-p','seckill-mall-cloud','--env-file','deploy/.env.stack','-f','deploy/compose.yml','-f','deploy/compose.domain.yml','config','--format','json']
r=subprocess.run(command,cwd='/opt/seckill-mall',capture_output=True,text=True)
if r.returncode:raise RuntimeError('cloud compose validation failed')
c=json.loads(r.stdout)
keys={k:v for k,v in c['services']['order'].get('environment',{}).items() if k in ('MALL_SUPPORT_API_KEY','MALL_SUPPORT_ENDPOINT','MALL_SUPPORT_MODEL')}
print(json.dumps({'services':list(c['services']),'networks':list(c.get('networks',{})),'volumes':list(c.get('volumes',{})),'model_key_configured':bool(keys.get('MALL_SUPPORT_API_KEY')),'model_endpoint_configured':bool(keys.get('MALL_SUPPORT_ENDPOINT')),'tls_mount_preserved':any(v.get('target')=='/run/letsencrypt' for v in c['services']['gateway'].get('volumes',[]))}))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','root@1.12.76.148','python3 -c '+shlex.quote(remote)],capture_output=True,text=True,check=True)
d=json.loads(r.stdout)
Path('tests/reports/SUPPORT-cloud-config.json').write_text(json.dumps(d,indent=2))
print(json.dumps(d))
