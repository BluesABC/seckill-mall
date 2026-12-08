"""本机客服切换预检：只比较配置/原卷并保留旧镜像，不切换容器、不输出密钥。"""
import json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def run(args):return subprocess.run(args,cwd=ROOT,capture_output=True,text=True,check=True,timeout=30).stdout
report=ROOT/'tests/reports/wsl/coupons-support-cutover-preflight.json'
report.write_text(json.dumps({'passed':False,'status':'RUNNING'}))
try:
 current=json.loads(run(['docker','inspect','seckill-mall-stack-support-1']))[0]
 candidate=json.loads(run(['docker','image','inspect','seckill-mall-support:coupons-privacy-20261203']))[0]
 config=json.loads(run(['docker','compose','-p','seckill-mall-stack','--env-file','deploy/.env.stack','-f','deploy/compose.yml','-f','deploy/compose.sentinel.yml','-f','deploy/compose.support.yml','config','--format','json']))
 actual=dict(value.split('=',1) for value in current['Config']['Env'])
 expected=config['services']['support'].get('environment',{})
 different=[name for name,value in expected.items() if str(value)!=actual.get(name)]
 volumes=[v for v in config['services']['support'].get('volumes',[]) if v.get('target')=='/data']
 mounts=[m for m in current['Mounts'] if m['Destination']=='/data']
 assert len(volumes)==len(mounts)==1,'Unexpected data mounts'
 expected_volume=config['volumes'][volumes[0]['source']]['name']
 assert mounts[0]['Type']=='volume' and mounts[0]['Name']==expected_volume,'Data volume mismatch'
 assert not different,'Environment differs: '+','.join(different)
 rollback='seckill-mall-support:before-coupons-privacy-20261203'
 # 固定回退标签只在不存在时创建，后续预检不能覆盖最初版本。
 old=subprocess.run(['docker','image','inspect',rollback],capture_output=True,text=True)
 if old.returncode:run(['docker','tag',current['Image'],rollback])
 else:assert json.loads(old.stdout)[0]['Id']==current['Image'],'Rollback tag already refers to another version'
 result={'passed':True,'currentImage':current['Image'],'candidateImage':candidate['Id'],'dataVolume':expected_volume,'environmentMatches':True,'rollbackTag':rollback,'containerChanged':False}
except Exception as error:result={'passed':False,'errorType':type(error).__name__,'reason':str(error) if isinstance(error,AssertionError) else 'PREFLIGHT_DEPENDENCY_FAILED'}
report.write_text(json.dumps(result,indent=2));print(json.dumps(result));raise SystemExit(0 if result['passed'] else 1)
