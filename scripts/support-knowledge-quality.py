"""每日小样本知识证据抽检；仅记录数量和状态，不记录正文或模型凭据。"""
import json
import subprocess
from support_job_status import record

CODE=r'''
import json,os,pathlib
from start_support import bootstrap
bootstrap()
from knowledge_index import search
from knowledge_lifecycle import read_revocations
from knowledge_runtime import EvidenceSelection,verify_evidence
from langchain_openai import ChatOpenAI
index=pathlib.Path(os.environ['MALL_KNOWLEDGE_INDEX'])
judge=ChatOpenAI(api_key=os.environ['MALL_SUPPORT_API_KEY'],base_url=os.environ['MALL_SUPPORT_ENDPOINT'].removesuffix('/chat/completions'),model=os.environ['MALL_SUPPORT_MODEL'],temperature=0,max_tokens=1200,timeout=5,max_retries=0,extra_body={'thinking':{'type':'disabled'}}).with_structured_output(EvidenceSelection,method='function_calling')
cases=[('账号过期需要重新注册吗','账号与登录'),('加购会占库存吗','商品尺码与购物车'),('收银台支持的支付方式在哪里看','支付与超时'),('知识库每天自动给我发优惠券吗',None)]
passed=0
for query,expected in cases:
    hits=search(index,query,limit=5,candidate_mode=True,excluded_document_ids=read_revocations(index.parent))
    evidence=verify_evidence(query,hits,judge,lambda model,messages:model.invoke(messages)) if hits else []
    passed+=int(any(x['section']==expected for x in evidence) if expected else not evidence)
print(json.dumps({'cases':len(cases),'passed':passed,'healthy':passed==len(cases)}))
'''

if __name__=='__main__':
    try:
        result=subprocess.run(['docker','exec','-i','seckill-mall-cloud-support-1','python','-'],input=CODE.encode(),capture_output=True,timeout=60)
        if result.returncode:raise RuntimeError('QUALITY_EXECUTION_FAILED')
        summary=json.loads(result.stdout);healthy=summary['healthy']
    except Exception:
        summary={'healthy':False,'error':'QUALITY_CHECK_UNAVAILABLE'};healthy=False
    record('knowledge-quality',healthy)
    print(json.dumps({'event':'knowledge_quality',**summary}))
    raise SystemExit(0 if healthy else 1)
