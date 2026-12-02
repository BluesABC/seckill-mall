"""经用户明确授权的云端发布：保留原TLS/study路由，失败自动回退镜像与配置，不删除数据。"""
import json,shlex,subprocess
from pathlib import Path
remote=r'''
import json,pathlib,subprocess,time,os
root=pathlib.Path('/opt/seckill-mall');stage=root/'incoming/support-release-20261120'
old={}
for service in ('order','gateway'):
 d=json.loads(subprocess.check_output(['docker','inspect','seckill-mall-cloud-'+service+'-1'],text=True))[0];old[service]={'image':d['Image']}
rollback=stage/'deploy/rollback.images.json'
if not rollback.exists():rollback.write_text(json.dumps({'services':old}))
gateway=json.loads(subprocess.check_output(['docker','inspect','seckill-mall-cloud-gateway-1'],text=True))[0]
source=next(m['Source'] for m in gateway['Mounts'] if m['Destination']=='/etc/nginx/nginx.conf')
text=pathlib.Path(source).read_text();marker='    include /etc/nginx/mall-tls/*.conf;'
assert text.count(marker)==1
candidate=stage/'deploy/nginx/cloud-combined.conf'
if 'include /etc/nginx/mall-support/*.conf;' not in text:
 text=text.replace(marker,'    include /etc/nginx/mall-support/*.conf;\n'+marker)
if not candidate.exists() or candidate.read_text()!=text:candidate.write_text(text)
paths=stage/'deploy/compose.support.paths.json';p=json.loads(paths.read_text())
p['services']['gateway']['volumes']=[v for v in p['services']['gateway']['volumes'] if v['target']!='/etc/nginx/nginx.conf']
p['services']['support']={'networks':{'backend':{'ipv4_address':'172.30.85.20'}}}
p['services']['gateway']['volumes'].append({'type':'bind','source':str(candidate),'target':'/etc/nginx/nginx.conf','read_only':True})
paths.write_text(json.dumps(p))
manifest=json.loads((stage/'manifest.json').read_text())
network=next(k for k in gateway['NetworkSettings']['Networks'] if k.endswith('_backend'))
check=['docker','run','--rm','--network',network,'--entrypoint','nginx','-v',str(candidate)+':/etc/nginx/nginx.conf:ro','-v','/etc/letsencrypt:/run/letsencrypt:ro','-v',str(root/'deploy/nginx/domain-tls.conf')+':/etc/nginx/mall-tls/site.conf:ro','-v',str(stage/'deploy/nginx/support.conf')+':/etc/nginx/mall-support/chat.conf:ro','-v',str(stage/'deploy/nginx/support-proxy.conf')+':/etc/nginx/support-proxy.conf:ro',manifest['images']['gateway']['tag'],'-t']
base=['docker','compose','-p','seckill-mall-cloud','--env-file','deploy/.env.stack','-f','deploy/compose.yml','-f','deploy/compose.domain.yml']
args=['docker','compose','-p','seckill-mall-cloud','--env-file','deploy/.env.stack','--env-file',str(stage/'.env.support'),'-f','deploy/compose.yml','-f','deploy/compose.domain.yml','-f',str(stage/'deploy/compose.support.yml'),'-f',str(stage/'deploy/compose.support.images.json'),'-f',str(paths)]
log=stage/'release-private.log';fd=os.open(log,os.O_CREAT|os.O_WRONLY|os.O_TRUNC,0o600)
started=time.monotonic();migrated=False
with os.fdopen(fd,'w') as f:
 def run(command):
  r=subprocess.run(command,cwd=root,stdout=f,stderr=f)
  if r.returncode:raise RuntimeError('release command failed; see private server log')
 run(check)
 run(args+['config','--quiet'])
 try:
  run(args+['run','--rm','--no-deps','migrate']);migrated=True
  run(args+['up','-d','--no-deps','--no-build','--pull','never','--wait','--wait-timeout','180','order','support','gateway'])
 except Exception:
  rollback_args=base+['-f',str(rollback),'up','-d','--no-deps','--no-build','--pull','never','--wait','--wait-timeout','180','order','gateway']
  result=subprocess.run(rollback_args,cwd=root,stdout=f,stderr=f)
  raise RuntimeError('release failed; rollback exit='+str(result.returncode)+'; additive migration retained='+str(migrated))
print(json.dumps({'migration_executed':migrated,'services_healthy':True,'original_study_config_modified':False,'original_study_routes_preserved':True,'elapsed_seconds':round(time.monotonic()-started,2),'rollback_overlay':str(rollback)}))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','root@1.12.76.148','python3 -c '+shlex.quote(remote)],capture_output=True,text=True)
if r.returncode:raise RuntimeError('cloud release failed; private output withheld, inspect rollback/service state')
result=json.loads(r.stdout);Path('tests/reports/SUPPORT-cloud-release.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
