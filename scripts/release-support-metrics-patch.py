"""已授权客服修复发布：只更新support固定镜像，有回退，不重建订单/网关。"""
import hashlib,json,shlex,subprocess
from pathlib import Path
archive=Path('build/wsl/support-business-metrics.tar')
with archive.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
subprocess.run(['scp','-q','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes',str(archive),'root@1.12.76.148:/opt/seckill-mall/incoming/support-release-20261120/business-metrics.tar'],check=True)
remote=r'''
import hashlib,json,pathlib,subprocess,sys,datetime
expected=json.loads(sys.stdin.read())['sha256'];root=pathlib.Path('/opt/seckill-mall');stage=root/'incoming/support-release-20261120';archive=stage/'business-metrics.tar'
hash=hashlib.sha256()
with archive.open('rb') as stream:
 for chunk in iter(lambda:stream.read(1024*1024),b''):hash.update(chunk)
assert hash.hexdigest()==expected
r=subprocess.run(['docker','load','-i',str(archive)],capture_output=True)
assert r.returncode==0
new_id=subprocess.check_output(['docker','image','inspect','seckill-mall-support:business-metrics','--format','{{.Id}}'],text=True).strip()
new_tag='seckill-mall-support:patch-'+new_id.split(':')[1][:12]
subprocess.run(['docker','tag',new_id,new_tag],check=True)
images=stage/'deploy/compose.support.images.json';config=json.loads(images.read_text());old=config['services']['support']['image']
backup=stage/'deploy/support-image-before-business-metrics.json'
if not backup.exists():backup.write_text(json.dumps({'image':old}))
snapshot='/data/pre-business-metrics-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.sqlite'
r=subprocess.run(['docker','exec','seckill-mall-cloud-support-1','python','maintenance.py','backup','--state','/data/support.sqlite','--destination',snapshot],capture_output=True);assert r.returncode==0
config['services']['support']['image']=new_tag;images.write_text(json.dumps(config))
args=['docker','compose','-p','seckill-mall-cloud','--env-file','deploy/.env.stack','--env-file',str(stage/'.env.support'),'-f','deploy/compose.yml','-f','deploy/compose.domain.yml','-f',str(stage/'deploy/compose.support.yml'),'-f',str(images),'-f',str(stage/'deploy/compose.support.paths.json'),'up','-d','--no-deps','--no-build','--pull','never','--wait','--wait-timeout','120','support']
r=subprocess.run(args,cwd=root,capture_output=True)
if r.returncode:
 config['services']['support']['image']=old;images.write_text(json.dumps(config));reverted=subprocess.run(args,cwd=root,capture_output=True)
 raise RuntimeError('support patch failed; rollback status='+str(reverted.returncode))
print(json.dumps({'sha256_verified':True,'support_image_id':new_id,'new_tag':new_tag,'snapshot':snapshot,'support_healthy':True,'order_gateway_recreated':False}))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','root@1.12.76.148','python3 -c '+shlex.quote(remote)],input=json.dumps({'sha256':digest}).encode(),capture_output=True)
if r.returncode:raise RuntimeError('support patch deployment failed; inspect cloud state')
report=json.loads(r.stdout);Path('tests/reports/SUPPORT-cloud-business-metrics-release.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
