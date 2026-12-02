"""云端暂存校验/备份/私有模型配置；不执行迁移、加载镜像或切流。"""
import json
import shlex
import subprocess
from pathlib import Path

remote=r'''
import datetime,gzip,hashlib,json,os,pathlib,subprocess,tarfile,sys
root=pathlib.Path('/opt/seckill-mall')
stage=root/'incoming/support-release-20261120'
manifest=json.loads((stage/'manifest.json').read_text())
for name,digest in manifest['sha256'].items():
    p=(stage/name).resolve()
    if stage.resolve() not in p.parents:raise RuntimeError('invalid manifest path')
    with p.open('rb') as stream:
        actual=hashlib.sha256()
        for chunk in iter(lambda:stream.read(1024*1024),b''):actual.update(chunk)
    if actual.hexdigest()!=digest:raise RuntimeError('package checksum mismatch')
config=json.loads(sys.stdin.read())
assert config.get('MALL_SUPPORT_API_KEY') and config.get('MALL_SUPPORT_ENDPOINT','').startswith('https://')
assert all('\n' not in v and '\r' not in v for v in config.values())
secret=stage/'.env.support'
content=''.join(k+'='+v+'\n' for k,v in config.items())
if secret.exists():
    assert secret.read_text()==content,'existing staged model config differs'
else:
    fd=os.open(secret,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    with os.fdopen(fd,'w') as f:f.write(content)
os.chmod(secret,0o600)
backup=root/'backups'/('support-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
backup.mkdir(parents=True,mode=0o700)
archive=backup/'deployment.tar.gz'
with tarfile.open(archive,'w:gz') as tar:tar.add(root/'deploy',arcname='deploy')
os.chmod(archive,0o600)
command='MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysqldump -uroot --single-transaction --no-tablespaces --routines --events --triggers --hex-blob --databases "$MYSQL_DATABASE"'
dump=backup/'mysql.sql.gz'
with gzip.open(dump,'wb') as target:
    p=subprocess.Popen(['docker','exec','seckill-mall-cloud-mysql-1','sh','-c',command],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    for chunk in iter(lambda:p.stdout.read(1024*1024),b''):target.write(chunk)
    error=p.stderr.read();status=p.wait()
if status:raise RuntimeError('database backup failed')
os.chmod(dump,0o600)
size=0
with gzip.open(dump,'rb') as f:
    for chunk in iter(lambda:f.read(1024*1024),b''):size+=len(chunk)
assert size>1000
result={'package_hashes_verified':len(manifest['sha256']),'staged_model_config_mode':'0600','backup_directory':str(backup),'database_backup_uncompressed_bytes':size,'database_gzip_integrity':'ok','migration_executed':False,'traffic_switched':False,'backup_restore_tested':False}
print(json.dumps(result))
'''
values={}
for line in Path('build/wsl/support-lab.env').read_text().splitlines():
    if '=' in line:
        key,value=line.split('=',1)
        if key in ('MALL_SUPPORT_API_KEY','MALL_SUPPORT_ENDPOINT','MALL_SUPPORT_MODEL'):values[key]=value
values.setdefault('MALL_SUPPORT_ENDPOINT','https://api.deepseek.com/chat/completions')
values.setdefault('MALL_SUPPORT_MODEL','deepseek-chat')
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','root@1.12.76.148','python3 -c '+shlex.quote(remote)],input=json.dumps(values),capture_output=True,text=True)
if r.returncode:raise RuntimeError('cloud staging failed; private remote errors withheld')
result=json.loads(r.stdout)
Path('tests/reports/SUPPORT-cloud-staging.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result))
