"""交易界面修复发布：只替换订单Retail类与静态资源，保留现有数据库和其他服务。"""
import base64,hashlib,json,shlex,subprocess,tarfile
from pathlib import Path
artifact=Path('build/wsl/commerce-ui-dist.tar.gz')
with tarfile.open(artifact,'w:gz') as archive:
 for p in Path('build/wsl/web/dist').rglob('*'):
  if p.is_file():archive.add(p,arcname='dist/'+p.relative_to('build/wsl/web/dist').as_posix())
class_file=Path('build/wsl/order-ui/classes/com/seckillmall/order/business/Retail.class').read_bytes()
sha=hashlib.sha256(artifact.read_bytes()).hexdigest()
subprocess.run(['scp','-q','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes',str(artifact),'root@1.12.76.148:/opt/seckill-mall/incoming/support-release-20261120/commerce-ui-dist.tar.gz'],check=True)
remote=r"""
import base64,gzip,hashlib,json,pathlib,subprocess,sys,tarfile,zipfile,datetime,os
payload=json.loads(sys.stdin.read());root=pathlib.Path('/opt/seckill-mall');stage=root/'incoming/support-release-20261120';patch=stage/'commerce-ui';patch.mkdir(exist_ok=True)
archive=stage/'commerce-ui-dist.tar.gz';assert hashlib.sha256(archive.read_bytes()).hexdigest()==payload['dist_sha256']
with tarfile.open(archive) as tar:
 assert all(x.name.startswith('dist/') and not x.issym() and not x.islnk() and '..' not in pathlib.PurePosixPath(x.name).parts for x in tar)
 tar.extractall(patch,filter='data')
backup=root/'backups'/('commerce-ui-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'));backup.mkdir(mode=0o700)
command='MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysqldump -uroot --single-transaction --no-tablespaces --routines --events --triggers --hex-blob --databases "$MYSQL_DATABASE"'
with gzip.open(backup/'mysql.sql.gz','wb') as target:
 p=subprocess.Popen(['docker','exec','seckill-mall-cloud-mysql-1','sh','-c',command],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 for chunk in iter(lambda:p.stdout.read(1024*1024),b''):target.write(chunk)
 error=p.stderr.read();assert p.wait()==0,'database backup failed'
(backup/'mysql.sql.gz').chmod(0o600)
query='MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql -uroot -N -B "$MYSQL_DATABASE" -e '+"'SELECT CONCAT(id,0x3a,SHA2(CONCAT(username,0x3a,password_hash,0x3a,created_at_ms),256)) FROM users ORDER BY id'"
def accounts():
 r=subprocess.run(['docker','exec','seckill-mall-cloud-mysql-1','sh','-c',query],capture_output=True);assert r.returncode==0;return set(r.stdout.decode().splitlines())
original_accounts=accounts()
images=stage/'deploy/compose.support.images.json';config=json.loads(images.read_text());original=images.read_bytes();(backup/'images.json').write_bytes(original)
old={k:config['services'][k]['image'] for k in ('order','gateway')}
subprocess.run(['docker','cp','seckill-mall-cloud-order-1:/app/order.jar',str(patch/'original.jar')],check=True,capture_output=True)
name='BOOT-INF/classes/com/seckillmall/order/business/Retail.class';replacement=base64.b64decode(payload['retail']);assert hashlib.sha256(replacement).hexdigest()==payload['retail_sha256']
with zipfile.ZipFile(patch/'original.jar') as source,zipfile.ZipFile(patch/'order.jar','w') as target:
 assert name in source.namelist()
 for entry in source.infolist():target.writestr(entry,replacement if entry.filename==name else source.read(entry))
with zipfile.ZipFile(patch/'original.jar') as oldjar,zipfile.ZipFile(patch/'order.jar') as newjar:
 changed=[name for name in oldjar.namelist() if oldjar.read(name)!=newjar.read(name)];assert changed==[name]
new={}
for service in ('order','gateway'):
 active=json.loads(subprocess.check_output(['docker','inspect','seckill-mall-cloud-'+service+'-1'],text=True))[0]
 base='seckill-mall-'+service+':ui-base-'+active['Image'].split(':')[1][:12];subprocess.run(['docker','tag',active['Image'],base],check=True)
 suffix=payload['retail_sha256'][:12] if service=='order' else payload['dist_sha256'][:12]
 new[service]='seckill-mall-'+service+':commerce-ui-'+suffix
 copy='COPY --chown=10001:10001 order.jar /app/order.jar\n' if service=='order' else 'COPY dist/ /usr/share/nginx/html/\n'
 dockerfile=patch/('Dockerfile.'+service);dockerfile.write_text('FROM '+base+'\n'+copy)
 r=subprocess.run(['docker','build','-f',str(dockerfile),'-t',new[service],str(patch)],capture_output=True);assert r.returncode==0,'image build failed'
config['services']['order']['image']=new['order'];config['services']['gateway']['image']=new['gateway'];images.write_text(json.dumps(config))
args=['docker','compose','-p','seckill-mall-cloud','--env-file','deploy/.env.stack','--env-file',str(stage/'.env.support'),'-f','deploy/compose.yml','-f','deploy/compose.domain.yml','-f',str(stage/'deploy/compose.support.yml'),'-f',str(images),'-f',str(stage/'deploy/compose.support.paths.json'),'up','-d','--no-deps','--no-build','--pull','never','--wait','--wait-timeout','150']
for service in ('order','gateway'):
 r=subprocess.run(args+[service],cwd=root,capture_output=True)
 if r.returncode:
  images.write_bytes(original);rollback=subprocess.run(args+['order','gateway'],cwd=root,capture_output=True);raise RuntimeError('release failed; rollback exit='+str(rollback.returncode))
assert original_accounts.issubset(accounts()),'Existing account records changed'
print(json.dumps({'existing_accounts_preserved':len(original_accounts),'healthy':True,'images':new,'previous_images':old,'changed_jar_entries':changed,'dist_sha256':payload['dist_sha256'],'retail_sha256':payload['retail_sha256'],'mysql_backup':str(backup/'mysql.sql.gz'),'database_migration':False,'mysql_redis_support_recreated':False}))
"""
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','root@1.12.76.148','python3 -c '+shlex.quote(remote)],input=json.dumps({'dist_sha256':sha,'retail':base64.b64encode(class_file).decode(),'retail_sha256':hashlib.sha256(class_file).hexdigest()}).encode(),capture_output=True)
if r.returncode:raise RuntimeError('Commerce release failed; private logs withheld')
d=json.loads(r.stdout);Path('tests/reports/COMMERCE-ui-release.json').write_text(json.dumps(d,indent=2));print(json.dumps(d))
