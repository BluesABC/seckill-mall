"""现有商城云端只读预检；不读取env内容、不重启容器、不执行迁移。"""
import json
import shlex
import subprocess
from pathlib import Path

remote=r'''
import json,subprocess,pathlib
names=['seckill-mall-cloud-order-1','seckill-mall-cloud-gateway-1']
result={}
mem=dict((line.split(':',1)[0],line.split(':',1)[1].strip()) for line in pathlib.Path('/proc/meminfo').read_text().splitlines())
result['memory']={k:mem[k] for k in ('MemTotal','MemAvailable','SwapTotal','SwapFree')}
result['deployment_files']=[p.name for p in pathlib.Path('/opt/seckill-mall/deploy').iterdir() if not p.name.startswith('.')]
result['containers']=[]
for name in names:
    d=json.loads(subprocess.check_output(['docker','inspect',name],text=True))[0]
    result['containers'].append({'name':name,'image_id':d['Image'],'running':d['State']['Running'],'health':d['State'].get('Health',{}).get('Status'),'mount_destinations':[m['Destination'] for m in d['Mounts']]})
print(json.dumps(result))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=10','root@1.12.76.148','python3 -c '+shlex.quote(remote)],capture_output=True,text=True,check=True)
data=json.loads(r.stdout)
Path('tests/reports/SUPPORT-cloud-preflight.json').write_text(json.dumps(data,indent=2))
print('PASS read-only cloud preflight; environment values not collected')
