"""执行一次公网50在途五分钟知识问答，保留检查点，不自动重放失败负载。"""
import json,subprocess
import uuid
from pathlib import Path
from knowledge_report import save_report
ROOT=Path(__file__).resolve().parents[1]
# 复用同一50用户/问题/配额/断言逻辑，移除隔离候选服务器初始化。
candidate=(ROOT/'tests/knowledge_candidate_soak.py').read_text(encoding='utf-8')
body=candidate[candidate.index("report=Path("):]
body=body.replace("Path('/data/knowledge-soak.json')","Path('/tmp/knowledge-production-public-soak.json')")
body=body.replace('http://127.0.0.1:18099/api/support/chat','https://mall.zofolio.top/api/support/chat')
body=body.replace("report.write_text(json.dumps(result));server.should_exit=True;thread.join(timeout=10)","report.write_text(json.dumps(result))")
body=body.replace('candidate actual HTTP; 4 execution slots / 50 admitted; real model and Java USER identities; isolated state; business GET only; excludes public gateway','production public HTTPS gateway; real model and Java USER identities; dedicated test sessions; knowledge questions only')
source='import concurrent.futures,hashlib,json,threading,time,uuid\nfrom pathlib import Path\nimport httpx\n'+body
run_id=uuid.uuid4().hex
checkpoint_path='/tmp/knowledge-production-public-soak.json'
# 初始化与注册失败也要留下本次检查点，不能误读上次结果或丢失安全错误类别。
wrapper="import json,pathlib\np=pathlib.Path("+repr(checkpoint_path)+")\np.write_text(json.dumps({'run_id':"+repr(run_id)+",'status':'STARTING','requests':[]}))\ntry:\n exec("+repr(source)+")\nexcept Exception as error:\n result=json.loads(p.read_text());result['run_id']="+repr(run_id)+";result['status']='FAILED';result['error_type']=type(error).__name__;result['http_status']=getattr(getattr(error,'response',None),'status_code',None);p.write_text(json.dumps(result));raise SystemExit(1)\n"
ssh=['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ServerAliveInterval=15','root@1.12.76.148']
run=subprocess.run(ssh+['docker exec -i seckill-mall-cloud-support-1 python -'],input=wrapper.encode(),capture_output=True)
checkpoint=subprocess.run(ssh+['docker exec seckill-mall-cloud-support-1 cat /tmp/knowledge-production-public-soak.json'],capture_output=True)
if checkpoint.returncode:raise RuntimeError('Checkpoint unavailable; do not replay automatically')
result=json.loads(checkpoint.stdout)
save_report(ROOT/'tests/reports/KNOWLEDGE-production-public-soak.json',result)
if run.returncode:raise RuntimeError('Public soak failed; checkpoint preserved; no automatic replay')
print(json.dumps(result['summary']))
if not result.get('gate_passed'):raise SystemExit(1)
