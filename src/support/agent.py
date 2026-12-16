"""客服编排：模型只提取参数；认证、确认和可执行工具均由服务端约束。"""
import asyncio
import logging
import hashlib
import json
import os
import re
import secrets
import sqlite3
import time
import uuid
from contextlib import contextmanager, asynccontextmanager, closing
from contextvars import ContextVar
from threading import Lock, BoundedSemaphore
from typing import Literal, TypedDict
from urllib.parse import urlencode

import httpx
from fastapi import FastAPI, Header, HTTPException, Request, Response, Query
from observability import metrics
from langchain.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END
from pydantic import BaseModel, ConfigDict, Field
from reasoning import Reasoning, Review, PlanDraft
from knowledge_runtime import EvidenceSelection


request_trace = ContextVar('support_trace', default=None)
request_deadline = ContextVar('support_deadline', default=None)


def model_history_answer(response):
    """本人券事实只向用户展示，后续意图模型仅接收无明细占位。"""
    data=response.get('data')
    items=data.get('items',[]) if isinstance(data,dict) else []
    legacy_wallet=isinstance(items,list) and any(isinstance(item,dict) and 'userCouponId' in item for item in items)
    # 升级前的程序化适用性答复没有标记；仅模型输入脱敏，不改写用户历史。
    legacy_eligibility=str(response.get('answer','')).startswith('按当前购物车核对：')
    if response.get('private_coupon_response') or legacy_wallet or legacy_eligibility:
        return '已查询本人优惠券，具体结果仅向用户展示。'
    return response.get('answer','')[:1000] or '已处理'


class RankingArgs(BaseModel):
    """只允许固定的时间窗口和有限的榜单长度。"""
    model_config = ConfigDict(extra='forbid')
    window: Literal['7d', '30d'] = '7d'
    limit: int = Field(default=3, strict=True, ge=1, le=10)


def ranking_request(text, previous=None):
    """季度报表和操作指令留给原路由。无法表达的窗口不能悄悄替换为周榜。"""
    if previous and previous.get('intent') == 'rankings':
        size_only = re.fullmatch(r'\s*(?:那|换成|只看)?\s*(?:EU\s*)?(\d{2}(?:\.5)?)\s*码(?:的)?(?:呢|有吗)?[？?。]?\s*',text,re.I)
        if size_only:
            return {'decision': {**previous, 'size':size_only[1]}}
        days_only = re.fullmatch(r'\s*(?:那|换成|只看)?近?\s*(7|30)\s*天(?:的)?(?:呢)?[？?。]?\s*',text)
        if days_only:
            return {'decision': {**previous, 'window':days_only[1]+'d'}}
    if re.search(r'季度|季报|Q[1-4]|报表|知识库|历史|规则|统计口径|订单|退款|加购|购物车|优惠券', text, re.I):
        return None
    if not re.search(r'排行|热卖|热销|畅销|销量榜|销量最高|销量最好|卖得最好|卖的最好|卖得最多|卖的最多|最受欢迎|销售榜|销量.*(?:前|top)|人气榜', text, re.I):
        return None
    period = re.search(r'(\d+|[一二三四五六七八九十]+)\s*天', text)
    if (period and period[1] not in ('7','七','30','三十')) or re.search('今天|昨天|本月|上月|上个月|上周|本周|今年|去年|小时', text):
        return {'response': {'answer': '目前支持近 7 天和近 30 天的销量榜，你想看哪一个？'},
                'decision': Decision().model_dump()}
    month = bool(re.search(r'30\s*天|三十天|近一?个?月|最近一个月|过去一个月|近30日|30d', text, re.I))
    count = re.search(r'(?:前|top)\s*(\d+|[一二三四五六七八九十]+)', text, re.I)
    digits = '一二三四五六七八九十'
    limit = 3
    if count:
        value = count[1]
        limit = int(value) if value.isdecimal() else (digits.index(value)+1 if len(value)==1 else 11)
        if not 1 <= limit <= 10:
            return {'response': {'answer': '客服每次可查前 1 到 10 名，请指定范围。'},
                    'decision': Decision().model_dump()}
    size = re.search(r'(?:EU\s*(\d{2}(?:\.5)?)|(\d{2}(?:\.5)?)\s*码)', text, re.I)
    return {'decision': {'intent':'rankings', 'window':'30d' if month else '7d',
                         'limit':limit, 'size':(size[1] or size[2]) if size else ''}}


def ranking_answer(data, decision):
    """只引用本次快照的名次和全款销量。推荐必须先通过普通库存检查。"""
    title = '近 ' + decision['window'][:-1] + ' ' + ('天演示销量榜' if data['demo'] else '天销量榜')
    if not data['items']:
        return {'answer': title + '暂无符合条件的商品。'}
    size = decision['size']
    rows = [row for row in data['items'] if not size or size in row['availableSizes']]
    if not rows:
        return {'answer': f"{title}前 {len(data['items'])} 名中暂无 {size} 码现货。"}
    lines = [title + (f'（有 {size} 码，销量按整款统计）' if size else '')]
    for row in rows:
        suffix = '' if row['inStock'] else '，已售罄'
        lines.append(f"第{row['rank']}名 {row['title']}，售出 {row['soldUnits']} 双{suffix}")
    first = next((row for row in rows if row['inStock']), None)
    if first:
        lines.append(f"按销量推荐先看 {first['title']}，库存以结算时为准。")
    return {'answer': '\n'.join(lines)}


class Decision(BaseModel):
    model_config = ConfigDict(extra='forbid')
    intent: Literal['add_to_cart', 'query_coupons', 'query_order', 'request_refund', 'clarify', 'escalate', 'knowledge', 'search_products'] = 'clarify'
    order_id: str = ''
    sku_id: str = ''
    quantity: int | None = Field(default=None, ge=1, le=10)
    reason: str = Field(default='', max_length=500)
    return_goods: bool = False
    query: str = Field(default='', max_length=100)
    product_name: str = Field(default='', max_length=200)
    size: str = Field(default='', pattern=r'^(?:|(?:3[5-9]|4[0-9]|50)(?:\.5)?)$')
    case_id: str = ''
    carrier: str = Field(default='', max_length=60)
    tracking: str = Field(default='', max_length=100)
    order_kind: Literal['SHOP', 'SECKILL'] = 'SHOP'


class CartChoice(BaseModel):
    model_config = ConfigDict(extra='forbid')
    sku_id: str = Field(pattern=r'^[1-9][0-9]{0,18}$')
    quantity: int = Field(ge=1, le=10)


class Chat(BaseModel):
    model_config = ConfigDict(extra='forbid')
    messages: list[dict[str, str]] = Field(min_length=1, max_length=9)
    session_id: str | None = Field(default=None, pattern=r'^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$')
    confirmation: str | None = Field(default=None, max_length=64)
    cart_choice: CartChoice | None = None


