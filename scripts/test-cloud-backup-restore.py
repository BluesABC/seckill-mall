"""将云端备份经加密SSH读取至内存，在WSL无网络的临时MySQL容器完整恢复；不落盘备份正文。"""
import gzip,json,re,subprocess,time,uuid
from pathlib import Path

staging=json.loads(Path('tests/reports/SUPPORT-cloud-staging.json').read_text())
backup=staging['backup_directory']+'/mysql.sql.gz'
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','root@1.12.76.148','cat '+backup],capture_output=True,check=True)
sql=gzip.decompress(r.stdout)
name='support-restore-'+uuid.uuid4().hex[:10]
def docker(*args,input=None):
    r=subprocess.run(['wsl','-e','docker',*args],input=input,capture_output=True)
    if r.returncode:
        codes=re.findall(rb'ERROR ([0-9]+)',r.stderr)
        raise RuntimeError('isolated restore failed, MySQL codes='+str([x.decode() for x in codes]))
    return r.stdout
started=time.monotonic()
try:
    docker('run','--rm','-d','--name',name,'--network','none','--memory','384m','-e','MYSQL_ALLOW_EMPTY_PASSWORD=yes','mysql:8.4','--innodb-buffer-pool-size=64M','--performance-schema=OFF')
    for _ in range(100):
        r=subprocess.run(['wsl','-e','docker','exec',name,'mysqladmin','-uroot','ping'],capture_output=True)
        logs=subprocess.run(['wsl','-e','docker','logs',name],capture_output=True)
        if r.returncode==0 and b'MySQL init process done. Ready for start up.' in logs.stdout+logs.stderr:break
        time.sleep(1)
    else:raise RuntimeError('isolated mysql not ready')
    docker('exec','-i',name,'mysql','-uroot',input=sql)
    versions=docker('exec',name,'mysql','-uroot','-N','-B','seckill_mall','-e','SELECT version FROM schema_migrations ORDER BY version').decode().splitlines()
    assert len(versions)==13 and versions[-1]=='013_wechat_login'
    docker('exec','-i',name,'mysql','-uroot','seckill_mall',input=Path('scripts/sql/014_support_cases.sql').read_bytes())
    count=docker('exec',name,'mysql','-uroot','-N','-B','seckill_mall','-e',"SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='seckill_mall' AND table_name='support_cases'").decode().strip()
    assert count=='1'
    report={'cloud_database_touched':False,'network':'none','backup_restored':True,'restored_migrations':len(versions),'migration_014_schema_tested':True,'elapsed_seconds':round(time.monotonic()-started,2),'platform':'WSL Linux MySQL container; Windows orchestration, no host database restore'}
    Path('tests/reports/SUPPORT-cloud-backup-restore.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report))
finally:
    subprocess.run(['wsl','-e','docker','stop','-t','10',name],capture_output=True)
