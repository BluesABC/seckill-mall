"""在云端临时目录测量词法候选+真实语义证据核验，不更改运行镜像。"""
import argparse,base64,hashlib,json,shlex,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--split',choices=['dev','test','all'],default='dev');p.add_argument('--dataset',default='tests/knowledge/evaluation.jsonl');p.add_argument('--run-name');p.add_argument('--index',default='build/wsl/knowledge-eval.sqlite');a=p.parse_args()
files={name:base64.b64encode(Path(path).read_bytes()).decode() for name,path in {'knowledge_index.py':'scripts/knowledge.py','knowledge_runtime.py':'src/support/knowledge_runtime.py','knowledge_lifecycle.py':'src/support/knowledge_lifecycle.py','index.sqlite':a.index,'cases.jsonl':a.dataset}.items()}
remote=r"""
import base64,concurrent.futures,hashlib,json,os,pathlib,sys,tempfile,time,re,unicodedata
payload=json.loads(sys.stdin.readline());directory=pathlib.Path(tempfile.mkdtemp(prefix='knowledge-quality-'))
for name,data in payload['files'].items():(directory/name).write_bytes(base64.b64decode(data))
sys.path.insert(0,str(directory))
from knowledge_index import search
from knowledge_runtime import EvidenceSelection,verify_evidence
from langchain_openai import ChatOpenAI
endpoint=os.environ['MALL_SUPPORT_ENDPOINT'].removesuffix('/chat/completions')
judge=ChatOpenAI(api_key=os.environ['MALL_SUPPORT_API_KEY'],base_url=endpoint,model=os.getenv('MALL_SUPPORT_MODEL','deepseek-chat'),temperature=0,max_tokens=1200,timeout=5,max_retries=0,extra_body={'thinking':{'type':'disabled'}}).with_structured_output(EvidenceSelection,method='function_calling')
cases=[json.loads(line) for line in (directory/'cases.jsonl').read_text().splitlines()];cases=[x for x in cases if payload['split']=='all' or x['split']==payload['split']]
def run(case):
 start=time.monotonic();error=None;proposed=None
 def select(model,messages):
  nonlocal proposed
  proposed=model.invoke(messages);return proposed
 hits=search(directory/'index.sqlite',case['query'],internal=case['role']=='ADMIN',include_demo=case['include_demo'],period=case['period'],limit=5,candidate_mode=True)
 try:selected=verify_evidence(case['query'],hits,judge,select) if hits else []
 except Exception as exc:selected=[];error=type(exc).__name__
 correct=any((case['expected_section'] and x['section']==case['expected_section']) or (case['expected_document'] and x['id']==case['expected_document']) for x in selected)
 normalized=re.sub(r'[\s,]+','',unicodedata.normalize('NFKC',' '.join(x['text'] for x in selected)))
 correct=correct and all(term in normalized for term in case.get('expected_terms',[]))
 return {**case,'correct_evidence':correct,'candidates':len(hits),'accepted':bool(selected),'evidence':selected,'error':error,'proposed':proposed.model_dump() if error and hasattr(proposed,'model_dump') else None,'elapsed_ms':round((time.monotonic()-start)*1000,2)}
with concurrent.futures.ThreadPoolExecutor(4) as pool:rows=list(pool.map(run,cases))
positive=[x for x in rows if x['answerable']];negative=[x for x in rows if not x['answerable']]
result={'split':payload['split'],'label_origin':'AI-authored source-grounded evaluation; not independent human certification','model':os.getenv('MALL_SUPPORT_MODEL','deepseek-chat'),'verification_timeout_seconds':5,'summary':{'positive':len(positive),'negative':len(negative),'evidence_recall':sum(x['correct_evidence'] for x in positive)/max(1,len(positive)),'false_acceptance':sum(x['accepted'] for x in negative)/max(1,len(negative)),'verification_errors':sum(bool(x['error']) for x in rows)},'cases':rows}
result['groups']={}
for name in sorted({x.get('expected_section') or ('sales_pdf' if x.get('expected_document') else 'unanswerable') for x in rows}):
 group=[x for x in rows if (x.get('expected_section') or ('sales_pdf' if x.get('expected_document') else 'unanswerable'))==name]
 result['groups'][name]={'cases':len(group),'correct':sum(x['correct_evidence'] if x['answerable'] else not x['accepted'] and not x['error'] for x in group),'errors':sum(bool(x['error']) for x in group)}
result['artifacts']={name:hashlib.sha256((directory/name).read_bytes()).hexdigest() for name in payload['files']}
print(json.dumps(result,ensure_ascii=False))
"""
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ServerAliveInterval=15','root@1.12.76.148','docker exec -i seckill-mall-cloud-support-1 python -c '+shlex.quote(remote)],input=(json.dumps({'split':a.split,'files':files})+'\n').encode(),capture_output=True)
if r.returncode:raise RuntimeError('Semantic evaluation failed; private logs withheld')
result=json.loads(r.stdout);Path('tests/reports/wsl/knowledge-semantic-'+(a.run_name or a.split)+'.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(result['summary']))