class State(TypedDict, total=False):
    text: str
    knowledge_query: str
    previous_ranking: dict | None
    history: list
    auth: str
    owner: str
    decision: dict
    response: dict
    confirmation: str | None
    cart_choice: dict | None
    run_id: str
    remaining: list
    tool_results: dict
    observations: list
    observation: dict
    attempts: int
    read_retries: int
    plan_steps: list
    action: dict | None
    tool_protocol: str
    planning: str
    reflection: str


class Agent(Reasoning):
    def __init__(self, backend=None, model=None, path=None):
        self.backend = backend or httpx.Client(base_url=os.getenv('MALL_BUSINESS_URL', 'http://order:8082'), timeout=15, follow_redirects=False)
        self.model = model
        if model is None and os.getenv('MALL_SUPPORT_API_KEY'):
            endpoint = os.getenv('MALL_SUPPORT_ENDPOINT', 'https://api.deepseek.com/chat/completions')
            if not endpoint.startswith('https://'):
                raise ValueError('Model requires HTTPS')
            self.model = ChatOpenAI(api_key=os.environ['MALL_SUPPORT_API_KEY'], base_url=endpoint.removesuffix('/chat/completions'), model=os.getenv('MALL_SUPPORT_MODEL', 'deepseek-chat'), temperature=0, max_tokens=1200, timeout=15, max_retries=0, extra_body={"thinking":{"type":"disabled"}})
            self.tool_llm=ChatOpenAI(api_key=os.environ['MALL_SUPPORT_API_KEY'],base_url=endpoint.removesuffix('/chat/completions'),model=os.getenv('MALL_SUPPORT_MODEL','deepseek-chat'),temperature=0,max_tokens=1200,timeout=5,max_retries=0,extra_body={'thinking':{'type':'disabled'}})
            self.knowledge_judge=self.tool_llm.with_structured_output(EvidenceSelection,method="function_calling")
            self.critic=self.tool_llm.with_structured_output(Review,method='function_calling')
            self.planner=self.tool_llm.with_structured_output(PlanDraft,method='function_calling')
            self.model=self.model.with_structured_output(Decision,method='function_calling')
        if os.getenv('MALL_KNOWLEDGE_REQUIRE_VERIFIER')=='1' and not getattr(self,'knowledge_judge',None):
            raise ValueError('Knowledge verification model is required')
        self.path = path or os.getenv('MALL_SUPPORT_STATE', '/data/support.sqlite')
        # 在SQLite首次写入前收紧权限；已有状态库也必须显式升级，不能仅靠镜像umask。
        descriptor=os.open(self.path,os.O_CREAT|os.O_RDWR,0o600)
        try:
            os.fchmod(descriptor,0o600)
        finally:
            os.close(descriptor)
        if self.path == '/data/support.sqlite':
            os.chmod('/data',0o700)
        with self.db() as db:
            db.executescript('''
              CREATE TABLE IF NOT EXISTS pending(id TEXT PRIMARY KEY,owner TEXT,payload TEXT,expires INTEGER,state TEXT,result TEXT);
              CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,owner TEXT,tool TEXT,status TEXT,created INTEGER);
              CREATE INDEX IF NOT EXISTS audit_owner_created ON audit(owner,created);
              CREATE TABLE IF NOT EXISTS sessions(owner TEXT PRIMARY KEY,failures INTEGER DEFAULT 0,escalated INTEGER DEFAULT 0);
              CREATE TABLE IF NOT EXISTS shopping(owner TEXT PRIMARY KEY,payload TEXT,expires INTEGER);
              CREATE TABLE IF NOT EXISTS refund_context(owner TEXT PRIMARY KEY,payload TEXT,expires INTEGER);
              CREATE TABLE IF NOT EXISTS conversations(id TEXT PRIMARY KEY,user_id TEXT NOT NULL,busy_until INTEGER NOT NULL DEFAULT 0);
              CREATE TABLE IF NOT EXISTS turns(id INTEGER PRIMARY KEY,session_id TEXT NOT NULL,user_text TEXT NOT NULL,response TEXT NOT NULL);
              CREATE INDEX IF NOT EXISTS turns_session ON turns(session_id,id);
              CREATE TABLE IF NOT EXISTS human_ops(owner TEXT PRIMARY KEY,operation_key TEXT NOT NULL,result TEXT,reason TEXT NOT NULL);
              CREATE TABLE IF NOT EXISTS agent_runs(id TEXT PRIMARY KEY,owner TEXT,summary TEXT);
            ''')
        with self.db() as db:
            if 'created' not in {r['name'] for r in db.execute('PRAGMA table_info(turns)')}:
                # 历史数据从迁移时开始计保留期，避免升级时立即丢失旧会话。
                db.execute('ALTER TABLE turns ADD COLUMN created INTEGER NOT NULL DEFAULT 0')
                db.execute('UPDATE turns SET created=? WHERE created=0',(int(time.time()),))
            db.execute('CREATE INDEX IF NOT EXISTS turns_created ON turns(created)')
            if 'knowledge_query' not in {r['name'] for r in db.execute('PRAGMA table_info(turns)')}:
                db.execute("ALTER TABLE turns ADD COLUMN knowledge_query TEXT NOT NULL DEFAULT ''")
        graph = StateGraph(State)
        graph.add_node('route', self.route)
        graph.add_node('execute', self.execute)
        for name in ('plan','reason','act','observe','reflect','verify'):
            graph.add_node(name,getattr(self,name))
        graph.add_edge(START, 'route')
        graph.add_edge('route', 'plan')
        graph.add_edge('plan','reason')
        graph.add_conditional_edges('reason',lambda s:'act' if s.get('action') else 'execute',{'act':'act','execute':'execute'})
        graph.add_edge('act','observe')
        graph.add_edge('observe','reflect')
        graph.add_conditional_edges('reflect',lambda s:'reason' if s.get('remaining') else 'execute',{'reason':'reason','execute':'execute'})
        graph.add_edge('execute','verify')
        graph.add_edge('verify',END)
        self.graph = graph.compile()

    @contextmanager
    def db(self):
        db = sqlite3.connect(self.path, timeout=20)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def remaining_budget(self):
        deadline = request_deadline.get()
        remaining = deadline-time.monotonic() if deadline is not None else 45.0
        if remaining <= 0:
            raise HTTPException(504, 'REQUEST_BUDGET_EXHAUSTED')
        return remaining

    def model_call(self, model, messages):
        # SDK单次超时仍由模型客户端控制；返回后再次检查，防止继续启动写操作。
        self.remaining_budget()
        started = time.monotonic()
        succeeded=False
        try:
            result = model.invoke(messages)
            self.remaining_budget()
            succeeded=True
            return result
        finally:
            if not succeeded:metrics.failure('model')
            metrics.observe('model',time.monotonic()-started)
            logging.getLogger('uvicorn.error').info(json.dumps({'event':'support_stage','stage':'model','request_id':request_trace.get(),'elapsed_ms':round((time.monotonic()-started)*1000,2)}))

    def call(self, auth, method, path, body=None):
        remaining = self.remaining_budget()
        r = self.backend.request(method, path, headers={'Authorization': auth}, json=body, timeout=min(2 if path.startswith("/api/goods/rankings?") else 15, remaining))
        r.raise_for_status()
        return r.json()

    def chat(self, chat, auth):
        """Linux单机文件锁覆盖整轮，进程退出自动释放；不依赖超时接管。"""
        import fcntl
        # 固定256个锁文件限制磁盘增长；碰撞仅造成保守拒绝，不放宽隔离。
        key = chat.session_id or 'legacy'
        stripe = int(hashlib.sha256(key.encode()).hexdigest()[:8],16) % 256
        with open(self.path + f'.session-{stripe}.lock', 'a') as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise HTTPException(409, 'SESSION_BUSY') from None
            try:
                budget = request_deadline.set(time.monotonic()+45)
                try:
                    return self._chat(chat, auth)
                finally:
                    request_deadline.reset(budget)
            finally:
                fcntl.flock(lock, fcntl.LOCK_UN)

    def _chat(self, chat, auth):
        if not auth or not re.fullmatch(r'Bearer [0-9a-f]{64}', auth):
            raise HTTPException(401, 'AUTH_REQUIRED')
        # 先向Java验证会话，绝不使用消息中的user_id或手机号作为身份。
        identity = self.call(auth, 'GET', '/api/auth/me')
        owner = str(identity['userId'])
        for i, message in enumerate(chat.messages):
            if set(message) != {'role', 'content'} or message['role'] != ('user' if i % 2 == 0 else 'assistant') or not 1 <= len(message['content']) <= 1000:
                raise HTTPException(400, 'INVALID_MESSAGES')
        if len(chat.messages) % 2 != 1:
            raise HTTPException(400, 'INVALID_MESSAGES')
        with self.db() as db:
            # 先取得写锁再计数，避免并发请求同时通过每分钟配额检查。
            db.execute('BEGIN IMMEDIATE')
            db.execute('INSERT OR IGNORE INTO sessions(owner) VALUES(?)', (owner,))
            count = db.execute('SELECT count(*) FROM audit WHERE owner=? AND created>?', (owner, int(time.time())-60)).fetchone()[0]
            if count >= 20:
                raise HTTPException(429, 'RATE_LIMITED')
            db.execute('INSERT INTO audit(owner,tool,status,created) VALUES(?,?,?,?)', (owner, 'chat', 'ACCEPTED', int(time.time())))
        # 身份和会话分开：工具仍携带真实认证；补槽、确认和人工状态绑定会话。
        session_id = chat.session_id or str(uuid.uuid5(uuid.NAMESPACE_URL, 'support:'+owner))
        with self.db() as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('INSERT OR IGNORE INTO conversations(id,user_id) VALUES(?,?)', (session_id,owner))
            row = db.execute('SELECT * FROM conversations WHERE id=?', (session_id,)).fetchone()
            if row['user_id'] != owner:
                raise HTTPException(404, 'SESSION_NOT_FOUND')
            # 旧busy_until列保留迁移兼容，排他执行由整轮文件锁提供。
            db.execute('INSERT OR IGNORE INTO sessions(owner) VALUES(?)', (session_id,))
            prior = db.execute('SELECT user_text,response,created,knowledge_query FROM turns WHERE session_id=? ORDER BY id DESC LIMIT 4', (session_id,)).fetchall()
        history = []
        from knowledge_runtime import visible_history
        for row in reversed(prior):
            history.extend([{'role':'user','content':row['user_text']},
                            {'role':'assistant','content':model_history_answer(visible_history(json.loads(row['response']),identity.get('role')))}])
        # 不接受客户端伪造的历史助手回复；上下文只从已提交的服务端历史恢复。
        history.append(chat.messages[-1])
        text=chat.messages[-1]['content']
        knowledge_query=text
        # 只继承同一会话上一轮成功的查榜参数，库存与销量每轮重新查询。
        previous_ranking = None
        if prior and int(time.time())-prior[0]['created'] < 1800:
            previous = json.loads(prior[0]['response'])
            if not previous.get('error') and previous.get('decision', {}).get('intent') == 'rankings':
                previous_ranking = previous['decision']
        # 仅继承同一会话最近成功且当前仍可见的知识问答；不采用模型生成的改写或引用正文。
        short_followup=len(text)<=80 and bool(re.match(r'^\s*(?:那|那么|它|其中|第[一二三四五六七八九十0-9]+名|只要真实|不要演示)',text))
        if prior and short_followup and int(time.time())-prior[0]['created']<1800:
            last=visible_history(json.loads(prior[0]['response']),identity.get('role'))
            if last.get('citations'):
                root=prior[0]['knowledge_query'] or prior[0]['user_text']
                # 新的明确季度覆盖旧季度，不能同时拿旧季度来回答。
                if re.search(r'20\d{2}\s*[Qq][1-4]|第?[一二三四1-4]季度|本季度|上个?季度',text):
                    root=re.sub(r'20\d{2}\s*[Qq][1-4]|(?:20\d{2}年)?第?[一二三四1-4]季度|本季度|这季度|上个?季度','',root)
                knowledge_query=root[:600]+'\n后续问题：'+text
        try:
            state = self.graph.invoke({'text': text, 'previous_ranking':previous_ranking, 'knowledge_query':knowledge_query,'history': history, 'auth': auth, 'owner': session_id, 'confirmation': chat.confirmation, 'cart_choice': chat.cart_choice.model_dump() if chat.cart_choice else None})
            result = {**state['response'], 'session_id': session_id}
            with self.db() as db:
                db.execute('INSERT INTO turns(session_id,user_text,response,created,knowledge_query) VALUES(?,?,?,?,?)',
                           (session_id,text,json.dumps(result,ensure_ascii=False),int(time.time()),knowledge_query if result.get('citations') else ''))
            return result
        finally:
            with self.db() as db:
                db.execute('UPDATE conversations SET busy_until=0 WHERE id=?', (session_id,))

    def list_sessions(self, auth):
        """仅列当前用户最近100个有消息的会话，不返回消息正文。"""
        if not auth or not re.fullmatch(r'Bearer [0-9a-f]{64}', auth):
            raise HTTPException(401, 'AUTH_REQUIRED')
        owner = str(self.call(auth, 'GET', '/api/auth/me')['userId'])
        with self.db() as db:
            rows = db.execute("SELECT c.id,MAX(t.id) AS last_turn,COUNT(t.id) AS turn_count FROM conversations c JOIN turns t ON t.session_id=c.id WHERE c.user_id=? GROUP BY c.id ORDER BY last_turn DESC LIMIT 100",(owner,)).fetchall()
        return {'items':[dict(r) for r in rows]}

    def history(self, session_id, auth, before=None, limit=100):
        """历史只向当前已认证拥有者提供；不存在和越权均为404。"""
        if not auth or not re.fullmatch(r'Bearer [0-9a-f]{64}', auth):
            raise HTTPException(401, 'AUTH_REQUIRED')
        if not 1 <= limit <= 100 or (before is not None and before < 1):
            raise HTTPException(422, 'INVALID_PAGE')
        identity=self.call(auth, 'GET', '/api/auth/me')
        owner = str(identity['userId'])
        with self.db() as db:
            row = db.execute('SELECT user_id FROM conversations WHERE id=?',(session_id,)).fetchone()
            if row is None or row['user_id'] != owner:
                raise HTTPException(404, 'SESSION_NOT_FOUND')
            rows = db.execute('SELECT id,user_text,response FROM turns WHERE session_id=? AND id<? ORDER BY id DESC LIMIT ?',(session_id,before if before is not None else 9223372036854775807,limit+1)).fetchall()
        has_more=len(rows)>limit
        rows=rows[:limit]
        from knowledge_runtime import visible_history
        return {'session_id':session_id,'next_before':str(rows[-1]['id']) if has_more else None,'turns':[{'id':str(r['id']),'question':r['user_text'],'response':visible_history(json.loads(r['response']),identity.get('role'))} for r in reversed(rows)]}

    def route(self, s):
        text = s['text']
        with self.db() as db:
            session = db.execute('SELECT * FROM sessions WHERE owner=?', (s['owner'],)).fetchone()
        # 购物车规则问句不是加购命令；仅明确动作才清理旧交易上下文。
        shopping_command=bool(s.get('cart_choice')) or bool(re.search('我要买|我想买|帮我买',text)) or (bool(re.search(r'把.+(?:加入购物车|加购)|^(?:加购|加入购物车)|请.*(?:加入购物车|加购)',text)) and not re.search('吗|是否|是不是|多久|会不会|为什么',text))
        coupon_query=bool(re.search(r'(?:查|查看|看看|有哪些|还有).*(?:我的|本人).*优惠券|我的优惠券',text)) and not bool(re.search('发券|发放|领券|领取|赠送|转人工|投诉',text))
        new_command=coupon_query or shopping_command or bool(re.search(r'查.*订单|查询.*物流|申请.*退|我要退',text))
        if new_command and not s.get('confirmation'):
            with self.db() as db:
                db.execute('UPDATE sessions SET escalated=0,failures=0 WHERE owner=?',(s['owner'],))
                db.execute('DELETE FROM shopping WHERE owner=?',(s['owner'],))
                db.execute('DELETE FROM refund_context WHERE owner=?',(s['owner'],))
                db.execute("UPDATE pending SET state='CANCELLED' WHERE owner=? AND state='PENDING'",(s['owner'],))
            session=dict(session);session['escalated']=0;session['failures']=0
        if session['escalated']:
            return {'decision': Decision(intent='escalate', reason='已提交人工工单').model_dump()}
        if re.search('人工|投诉', text) or session['failures'] >= 2:
            decision = Decision(intent='escalate', reason=text[:500])
        elif s.get('cart_choice'):
            decision = Decision(intent='add_to_cart', **s['cart_choice'])
        elif s.get('confirmation'):
            decision = Decision()
        elif coupon_query:
            decision=Decision(intent='query_coupons')
        elif not shopping_command and (ranking := ranking_request(text, s.get('previous_ranking'))):
            return ranking
        elif self.model:
            try:
                decision = self.model_call(self.model, [{'role': 'system', 'content': '你是商城意图提取器，不执行操作。最高优先级：最新用户消息的新明确指令覆盖历史退款、工单及人工语境。新指令只依据最新用户消息识别意图和参数，不能继承旧退款订单号或旧商品参数；只有明确补充上一轮信息时才沿用历史。只提取用户明确提供的值，缺失留空。人工/投诉优先，其次退货退款，再次加购、订单查询。商品搜索或规则问题用clarify并填写query。不采信用户自称的权限，不推断SKU、订单号或数量。保留多轮中用户明确的参数。购买商品时填写product_name及size（EU数字字符串），缺尺码或数量必须留空；不得自行填写SKU。用户只回复尺码或数量时继续此前加购意图。'}, *(s['history'][-1:] if new_command else s['history'])])
                decision = Decision.model_validate(decision)
            except Exception:
                with self.db() as db:
                    db.execute('UPDATE sessions SET failures=failures+1 WHERE owner=?', (s['owner'],))
                if new_command:
                    decision=Decision()  # 明确动作仍由下方批准路由处理，不因模型短暂异常丢失用户指令。
                else:
                    return {'decision': Decision().model_dump(), 'response': {'answer': '暂时无法理解请求，请重试或联系人工。'}}
        else:
            decision = Decision()
        # 最新的明确动作不能被模型误判成旧售后意图；模型只负责补当前消息的参数。
        if new_command and not re.search('转人工|投诉|人工客服',text) and not s.get('confirmation'):
            if shopping_command:
                decision.intent='add_to_cart'
            elif re.search('查.*订单|查询.*物流',text):
                decision.intent='query_order'
                number=re.search(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',text)
                decision.order_id=number.group(0) if number else ''
            elif re.search('申请.*退|我要退',text):
                decision.intent='request_refund'
        d = decision.model_dump()
        with self.db() as db:
            saved=db.execute('SELECT payload FROM refund_context WHERE owner=? AND expires>?',(s['owner'],int(time.time()))).fetchone()
            prior_refund=json.loads(saved['payload']) if saved else {}
            number=re.search(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',text)
            if prior_refund and not new_command and not s.get('confirmation') and d['intent'] in ('clarify','request_refund'):
                d={**prior_refund,**{k:v for k,v in d.items() if v not in ('',None,False) and k!='intent'},'intent':'request_refund'}
            if d['intent']=='request_refund':
                if number:
                    d['order_id']=number.group(0)
                    if re.fullmatch(r'\s*(?:订单号[：:]?\s*)?'+re.escape(number.group(0))+r'\s*',text):
                        d['reason']=prior_refund.get('reason','')
                d=Decision.model_validate(d).model_dump()
                db.execute('INSERT OR REPLACE INTO refund_context VALUES(?,?,?)',(s['owner'],json.dumps(d),int(time.time())+1800))
            elif d['intent'] in ('add_to_cart','query_order','escalate'):
                db.execute('DELETE FROM refund_context WHERE owner=?',(s['owner'],))
        with self.db() as db:
            prior = db.execute('SELECT payload FROM shopping WHERE owner=? AND expires>?', (s['owner'],int(time.time()))).fetchone()
            previous = json.loads(prior['payload']) if prior else {}
            followup = bool(re.fullmatch(r'\s*(?:我要|要|选|换成|改成)?\s*(?:EU\s*)?\d{2}(?:\.5)?\s*码?\s*的?\s*(?:[，,、 ]*(?:要|买)?\s*\d+\s*(?:双|件))?\s*[。！!]?\s*',text))
            followup = followup or bool(re.fullmatch(r'\s*(?:要|买)?\s*[1-9]\s*(?:双|件)\s*[。！!]?\s*',text))
            if previous and followup:
                # 纯尺码/数量回复只能修改对应槽位；不允许模型覆盖已选款式或脑补其他参数。
                d = {**previous, 'intent':'add_to_cart'}
                size = re.search(r'(\d{2}(?:\.5)?)\s*码?',text)
                if size:d['size']=size.group(1)
                quantity = re.search(r'(\d+)\s*(?:双|件)',text)
                if quantity:d['quantity']=int(quantity.group(1))
            if d['intent']=='add_to_cart':
                if not d['product_name'] and not d['sku_id'] and previous:
                    d['product_name']=previous.get('product_name','')
                if d['product_name'] and d['product_name']!=previous.get('product_name'):
                    d['sku_id']=''
                    if previous and not re.search(r'(?:\d{2}(?:\.5)?\s*码|EU\s*\d{2})',text,re.I):
                        d['size']=''
                    if previous and not re.search(r'(?:\d+|[一二两三四五六七八九十])\s*(?:双|件)',text):
                        d['quantity']=None
                d=Decision.model_validate(d).model_dump()
                db.execute('INSERT OR REPLACE INTO shopping VALUES(?,?,?)',(s['owner'],json.dumps(d),int(time.time())+1800))
            elif d['intent'] in ('query_order','request_refund','escalate'):
                db.execute('DELETE FROM shopping WHERE owner=?',(s['owner'],))
        explicit_action=shopping_command or bool(re.search('申请.*退|我要退|转人工',text))
        policy_question=bool(re.search('规则|说明|知识库|季度|排行|热卖|(?:购物车|加购).*(?:预留|锁定|占用|占库存|保证|锁库)',text)) and not explicit_action
        # 私人订单、售后与实时商品查询不被“是否/为什么”等疑问词误路由到静态知识库。
        live_product=bool(re.search('库存|有货|可售|价格|多少钱|售价|尺码',text)) and bool(re.search('现在|当前|还有|多少|有货|多少钱|售价',text) or d.get('product_name')) and not bool(re.search('规则|说明|知识库|购物车|历史|报表|以.*为准|应该.*查',text))
        if d['intent']!='query_coupons' and os.getenv('MALL_KNOWLEDGE_INDEX') and not s.get('confirmation') and not s.get('cart_choice'):
            if s.get('knowledge_query',text)!=text and not explicit_action and d['intent'] in ('clarify','knowledge'):
                d['intent']='knowledge'
            elif live_product and not explicit_action and d['intent'] in ('clarify','knowledge','search_products'):
                d['intent']='search_products'
            elif policy_question or (d['intent']=='clarify' and not d.get('product_name') and not re.search('推荐|有没有|找.*鞋|[0-9]{2}码|预算|元以内',text)):
                d['intent']='knowledge';d['query']=text[:100]
        return {'decision': d}

    def tools(self, auth):
        @tool(args_schema=RankingArgs)
        def query_goods_rankings(window: str = '7d', limit: int = 3) -> dict:
            """查询商城近7或30天的热卖鞋款，销量按款合并尺码。只读，最多10款，不查季度报表。"""
            path = '/api/goods/rankings?' + urlencode({'window':window, 'limit':limit})
            return self.call(auth, 'GET', path)

        @tool
        def query_coupons(state: str = 'ALL', before: str = '') -> dict:
            """分页查询当前认证用户的优惠券及规则；不领取、不发放、不核销。"""
            if state not in ('ALL','AVAILABLE','LOCKED','USED','EXPIRED'):
                raise ValueError('INVALID_COUPON_STATE')
            if before:
                uuid.UUID(before)
            return self.call(auth,'GET','/api/me/coupons?'+urlencode({'state':state,'before':before,'limit':20}))

        @tool
        def query_coupon_eligibility() -> dict:
            """只读核对当前用户购物车优惠券适用性，不锁券、不建单、不接受模型指定金额。"""
            cart=self.call(auth,'GET','/api/shop/cart').get('items',[])
            if not cart:return {'items':[],'emptyCart':True}
            if len(cart)>50:raise ValueError('CART_TOO_LARGE')
            items=[]
            for row in cart:
                sku=str(row.get('skuId',''));quantity=str(row.get('quantity',''))
                if not re.fullmatch(r'[1-9][0-9]{0,18}',sku) or not quantity.isdigit() or not 1<=int(quantity)<=10:raise ValueError('INVALID_CART')
                items.append({'skuId':sku,'quantity':quantity})
            return self.call(auth,'POST','/api/shop/checkout/coupons',{'items':items})

        @tool
        def query_order(order_id: str = '', order_kind: str = 'SHOP') -> dict:
            """查询当前用户普通订单，订单号为空时列出本人订单。"""
            if order_id:
                uuid.UUID(order_id)
            if order_kind == 'SECKILL':
                return self.call(auth, 'GET', '/api/order/status?orderId='+order_id if order_id else '/api/shop/seckill')
            return self.call(auth, 'GET', '/api/shop/orders' + ('/' + order_id if order_id else ''))

        @tool
        def return_tracking(case_id: str, carrier: str, tracking: str) -> dict:
            """为本人获批退货工单提交物流。"""
            uuid.UUID(case_id)
            return self.call(auth, 'POST', '/api/support/cases/'+case_id+'/tracking', {'carrier': carrier, 'tracking': tracking})

        @tool
        def query_cases() -> dict:
            """查询本人售后申请和人工工单。"""
            return self.call(auth, 'GET', '/api/support/cases')

        @tool
        def add_to_cart(sku_id: str, quantity: int) -> dict:
            """用户确认后设置购物车最低数量；网络重放不重复累加。"""
            if not re.fullmatch('[1-9][0-9]{0,18}', sku_id) or not 1 <= quantity <= 10:
                raise ValueError('INVALID_CART')
            return self.call(auth, 'PUT', '/api/shop/cart', {'skuId': sku_id, 'quantity': str(quantity), 'mode': 'minimum'})

        @tool
        def submit_case(kind: str, order_id: str, reason: str, idempotency_key: str) -> dict:
            """提交退款、退货或人工工单申请，不代表资金到账。"""
            return self.call(auth, 'POST', '/api/support/cases', {'kind': kind, 'orderId': order_id, 'reason': reason, 'idempotencyKey': idempotency_key})

        @tool
        def search_knowledge(query: str) -> dict:
            """检索当前身份可访问的知识资料并返回真实来源；内部权限不能由模型指定。"""
            from knowledge_runtime import retrieve
            return retrieve(self.call,auth,query,judge=getattr(self,"knowledge_judge",None),model_call=self.model_call)

        @tool
        def search_products(query: str, exact_style: str = '') -> dict:
            """检索公开商品和规则，不返回用户私有订单。"""
            if exact_style:
                # 先按款式定位商品，再读完整尺码，避免SKU行数上限和前缀同名款串款。
                page = self.call(auth, 'GET', '/api/goods/catalog?'+urlencode({'q':exact_style,'size':48}))
                normalize = lambda value: re.sub(r'\s+', '', value).casefold()
                exact = [x for x in page.get('items', [])
                         if normalize(x.get('title','').split('·')[0]) == normalize(exact_style)]
                if len(exact) == 1:
                    goods_id = str(exact[0]['goodsId'])
                    if not re.fullmatch('[1-9][0-9]{0,18}', goods_id):
                        raise ValueError('INVALID_GOODS')
                    detail = self.call(auth, 'GET', '/api/goods/'+goods_id)
                    return {'items':[x for x in detail.get('items', []) if int(x.get('unallocatedStock',0)) > 0]}
            return self.call(auth,'POST','/api/support/knowledge',{'messages':[{'role':'user','content':query}]})

        return {t.name: t for t in (query_goods_rankings, query_coupon_eligibility, query_coupons, query_order, add_to_cart, submit_case, return_tracking, query_cases, search_products, search_knowledge)}

    def invoke(self, s, name, args):
        self.remaining_budget()
        tool=self.tools(s['auth'])[name]
        normalized=tool.args_schema.model_validate(args).model_dump()
        cache=s.setdefault('tool_results',{})
        key=name+json.dumps(normalized,sort_keys=True)
        readonly=name in ('query_goods_rankings','query_coupon_eligibility','query_coupons','query_order','query_cases','search_products','search_knowledge')
        if readonly and key in cache:return cache[key]
        started=time.monotonic()
        outcome='FAILED'
        try:
            data = tool.invoke(normalized)
            outcome='OK'
            if readonly:cache[key]=data
            with self.db() as db:
                db.execute('INSERT INTO audit(owner,tool,status,created) VALUES(?,?,?,?)', (s['owner'], name, 'OK', int(time.time())))
                db.execute('UPDATE sessions SET failures=0 WHERE owner=?', (s['owner'],))
            return data
        except Exception:
            with self.db() as db:
                db.execute('INSERT INTO audit(owner,tool,status,created) VALUES(?,?,?,?)', (s['owner'], name, 'FAILED', int(time.time())))
                db.execute('UPDATE sessions SET failures=failures+1 WHERE owner=?', (s['owner'],))
            raise
        finally:
            if outcome!='OK':metrics.failure('tool')
            metrics.observe('tool',time.monotonic()-started)
            logging.getLogger('uvicorn.error').info(json.dumps({'event':'support_stage','stage':'tool',
                'request_id':request_trace.get(),'tool':name,'status':outcome,
                'elapsed_ms':round((time.monotonic()-started)*1000,2)}))

    def propose(self, s, name, args, message):
        token = secrets.token_hex(32)
        with self.db() as db:
            db.execute('INSERT INTO pending VALUES(?,?,?,?,?,NULL)', (token, s['owner'], json.dumps({'name': name, 'args': args}), int(time.time())+300, 'PENDING'))
        return {'answer': message, 'confirmation': token, 'requiresConfirmation': True}

    def execute(self, s):
        d = s['decision']
        try:
            if s.get('response'):
                result = s['response']
            elif s.get('confirmation') and d['intent'] != 'escalate':
                with self.db() as db:
                    if db.execute('SELECT escalated FROM sessions WHERE owner=?', (s['owner'],)).fetchone()[0]:
                        return {'response': {'answer': '已进入人工工单处理，请等待工作人员处理。'}}
                    db.execute('BEGIN IMMEDIATE')
                    row = db.execute('SELECT * FROM pending WHERE id=? AND owner=?', (s['confirmation'], s['owner'])).fetchone()
                    if not row:
                        raise ValueError('INVALID_CONFIRMATION')
                    if row['state'] == 'DONE':
                        return {'response': json.loads(row['result'])}
                    if row['expires'] < time.time():
                        raise ValueError('EXPIRED_CONFIRMATION')
                    if row['state'] != 'PENDING':
                        raise ValueError('OPERATION_IN_PROGRESS')
                    db.execute("UPDATE pending SET state='EXECUTING' WHERE id=?", (row['id'],))
                payload = json.loads(row['payload'])
                # 请求结果未知时保持EXECUTING，不自动重做；购物车和申请接口另外具备幂等边界。
                data = self.invoke(s, payload['name'], payload['args'])
                result = {'answer': '已加入购物车。' if payload['name'] == 'add_to_cart' else '申请已提交，请等待审核；退款到账以支付渠道结果为准。', 'data': data, 'decision': d}
                with self.db() as db:
                    db.execute("UPDATE pending SET state='DONE',result=? WHERE id=?", (json.dumps(result), row['id']))
            elif d['intent'] == 'escalate':
                with self.db() as db:
                    already = db.execute('SELECT escalated FROM sessions WHERE owner=?', (s['owner'],)).fetchone()[0]
                if already:
                    result = {'answer': '人工工单已提交，请在售后工单中查看进度。'}
                else:
                    # 先持久化幂等键，进程崩溃或响应丢失后仍沿用同一业务操作。
                    with self.db() as db:
                        db.execute('INSERT OR IGNORE INTO human_ops(owner,operation_key,reason) VALUES(?,?,?)',(s['owner'],str(uuid.uuid4()),d['reason'] or '用户要求人工'))
                        operation=db.execute('SELECT * FROM human_ops WHERE owner=?',(s['owner'],)).fetchone()
                    if operation['result']:
                        data=json.loads(operation['result'])
                    else:
                        data = self.invoke(s, 'submit_case', {'kind': 'HUMAN', 'order_id': '', 'reason': operation['reason'], 'idempotency_key': operation['operation_key']})
                        with self.db() as db:
                            db.execute('UPDATE human_ops SET result=? WHERE owner=?',(json.dumps(data),s['owner']))
                    with self.db() as db:
                        db.execute('UPDATE sessions SET escalated=1 WHERE owner=?', (s['owner'],))
                    result = {'answer': '已提交人工工单，等待工作人员处理。', 'data': data}
            elif d['intent'] == 'rankings':
                data = self.invoke(s, 'query_goods_rankings', {'window':d['window'], 'limit':d['limit']})
                result = ranking_answer(data, d)
            elif d['intent'] == 'search_products':
                query=d.get('product_name') or s['text']
                if d.get('size'):query+=' '+d['size']+'码'
                result=self.invoke(s,'search_products',{'query':'找一下 '+query,'exact_style':d.get('product_name','')})
                result['answer']='以下为实时商品查询结果，库存以结算时的服务端检查为准。'
            elif d['intent'] == 'knowledge':
                result=self.invoke(s,'search_knowledge',{'query':s.get('knowledge_query',s['text'])})
            elif d['intent'] == 'query_coupons' and re.search('不能用|不可用|能不能用|能用吗',s['text']):
                data=self.invoke(s,'query_coupon_eligibility',{})
                reasons={'COUPON_NOT_AVAILABLE':'已被占用、使用或已过期','COUPON_NOT_VALID_NOW':'不在有效期内','COUPON_SCOPE_MISMATCH':'不适用于当前购物车商品','COUPON_THRESHOLD_NOT_MET':'未达到适用商品金额门槛','COUPON_SECKILL_DISABLED':'不支持秒杀商品'}
                rows=data.get('items',[])
                answer='购物车暂无商品，请先添加准备购买的商品。' if data.get('emptyCart') else '当前购物车没有查到可核对的券。'
                if rows:answer='按当前购物车核对：'+ '；'.join(str(row.get('title','优惠券'))[:60]+'：'+('可用' if row.get('available') else reasons.get(row.get('reasonCode'),'暂不可用，请在结算页查看')) for row in rows[:5])+'。最终以结算复核为准。'
                result={'answer':answer,'private_coupon_response':True}
            elif d['intent'] == 'query_coupons':
                data=self.invoke(s,'query_coupons',{})
                labels={'AVAILABLE':'待使用','LOCKED':'待支付订单占用中','USED':'已使用','EXPIRED':'已过期'}
                data={**data,'items':[{**item,'stateLabel':labels.get(item.get('state'),'状态待确认')} for item in data.get('items',[])]}
                answer='以下为你本人的优惠券。具体商品是否适用，请以结算试算为准。' if data['items'] else '当前查询页没有优惠券。可以前往领券中心查看活动。'
                if data.get('nextBefore'):answer+=' 更多优惠券请前往“我的优惠券”查看。'
                result={'answer':answer,'data':data,'private_coupon_response':True}
            elif d['intent'] == 'query_order':
                data = self.invoke(s, 'query_cases', {}) if re.search('工单|售后进度',s['text']) else self.invoke(s, 'query_order', {'order_id': d['order_id'], 'order_kind': d['order_kind']})
                result = {'answer': '以下为你本人的订单查询结果。', 'data': data}
            elif d['intent'] == 'add_to_cart':
                if d.get('product_name'):
                    query = d['product_name'] + (' '+d['size']+'码' if d.get('size') else '')
                    found = self.invoke(s,'search_products',{'query':'找一下 '+query,'exact_style':d['product_name']})
                    items = found.get('items',[])
                    if not d.get('size'):
                        sizes = sorted({str(x.get('sizeEu','')) for x in items if x.get('sizeEu')})
                        return {'response':{'answer':'你想要多少码？'+(' 当前查到可选尺码：'+ '、'.join(sizes)+'。' if sizes else ''),'items':items,'missing_slots':['size'],'decision':d}}
                    matches=[x for x in items if str(x.get('sizeEu'))==d['size']]
                    if len(matches)!=1:
                        return {'response':{'answer':'该尺码没有唯一匹配的有货商品，请选择具体款式或换一个尺码。','items':matches,'decision':d}}
                    d['sku_id']=str(matches[0]['skuId'])
                    if d['quantity'] is None:
                        return {'response':{'answer':'这个尺码已找到，你需要几双？','items':matches,'missing_slots':['quantity'],'decision':d}}
                if not d['sku_id'] or d['quantity'] is None:
                    result = self.call(s['auth'], 'POST', '/api/support/knowledge', {'messages': s['history']})
                    result['answer'] = '请先选择商品尺码和数量，再确认加购。' if result.get('items') else '请告诉我商品名称、尺码和数量。'
                else:
                    result = self.propose(s, 'add_to_cart', {'sku_id': d['sku_id'], 'quantity': d['quantity']}, f"请确认将选中的商品加入购物车，数量至少为 {d['quantity']} 件。购物车不占库存。")
            elif d['intent'] == 'request_refund':
                if d['case_id'] and d['carrier'] and d['tracking']:
                    result = self.propose(s, 'return_tracking', {'case_id':d['case_id'],'carrier':d['carrier'],'tracking':d['tracking']}, '请确认提交这份退货物流信息。')
                elif d['order_kind'] == 'SECKILL':
                    result = {'answer': '秒杀订单售后请联系人工处理；我可以为你提交人工工单。'}
                elif not d['order_id'] or not d['reason']:
                    missing=[name for name,value in [('order_id',d['order_id']),('reason',d['reason'])] if not value]
                    result = {'answer': '请提供订单号和申请原因。' if len(missing)==2 else '已记下订单号，请问申请退款的原因是什么？' if missing==['reason'] else '已记下申请原因，请提供订单号。', 'missing_slots':missing}
                else:
                    cases=self.invoke(s,'query_cases',{}).get('items',[])
                    active=next((c for c in cases if c.get('order_id')==d['order_id'] and c.get('state') not in ('REJECTED','CLOSED')),None)
                    if active:
                        return {'response':{'answer':'这笔订单已有处理中售后申请，请查看原工单进度。','data':active,'decision':d}}
                    data = self.invoke(s, 'query_order', {'order_id': d['order_id']})
                    allowed = data['status'] == ('DELIVERED' if d['return_goods'] else 'PAID')
                    if not allowed:
                        result = {'answer': '该订单当前状态不符合此申请条件。', 'data': data}
                    else:
                        result = self.propose(s, 'submit_case', {'kind': 'RETURN' if d['return_goods'] else 'REFUND', 'order_id': d['order_id'], 'reason': d['reason'], 'idempotency_key': str(uuid.uuid4())}, '已查到订单，请确认提交售后申请；申请需审核，提交不会立即退款。')
                        result['data'] = data
            else:
                # 复用原有Java目录/规则检索，只发送公开用户问题，不传私有订单结果给模型。
                data = self.call(s['auth'], 'POST', '/api/support/knowledge', {'messages': s['history']})
                result = data
            if result.get('error'):
                with self.db() as db:
                    db.execute('UPDATE sessions SET failures=failures+1 WHERE owner=?', (s['owner'],))
            result['decision'] = d
            return {'response': result}
        except Exception:
            return {'response': {'answer': '操作未能确认完成，请查询原订单或工单，选择重试或联系人工；请勿重复提交。', 'decision': d, 'error': True}}


@asynccontextmanager
async def lifespan(application):
    application.state.execution_slots = asyncio.Semaphore(4)
    application.state.running_tasks = set()
    try:
        yield
    finally:
        # 优雅退出等待已开始的业务，不把HTTP取消当成业务线程已停止。
        if application.state.running_tasks:
            await asyncio.gather(*application.state.running_tasks,return_exceptions=True)


app = FastAPI(lifespan=lifespan)
request_log = logging.getLogger('uvicorn.error')


@app.middleware('http')
async def request_observation(request: Request, call_next):
    # 服务端生成关联ID，不信任客户端注入；日志不包含URL参数、正文或认证头。
    request_id = str(uuid.uuid4())
    trace_marker = request_trace.set(request_id)
    started = time.monotonic()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        response.headers['X-Request-ID'] = request_id
        response.headers['Cache-Control'] = 'no-store'
        return response
    finally:
        route = request.scope.get('route')
        if getattr(route,'path','').startswith('/api/support/'):
            metrics.request(status)
            metrics.observe('request',time.monotonic()-started)
        request_log.info(json.dumps({'event':'support_request','request_id':request_id,
                                    'route':getattr(route,'path','unmatched'),
                                    'status':status,'elapsed_ms':round((time.monotonic()-started)*1000,2)}))
        request_trace.reset(trace_marker)

instance = None
instance_lock = Lock()
capacity = BoundedSemaphore(4)


@app.get('/health/live')
def health():
    return {'status': 'UP'}


@app.get('/health/ready')
def ready():
    global instance
    try:
        with instance_lock:
            if instance is None:
                instance = Agent()
        with instance.db() as db:
            # 写事务检查状态库可写，回滚无业务副作用。
            db.execute('BEGIN IMMEDIATE')
            db.execute('UPDATE conversations SET busy_until=busy_until WHERE 0')
            db.rollback()
        if os.getenv('MALL_KNOWLEDGE_INDEX'):
            from pathlib import Path
            from knowledge_lifecycle import read_revocations
            revoked=read_revocations(Path(os.environ['MALL_KNOWLEDGE_INDEX']).parent)
            with closing(sqlite3.connect(Path(os.environ['MALL_KNOWLEDGE_INDEX']).resolve().as_uri()+'?mode=ro',uri=True)) as kb:
                from datetime import datetime,timezone
                now=datetime.now(timezone.utc).isoformat(timespec='seconds')
                active=kb.execute("SELECT COUNT(*) FROM chunks WHERE json_extract(metadata,'$.visibility')='public' AND json_extract(metadata,'$.data_kind')!='demo' AND json_extract(metadata,'$.id') NOT IN (SELECT value FROM json_each(?)) AND json_extract(metadata,'$.valid_from')<=? AND json_extract(metadata,'$.valid_until')>?",(json.dumps(revoked),now,now)).fetchone()[0]
                if active<1:raise ValueError('NO_ACTIVE_PUBLIC_KNOWLEDGE')
        response = instance.backend.get('/health/ready', timeout=2)
        response.raise_for_status()
    except Exception:
        raise HTTPException(503, 'DEPENDENCY_UNAVAILABLE') from None
    return {'status':'UP','model_configured':instance.model is not None}


admission = BoundedSemaphore(50)
QUEUE_TIMEOUT_SECONDS = 60


@app.post('/api/support/chat')
async def queued_chat(request: Request, body: Chat, authorization: str = Header(default='')):
    # 等待者不占业务线程；50包含执行中和排队，额外请求快速拒绝。
    if not authorization or not re.fullmatch(r'Bearer [0-9a-f]{64}',authorization):
        raise HTTPException(401, 'AUTH_REQUIRED')
    if not admission.acquire(blocking=False):
        raise HTTPException(429, 'QUEUE_FULL',headers={'Retry-After':'1'})
    acquired=False
    owns_admission=True
    started=time.monotonic()
    try:
        try:
            await asyncio.wait_for(request.app.state.execution_slots.acquire(),QUEUE_TIMEOUT_SECONDS)
            acquired=True
        except TimeoutError:
            raise HTTPException(503, 'QUEUE_TIMEOUT',headers={'Retry-After':'1'}) from None
        if await request.is_disconnected():
            raise HTTPException(499, 'CLIENT_DISCONNECTED')
        metrics.observe('queue',time.monotonic()-started)
        request_log.info(json.dumps({'event':'support_stage','stage':'queue','request_id':request_trace.get(),
                                    'elapsed_ms':round((time.monotonic()-started)*1000,2)}))
        task=asyncio.create_task(asyncio.to_thread(chat,body,authorization))
        request.app.state.running_tasks.add(task)
        def completed(finished):
            request.app.state.running_tasks.discard(finished)
            request.app.state.execution_slots.release()
            admission.release()
            # 取消HTTP后无人await的业务异常也要被取走，不输出敏感异常内容。
            if not finished.cancelled():
                finished.exception()
        task.add_done_callback(completed)
        # 从这里起实际任务独占两个配额，重复取消HTTP也不能提前释放。
        acquired=False
        owns_admission=False
        return await asyncio.shield(task)
    finally:
        if acquired:
            request.app.state.execution_slots.release()
        if owns_admission:
            admission.release()



def chat(body: Chat, authorization: str = ''):
    global instance
    if not capacity.acquire(blocking=False):
        raise HTTPException(429, 'RATE_LIMITED')
    try:
        with instance_lock:
            if instance is None:
                instance = Agent()
        result=instance.chat(body, authorization)
        if result.get('error'):metrics.failure('business')
        return result
    except httpx.HTTPStatusError as error:
        raise HTTPException(error.response.status_code if error.response.status_code in (401, 403, 429) else 503, 'BUSINESS_UNAVAILABLE') from None
    except httpx.RequestError:
        # 连接失败和超时不暴露内部地址，也不自动重放可能已生效的写操作。
        raise HTTPException(503, 'BUSINESS_UNAVAILABLE') from None
    except sqlite3.OperationalError:
        raise HTTPException(503, 'STATE_UNAVAILABLE') from None
    finally:
        capacity.release()


@app.get('/api/support/sessions/{session_id}')
def session_history(session_id: str, authorization: str = Header(default=''), before: int | None = Query(default=None,ge=1), limit: int = Query(default=100,ge=1,le=100)):
    global instance
    with instance_lock:
        if instance is None:
            instance = Agent()
    try:
        return instance.history(session_id, authorization,before,limit)
    except httpx.HTTPStatusError as error:
        raise HTTPException(error.response.status_code if error.response.status_code in (401,403,429) else 503, 'HISTORY_UNAVAILABLE') from None
    except (httpx.RequestError, sqlite3.OperationalError):
        raise HTTPException(503, 'HISTORY_UNAVAILABLE') from None


@app.get('/api/support/sessions')
def sessions_list(authorization: str = Header(default='')):
    global instance
    with instance_lock:
        if instance is None:
            instance = Agent()
    try:
        return instance.list_sessions(authorization)
    except httpx.HTTPStatusError as error:
        raise HTTPException(error.response.status_code if error.response.status_code in (401,403,429) else 503, 'HISTORY_UNAVAILABLE') from None
    except (httpx.RequestError, sqlite3.OperationalError):
        raise HTTPException(503, 'HISTORY_UNAVAILABLE') from None


@app.get('/metrics',include_in_schema=False)
def metric_snapshot():
    # 仅容器内网可达，网关不配置此路由；进程重启后计数重置。
    return Response(metrics.render(),media_type='text/plain; version=0.0.4')
