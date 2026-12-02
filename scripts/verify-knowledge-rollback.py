"""旧镜像→新镜像的隔离卷兼容演练，不切换线上容器。"""
import json,shlex,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
activation=json.loads((ROOT/'tests/reports/KNOWLEDGE-production-activation.json').read_text())
remote=r'''
import json,pathlib,subprocess,sys,uuid
release=json.loads(sys.stdin.read());directory=pathlib.Path('/var/lib/seckill-mall-support-backups')
source=max(directory.glob('support-*.sqlite'),key=lambda p:p.stat().st_mtime)
volume='knowledge-rollback-'+uuid.uuid4().hex
subprocess.run(['docker','volume','create',volume],capture_output=True,check=True)
def run(image,code):
    r=subprocess.run(['docker','run','--rm','--network','none','--user','0:0','--mount','source='+volume+',target=/data','--mount','type=bind,source='+str(directory)+',target=/backup,readonly','-e','MALL_SUPPORT_MODEL=deepseek-flash','--entrypoint','python',image,'-c',code],capture_output=True)
    if r.returncode:raise RuntimeError('ROLLBACK_REHEARSAL_FAILED')
    return json.loads(r.stdout)
try:
    old=run(release['previous_image_id'],"import sqlite3,json; src=sqlite3.connect('file:/backup/"+source.name+"?mode=ro',uri=True); dst=sqlite3.connect('/data/support.sqlite'); src.backup(dst); src.close(); dst.close(); from agent import Agent; a=Agent(); c=sqlite3.connect('/data/support.sqlite'); assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'; print(json.dumps({'turns':c.execute('SELECT count(*) FROM turns').fetchone()[0],'context_column_preserved':'knowledge_query' in [x[1] for x in c.execute('PRAGMA table_info(turns)')]}))")
    new=run(release['image'],"import os,json,sqlite3; os.environ['MALL_KNOWLEDGE_REQUIRE_VERIFIER']='0'; from start_support import bootstrap; bootstrap(); from agent import Agent; a=Agent(); from knowledge_lifecycle import digest; c=sqlite3.connect('/data/support.sqlite'); assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'; print(json.dumps({'turns':c.execute('SELECT count(*) FROM turns').fetchone()[0],'index_sha256':digest('/data/knowledge/current.sqlite')}))")
    assert old['turns']==new['turns'] and old['context_column_preserved']
    print(json.dumps({'passed':True,'old_image_reads_new_schema':True,'new_image_resumes':True,'history_count_preserved':True,'turns':new['turns'],'index_sha256':new['index_sha256'],'scope':'isolated compatibility rehearsal; live service not switched','source_backup':source.name}))
finally:subprocess.run(['docker','volume','rm',volume],capture_output=True)
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','root@1.12.76.148','python3 -c '+shlex.quote(remote)],input=json.dumps(activation).encode(),capture_output=True)
if r.returncode:raise RuntimeError('Rollback rehearsal failed; private logs withheld')
report=json.loads(r.stdout);(ROOT/'tests/reports/KNOWLEDGE-production-rollback.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report))
