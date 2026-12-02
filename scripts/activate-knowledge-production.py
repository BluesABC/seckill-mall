"""发布已验收候选，仅切换support；保留原配置与状态快照，失败回退。"""
import json,shlex,subprocess
from pathlib import Path
from knowledge_report import save_report
ROOT=Path(__file__).resolve().parents[1]
candidate=json.loads((ROOT/'tests/reports/KNOWLEDGE-production-candidate.json').read_text(encoding='utf-8'))
for name in ('live','admin'):
    evidence=json.loads((ROOT/f'tests/reports/KNOWLEDGE-production-candidate-{name}.json').read_text(encoding='utf-8'))
    assert evidence['passed'] and evidence.get('candidate_image')==candidate['image'],'STALE_CANDIDATE_EVIDENCE'
soak=json.loads((ROOT/'tests/reports/KNOWLEDGE-production-candidate-soak.json').read_text(encoding='utf-8'))
assert soak['gate_passed'] and soak.get('candidate_image')==candidate['image'],'STALE_SOAK_EVIDENCE'
rehearsal=json.loads((ROOT/'tests/reports/KNOWLEDGE-production-rehearsal.json').read_text(encoding='utf-8'));assert rehearsal['image']==candidate['image'] and rehearsal['knowledge_backup_restore']
migration=json.loads((ROOT/'tests/reports/KNOWLEDGE-production-manifest-migration.json').read_text(encoding='utf-8'))
assert migration['passed'] and migration['candidate_image']==candidate['image'],'MANIFEST_MIGRATION_NOT_VERIFIED'
remote=r'''
import datetime,json,pathlib,subprocess,sys
candidate=json.loads(sys.stdin.read());root=pathlib.Path('/opt/seckill-mall');stage=root/'incoming/support-release-20261120'
active=json.loads(subprocess.check_output(['docker','inspect','seckill-mall-cloud-support-1'],text=True))[0]
assert active['Image']==candidate['previous_image_id'],'BASE_CHANGED_REVALIDATE'
stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
archive=root/'incoming/knowledge-production'/('activation-'+stamp);archive.mkdir(mode=0o700)
images=stage/'deploy/compose.support.images.json';paths=stage/'deploy/compose.support.paths.json'
original_images=images.read_bytes();original_paths=paths.read_bytes()
(archive/'images.json').write_bytes(original_images);(archive/'paths.json').write_bytes(original_paths)
backup='/data/pre-knowledge-production-'+stamp+'.sqlite'
r=subprocess.run(['docker','exec','seckill-mall-cloud-support-1','python','maintenance.py','backup','--state','/data/support.sqlite','--destination',backup],capture_output=True)
assert r.returncode==0,'STATE_BACKUP_FAILED'
manifest_backup=None
def candidate_volume(code,data=None):
    model=next(x for x in active['Config']['Env'] if x.startswith('MALL_SUPPORT_MODEL='))
    return subprocess.run(['docker','run','--rm','-i','--network','none','--volumes-from','seckill-mall-cloud-support-1','-e',model,'--entrypoint','python',candidate['image'],'-c',code],input=data,capture_output=True)
# 检索实现变化时，同一索引的旧评测清单也需更新；先归档，回退时必须配对恢复。
capture=candidate_volume("import pathlib,sys; from knowledge_lifecycle import digest; p=pathlib.Path('/data/knowledge/current.sqlite'); sys.stdout.buffer.write((p.parent/'releases'/(digest(p)+'.json')).read_bytes())")
if 'MALL_KNOWLEDGE_INDEX=/data/knowledge/current.sqlite' in active['Config']['Env']:
    assert capture.returncode==0,'EXISTING_MANIFEST_UNREADABLE'
if capture.returncode==0:
    manifest_backup=capture.stdout;(archive/'knowledge-manifest.json').write_bytes(manifest_backup)
    update=candidate_volume("from knowledge_lifecycle import digest,publish_index; assert digest('/app/knowledge.sqlite')==digest('/data/knowledge/current.sqlite'),'INDEX_UPDATE_REQUIRES_SEPARATE_PUBLICATION'; publish_index('/app/knowledge.sqlite','/data/knowledge','/app/knowledge-evaluation.json')")
    assert update.returncode==0,'MANIFEST_MIGRATION_FAILED'
config=json.loads(original_images);config['services']['support']['image']=candidate['image']
override=json.loads(original_paths);support=override['services']['support']
support.setdefault('environment',{}).update({'MALL_KNOWLEDGE_INDEX':'/data/knowledge/current.sqlite','MALL_KNOWLEDGE_REQUIRE_VERIFIER':'1'})
support['healthcheck']={'test':['CMD','python','-c',"import urllib.request; urllib.request.urlopen('http://127.0.0.1:8090/health/ready',timeout=5)"],'interval':'10s','timeout':'6s','retries':6,'start_period':'20s'}
args=['docker','compose','-p','seckill-mall-cloud','--env-file','deploy/.env.stack','--env-file',str(stage/'.env.support'),'-f','deploy/compose.yml','-f','deploy/compose.domain.yml','-f',str(stage/'deploy/compose.support.yml'),'-f',str(images),'-f',str(paths),'up','-d','--no-deps','--no-build','--pull','never','--wait','--wait-timeout','120','support']
images.write_text(json.dumps(config));paths.write_text(json.dumps(override))
try:
    result=subprocess.run(args,cwd=root,capture_output=True,timeout=180)
    if result.returncode:raise RuntimeError('CANDIDATE_UNHEALTHY')
    verify=subprocess.run(['docker','exec','seckill-mall-cloud-support-1','python','-c',"from start_support import bootstrap; bootstrap()"],capture_output=True)
    if verify.returncode:raise RuntimeError('ACTIVE_INDEX_INVALID')
except Exception:
    if manifest_backup is not None:
        restored=candidate_volume("import pathlib,sys; from knowledge_lifecycle import digest,atomic_manifest; p=pathlib.Path('/data/knowledge/current.sqlite'); atomic_manifest(p.parent/'releases'/(digest(p)+'.json'),sys.stdin.buffer.read())",manifest_backup)
        if restored.returncode:raise RuntimeError('ROLLBACK_MANIFEST_RESTORE_FAILED')
    images.write_bytes(original_images);paths.write_bytes(original_paths)
    rollback=subprocess.run(args,cwd=root,capture_output=True,timeout=180)
    print(json.dumps({'healthy':False,'rolled_back':rollback.returncode==0,'archive':str(archive)}));sys.exit(1)
print(json.dumps({'healthy':True,'image':candidate['image'],'previous_image_id':active['Image'],'state_backup':backup,'configuration_archive':str(archive),'only_support_recreated':True}))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','root@1.12.76.148','python3 -c '+shlex.quote(remote)],input=json.dumps(candidate).encode(),capture_output=True)
if r.stdout:
    report=json.loads(r.stdout);save_report(ROOT/'tests/reports/KNOWLEDGE-production-activation.json',report);print(json.dumps(report))
if r.returncode:raise RuntimeError('Activation failed; private logs withheld; inspect activation report')
