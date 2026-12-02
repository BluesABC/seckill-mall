"""生成云端候选绝对挂载覆盖并仅校验配置；不切流。"""
import json,shlex,subprocess
from pathlib import Path
remote=r'''
import json,pathlib,subprocess
root=pathlib.Path('/opt/seckill-mall');stage=root/'incoming/support-release-20261120'
paths={'services':{'gateway':{'volumes':[{'type':'bind','source':str(stage/'deploy/nginx/support.conf'),'target':'/etc/nginx/mall-support/chat.conf','read_only':True},{'type':'bind','source':str(stage/'deploy/nginx/support-proxy.conf'),'target':'/etc/nginx/support-proxy.conf','read_only':True}]}}}
p=stage/'deploy/compose.support.paths.json';p.write_text(json.dumps(paths))
args=['docker','compose','-p','seckill-mall-cloud','--env-file','deploy/.env.stack','--env-file',str(stage/'.env.support'),'-f','deploy/compose.yml','-f','deploy/compose.domain.yml','-f',str(stage/'deploy/compose.support.yml'),'-f',str(stage/'deploy/compose.support.images.json'),'-f',str(p)]
r=subprocess.run(args+['config','--format','json'],cwd=root,capture_output=True,text=True)
if r.returncode:raise RuntimeError('candidate config invalid')
c=json.loads(r.stdout)
assert c['services']['support']['environment'].get('MALL_SUPPORT_API_KEY')
assert any(v.get('target')=='/run/letsencrypt' for v in c['services']['gateway']['volumes'])
for volume in c['services']['gateway']['volumes']:
    if volume.get('type')=='bind':assert pathlib.Path(volume['source']).exists(),'missing gateway mount'
print(json.dumps({'compose_valid':True,'production_model_config_present':True,'tls_preserved':True,'gateway_bind_sources_exist':True,'candidate_services':['order','gateway','support','migrate'],'traffic_switched':False}))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','root@1.12.76.148','python3 -c '+shlex.quote(remote)],capture_output=True,text=True)
if r.returncode:raise RuntimeError('cloud candidate validation failed; private config not displayed')
result=json.loads(r.stdout);Path('tests/reports/SUPPORT-cloud-candidate-config.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
