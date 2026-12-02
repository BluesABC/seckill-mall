"""将真实线上知识备份只读挂载到隔离容器，按质量门禁恢复并验证。"""
import json,shlex,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
remote=r'''
import json,pathlib,subprocess,sys,uuid
directory=pathlib.Path('/var/lib/seckill-mall-support-backups')
manifests=sorted(directory.glob('knowledge-*.manifest.json'),key=lambda p:p.stat().st_mtime)
assert manifests,'NO_KNOWLEDGE_BACKUP'
manifest=manifests[-1];index=manifest.with_name(manifest.name.replace('.manifest.json','.sqlite'))
data=json.loads(manifest.read_text());assert 'backup_revocations' in data
active=json.loads(subprocess.check_output(['docker','inspect','seckill-mall-cloud-support-1'],text=True))[0]
model=next(x.split('=',1)[1] for x in active['Config']['Env'] if x.startswith('MALL_SUPPORT_MODEL='))
volume='knowledge-actual-restore-'+uuid.uuid4().hex
subprocess.run(['docker','volume','create',volume],check=True,capture_output=True)
code="""
import json,pathlib,shutil
from knowledge_lifecycle import digest,validate_gate,atomic_manifest,read_revocations,publish_index,engine
index=pathlib.Path('/backup')/INDEX_NAME
metadata=json.loads((pathlib.Path('/backup')/MANIFEST_NAME).read_text())
assert digest(index)==metadata['index_sha256']
validate_gate(index,metadata['evaluation'])
root=pathlib.Path('/data/restore');root.mkdir(mode=0o700)
atomic_manifest(root/'revocations.json',json.dumps(metadata['backup_revocations']).encode())
revoked=read_revocations(root)
publish_index(index,root,metadata['evaluation'])
hits=engine().search(root/'current.sqlite','账号登录失效',excluded_document_ids=revoked)
assert hits and hits[0]['id']=='shopping-help'
print(json.dumps({'restored':True,'index_sha256':digest(root/'current.sqlite'),'revocations_preserved':revoked==metadata['backup_revocations']['revoked'],'restored_query_verified':True}))
""".replace('INDEX_NAME',repr(index.name)).replace('MANIFEST_NAME',repr(manifest.name))
try:
    r=subprocess.run(['docker','run','--rm','--network','none','--user','0:0','--mount','type=bind,source='+str(directory)+',target=/backup,readonly','--mount','source='+volume+',target=/data','-e','MALL_SUPPORT_MODEL='+model,'--entrypoint','python',active['Config']['Image'],'-c',code],capture_output=True)
    if r.returncode:raise RuntimeError('ACTUAL_BACKUP_RESTORE_FAILED')
    report=json.loads(r.stdout);report.update({'backup':index.name,'manifest':manifest.name,'live_volume_modified':False,'image':active['Config']['Image'],'backup_mode':oct(index.stat().st_mode&0o777),'directory_mode':oct(directory.stat().st_mode&0o777)})
    print(json.dumps(report))
finally:subprocess.run(['docker','volume','rm',volume],capture_output=True)
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','root@1.12.76.148','python3 -c '+shlex.quote(remote)],capture_output=True)
if r.returncode:raise RuntimeError('Actual backup rehearsal failed; private logs withheld')
report=json.loads(r.stdout);(ROOT/'tests/reports/KNOWLEDGE-production-actual-restore.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report))
