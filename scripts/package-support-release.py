"""Linux构建客服候选发布包；固定镜像ID、排除env和密钥，不进行云端部署。"""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

root=Path(__file__).resolve().parents[1]
output=root/'build/wsl/support-release-20261120'
output.mkdir(parents=True,exist_ok=True)
images={}
for service,source in [('order','seckill-mall-order:local'),('gateway','seckill-mall-web:local'),('support','seckill-mall-support:local'),('migrate','seckill-mall-tools:local')]:
    image_id=subprocess.check_output(['docker','image','inspect',source,'--format','{{.Id}}'],text=True).strip()
    tag='seckill-mall-'+service+':support-'+image_id.split(':')[1][:12]
    subprocess.run(['docker','tag',source,tag],check=True)
    images[service]={'id':image_id,'tag':tag}
files=['deploy/compose.support.yml','deploy/nginx/support.conf','deploy/nginx/support-proxy.conf','scripts/sql/014_support_cases.sql']
for name in files:
    destination=output/name;destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/name,destination)
overlay={'services':{name:{'image':entry['tag']} for name,entry in images.items()}}
(output/'deploy/compose.support.images.json').write_text(json.dumps(overlay,indent=2))
archive=output/'images.tar'
subprocess.run(['docker','image','save','-o',str(archive),*(entry['tag'] for entry in images.values())],check=True)
checksums={str(p.relative_to(output)):hashlib.file_digest(p.open('rb'),'sha256').hexdigest() for p in output.rglob('*') if p.is_file() and p.name!='manifest.json'}
(output/'manifest.json').write_text(json.dumps({'status':'candidate-not-deployed','images':images,'sha256':checksums,'required_migration':'014_support_cases','preserve':'existing domain TLS overlay and all business volumes'},indent=2))
print('candidate bundle prepared, files:',len(checksums))
