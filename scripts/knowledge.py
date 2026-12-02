"""知识库离线构建及有权限过滤的只读检索；不执行模型或交易操作。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
import unicodedata
from datetime import datetime,timezone

ROOT = Path(__file__).resolve().parents[1]

# 检索词只作查询规范化；不会改变原文中的业务规则或授予访问权限。
SYNONYMS={'登不上':'登录','登录掉了':'登录失效','登陆':'登录','帐户':'账号','账户':'账号','鞋号':'尺码','鞋码':'尺码','锁库存':'预留库存','占用库存':'预留库存','锁定库存':'预留库存','退钱':'退款','付款':'支付','下单':'订单','截至':'截止','存货':'库存','有货':'库存','清单':'购物车','女款':'women'}
STOP={'是否','怎么','如何','什么','哪里','哪个','可以','需要','应该','时候','知道','告诉','一下','一下','是不是','有没有','商城','商品','问题','说明','知识库','检索','请问','查询'}

def normalize(text):
    text=unicodedata.normalize('NFKC',text).lower()
    # 口语政策问法保持与正文相同的检索概念，不能只靠共同的“库存”一词。
    text=text.replace('占库存','预留库存').replace('加购','加入购物车')
    for original,replacement in SYNONYMS.items():text=text.replace(original,replacement)
    return text

def tokens(text):
    """中文双字词避免单个常见字误召回；NFKC兼容PDF部首字形。"""
    text=normalize(text)
    out=re.findall(r'[a-z0-9]+(?:[/-][a-z0-9]+)*',text)
    for run in re.findall(r'[\u4e00-\u9fff]+',text):
        out.extend(run[i:i+2] for i in range(len(run)-1))
    return list(dict.fromkeys(x for x in out if x not in STOP))[:8192]


def split_chunks(text, maximum=1400):
    """按段落分块；Markdown长表逐行分组并重复表头，绝不静默截断表格。"""
    blocks=re.split(r'\n\s*\n',text.strip());chunks=[];current=''
    def emit(value):
        nonlocal current
        if current:chunks.append(current);current=''
        if value:chunks.append(value)
    for block in blocks:
        if len(block)>maximum and block.lstrip().startswith('|'):
            emit('');rows=block.splitlines()
            if len(rows)<3:raise ValueError('INVALID_TABLE')
            header='\n'.join(rows[:2]);group=header
            for row in rows[2:]:
                if len(header)+len(row)+1>maximum:raise ValueError('TABLE_ROW_TOO_LONG')
                if len(group)+len(row)+1>maximum:emit(group);group=header
                group+='\n'+row
            emit(group);continue
        if len(block)>maximum:
            emit('');sentences=re.split(r'(?<=[。！？；.!?])',block)
            group=''
            for sentence in sentences:
                while len(sentence)>maximum:
                    if group:emit(group);group=''
                    emit(sentence[:maximum]);sentence=sentence[maximum-120:]
                if len(group)+len(sentence)>maximum:emit(group);group=''
                group+=sentence
            emit(group);continue
        if current and len(current)+len(block)+2>maximum:emit('')
        current+=('\n\n' if current else '')+block
    emit('')
    return chunks


def build(source, destination):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=destination.parent, suffix='.sqlite')
    os.close(fd)
    seen = set()
    db = None
    try:
        with sqlite3.connect(temporary) as db:
            db.execute('CREATE TABLE chunks(id TEXT PRIMARY KEY, metadata TEXT, section TEXT, body TEXT, source TEXT)')
            db.execute('CREATE VIRTUAL TABLE search USING fts5(id UNINDEXED, terms)')
            for path in sorted(Path(source).rglob('*.md')):
                content = path.read_text(encoding='utf-8')
                first, _, rest = content.partition('\n')
                if not first.startswith('<!-- ') or not first.endswith(' -->'):
                    raise ValueError('Missing metadata: '+path.name)
                meta = json.loads(first[5:-4])
                if meta.get('source_pdf') and meta.get('source_sha256'):meta.setdefault('source_pdf_sha256',meta['source_sha256'])
                meta['source_sha256']=hashlib.sha256(content.encode('utf-8')).hexdigest()
                for field in ('id','title','version','status','visibility','data_kind','period'):
                    if not isinstance(meta.get(field),str):raise ValueError('Invalid '+field)
                if not re.fullmatch('[a-z0-9][a-z0-9_-]{0,99}',meta['id']) or not meta['title'].strip() or len(meta['title'])>200 or not re.fullmatch(r'[0-9]+(?:\.[0-9]+){0,2}',meta['version']):raise ValueError('Invalid document identity/version')
                if meta['status'] not in ('published','draft','disabled'):raise ValueError('Invalid status')
                if meta['visibility'] not in ('public','internal') or meta['data_kind'] not in ('reference','demo','real'):raise ValueError('Invalid classification')
                for field,default in [('valid_from','0001-01-01T00:00:00+00:00'),('valid_until','9999-12-31T23:59:59+00:00')]:
                    value=datetime.fromisoformat(meta.get(field,default))
                    if value.tzinfo is None:raise ValueError('Document validity requires timezone')
                    meta[field]=value.astimezone(timezone.utc).isoformat(timespec='seconds')
                if meta['valid_from']>=meta['valid_until']:raise ValueError('Invalid validity interval')
                if meta['status'] != 'published':continue
                if meta['id'] in seen:raise ValueError('Duplicate published document ID')
                seen.add(meta['id'])
                for index, part in enumerate(re.split(r'(?m)^## ',rest)):
                    if not part.strip() or len(part.strip().splitlines())<2:continue
                    section = part.splitlines()[0].lstrip('# ').strip()
                    content_text=unicodedata.normalize('NFKC',part.strip())
                    for chunk_number,piece in enumerate(split_chunks(content_text)):
                        body=('【演示数据，非实际业绩】\n' if meta['data_kind']=='demo' else '')+piece
                        key=meta['id']+':'+str(index)+':'+str(chunk_number)
                        db.execute('INSERT INTO chunks VALUES(?,?,?,?,?)',(key,json.dumps(meta,ensure_ascii=False),section,body,path.relative_to(source).as_posix()))
                        db.execute('INSERT INTO search VALUES(?,?)',(key,' '.join(tokens(meta['title']+' '+section+' '+body))))
            count=db.execute('SELECT COUNT(*) FROM chunks').fetchone()[0]
        db.close()
        os.replace(temporary,destination)
        return {'documents':len(seen),'chunks':count,'sha256':hashlib.sha256(destination.read_bytes()).hexdigest()}
    finally:
        if db is not None: db.close()
        if os.path.exists(temporary):os.unlink(temporary)

def search(index, query, *, internal=False, include_demo=False, period='', limit=5, at=None, candidate_mode=False, excluded_document_ids=()):
    """internal只允许由可信服务端角色映射，禁止直接接受用户/模型声称的管理员身份。"""
    if len(excluded_document_ids)>1000 or any(not isinstance(x,str) for x in excluded_document_ids):raise ValueError('INVALID_REVOCATIONS')
    now=(at or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat(timespec='seconds')
    terms=tokens(query)[:128]
    if not terms:return []
    if not 1<=limit<=20:raise ValueError('Invalid limit')
    expression=' OR '.join('"'+x.replace('"','""')+'"' for x in terms)
    uri=Path(index).resolve().as_uri()+'?mode=ro'
    with sqlite3.connect(uri,uri=True) as db:
        rows=db.execute('''SELECT c.id,c.metadata,c.section,c.body,c.source,bm25(search)
            FROM search JOIN chunks c ON c.id=search.id WHERE search MATCH ?
            AND (? OR json_extract(c.metadata,'$.visibility')='public')
            AND (? OR json_extract(c.metadata,'$.data_kind')!='demo')
            AND (?='' OR json_extract(c.metadata,'$.period')=?)
            AND json_extract(c.metadata,'$.id') NOT IN (SELECT value FROM json_each(?))
            AND json_extract(c.metadata,'$.valid_from')<=? AND json_extract(c.metadata,'$.valid_until')>?
            ORDER BY bm25(search),c.id LIMIT ?''', (expression,int(internal),int(include_demo),period,period,json.dumps(list(excluded_document_ids)),now,now,max(50,limit*10))).fetchall()
    candidates=[]
    for row in rows:
        meta=json.loads(row[1])
        # 内部销售请求不使用公开账号/支付文档作替代依据。
        if re.search('季度|销售额|销售量|净销量|销量|排行|热卖|业绩|销售情况|内部.*销售|销售.*内部',query) and not meta.get('period') and not re.search('推断|证明|状态|判断',query):continue
        overlap=set(terms)&set(tokens(meta['title']+' '+row[2]+' '+row[3]))
        coverage=len(overlap)/len(terms)
        if len(overlap)<(1 if candidate_mode else min(2,len(terms))) or coverage<(0.05 if candidate_mode else 0.2):continue
        candidates.append({'chunk_id':row[0],**meta,'section':row[2],'text':row[3],'source':row[4],'score':row[5],'coverage':coverage})
    candidates.sort(key=lambda x:(-x['coverage'],x['score'],x['chunk_id']))
    return candidates[:limit]

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['build','search'])
    parser.add_argument('--source',type=Path,default=ROOT/'knowledge')
    parser.add_argument('--index',type=Path,default=ROOT/'build/knowledge/current.sqlite')
    parser.add_argument('--query',default='')
    parser.add_argument('--internal',action='store_true')
    parser.add_argument('--include-demo',action='store_true')
    parser.add_argument('--period',default='')
    args=parser.parse_args()
    result=build(args.source,args.index) if args.action=='build' else search(args.index,args.query,internal=args.internal,include_demo=args.include_demo,period=args.period)
    print(json.dumps(result,ensure_ascii=False,indent=2))
