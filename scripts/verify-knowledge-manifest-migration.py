"""隔离验证评测清单必须与镜像配对，迁移和回退均恢复可启动状态。"""
import json,shlex,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
candidate=json.loads((ROOT/'tests/reports/KNOWLEDGE-production-candidate.json').read_text(encoding='utf-8'))
remote=r'''
import json,subprocess,sys,uuid
candidate=json.loads(sys.stdin.read());active=json.loads(subprocess.check_output(['docker','inspect','seckill-mall-cloud-support-1'],text=True))[0]
volume='knowledge-manifest-rehearsal-'+uuid.uuid4().hex
subprocess.run(['docker','volume','create',volume],check=True,capture_output=True)
def run(image,code,success=True):
    result=subprocess.run(['docker','run','--rm','--network','none','--user','10001:10001','--mount','source='+volume+',target=/data','-e','MALL_SUPPORT_MODEL=deepseek-flash','--entrypoint','python',image,'-c',code],capture_output=True)
    assert (result.returncode==0)==success,'MANIFEST_REHEARSAL_FAILED'
try:
    run(active['Image'],"from start_support import bootstrap; bootstrap(); import pathlib,shutil; from knowledge_lifecycle import digest; p=pathlib.Path('/data/knowledge/current.sqlite'); shutil.copyfile(p.parent/'releases'/(digest(p)+'.json'),'/data/original-manifest.json')")
    run(candidate['image'],"from start_support import bootstrap; bootstrap()",False)
    run(candidate['image'],"from knowledge_lifecycle import publish_index; publish_index('/app/knowledge.sqlite','/data/knowledge','/app/knowledge-evaluation.json'); from start_support import bootstrap; bootstrap()")
    run(active['Image'],"from start_support import bootstrap; bootstrap()",False)
    run(candidate['image'],"import pathlib; from knowledge_lifecycle import atomic_manifest,digest; p=pathlib.Path('/data/knowledge/current.sqlite'); atomic_manifest(p.parent/'releases'/(digest(p)+'.json'),pathlib.Path('/data/original-manifest.json').read_bytes())")
    run(active['Image'],"from start_support import bootstrap; bootstrap()")
    print(json.dumps({'passed':True,'mismatched_manifest_rejected':True,'candidate_starts_after_migration':True,'old_image_starts_after_manifest_restore':True,'live_volume_modified':False,'candidate_image':candidate['image']}))
finally:subprocess.run(['docker','volume','rm',volume],capture_output=True)
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','root@1.12.76.148','python3 -c '+shlex.quote(remote)],input=json.dumps(candidate).encode(),capture_output=True)
if r.returncode:raise RuntimeError('Manifest migration rehearsal failed; private logs withheld')
report=json.loads(r.stdout);(ROOT/'tests/reports/KNOWLEDGE-production-manifest-migration.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report))
