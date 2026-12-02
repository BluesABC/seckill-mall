"""真实管理员身份及PDF多轮只读验收，凭据仅从临时环境读取。"""
import json,os,re,uuid
import httpx
from start_support import bootstrap
bootstrap()
from agent import Agent,Chat
with httpx.Client(base_url='https://mall.zofolio.top',timeout=30,trust_env=False) as client:
    response=client.post('/api/auth/login',json={'username':os.environ.pop('KNOWLEDGE_TEST_USERNAME'),'password':os.environ.pop('KNOWLEDGE_TEST_PASSWORD')});response.raise_for_status()
    auth='Bearer '+response.json()['token']
    identity=client.get('/api/auth/me',headers={'Authorization':auth});identity.raise_for_status();assert identity.json()['role']=='ADMIN'
    a=Agent();original=a.call
    def readonly(auth,method,path,body=None):
        if method!='GET':raise AssertionError('BUSINESS_WRITE_ATTEMPTED')
        return original(auth,method,path,body)
    a.call=readonly;session=str(uuid.uuid4());rows=[]
    for question,terms in [('2026Q3演示净销量第一名是谁？引用PDF。',['AERO/01','1140']),('那第二名呢？',['COURT/02','760']),('不要演示，只要真实销售数据',[]),('2026Q3演示净销售额第一名是多少？',['910860']),('那2026Q4呢？',[])]:
        result=a.chat(Chat(session_id=session,messages=[{'role':'user','content':question}]),auth)
        text=re.sub(r'[\s,]+','',result.get('answer',''))
        citations=result.get('citations',[])
        ok=(bool(citations) and all(term in text for term in terms) and all(x['source'].endswith('.pdf') for x in citations)) if terms else not citations
        rows.append({'question':question,'passed':bool(ok) and not result.get('error'),'answer':result.get('answer'),'citations':citations})
    print(json.dumps({'passed':all(x['passed'] for x in rows),'cases':rows,'scope':'real Java ADMIN identity; candidate isolated state; business GET only'},ensure_ascii=False))
