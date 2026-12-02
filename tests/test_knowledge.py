"""真实SQLite FTS5构建/中文查询/权限/原子发布回归。"""
import importlib.util
from pathlib import Path
import pytest
spec=importlib.util.spec_from_file_location('kb',Path(__file__).resolve().parents[1]/'scripts/knowledge.py')
kb=importlib.util.module_from_spec(spec);spec.loader.exec_module(kb)
ROOT=Path(__file__).resolve().parents[1]

@pytest.fixture
def index(tmp_path):
 p=tmp_path/'knowledge.sqlite';kb.build(ROOT/'knowledge',p);return p

def test_public_chinese_and_citation(index):
 hits=kb.search(index,'账号过期重新注册')
 assert hits and all(x['visibility']=='public' for x in hits)
 assert any('原用户名' in x['text'] for x in hits)
 assert all(x['source'] and x['version'] and x['section'] for x in hits)

def test_demo_and_internal_separation(index):
 assert not kb.search(index,'上季度销售排行',period='2026Q3')
 assert not kb.search(index,'上季度销售排行',internal=True,period='2026Q3')
 assert not kb.search(index,'上季度销售排行',include_demo=True,period='2026Q3')
 hits=kb.search(index,'商品销量排行热卖',internal=True,include_demo=True,period='2026Q3')
 assert hits and all('演示数据' in x['text'] for x in hits)
 assert any('910860' in x['text'] for x in hits)

def test_failed_rebuild_keeps_previous(index,tmp_path):
 previous=index.read_bytes();source=tmp_path/'bad';source.mkdir();(source/'bad.md').write_text('缺少元数据',encoding='utf-8')
 with pytest.raises(ValueError):kb.build(source,index)
 assert index.read_bytes()==previous

def test_literal_query_not_sql_or_fts_injection(index):
 assert isinstance(kb.search(index,'" OR * DROP TABLE chunks; --'),list)
 assert kb.search(index,'账号')

def test_read_only_missing_index_does_not_create(tmp_path):
 missing=tmp_path/'missing.sqlite'
 with pytest.raises(Exception):kb.search(missing,'账号')
 assert not missing.exists()


def test_common_char_does_not_return_unrelated_policy(index):
 assert not kb.search(index,'鞋子有终身保修吗')
 assert not kb.search(index,'商城积分如何兑换现金')

def test_pdf_compatibility_normalization():
 assert kb.tokens('⽀付⾦额')==kb.tokens('支付金额')

def test_validity_filter(tmp_path):
 import json
 from datetime import datetime,timezone
 source=tmp_path/'source';source.mkdir()
 meta={'id':'future','title':'未来账号规则','version':'1','status':'published','visibility':'public','data_kind':'reference','period':'','valid_from':'2030-01-01T00:00:00+08:00','valid_until':'2031-01-01T00:00:00+08:00'}
 (source/'future.md').write_text('<!-- '+json.dumps(meta,ensure_ascii=False)+' -->\n## 账号规则\n账号注册规则由此资料说明。',encoding='utf-8')
 index=tmp_path/'index.sqlite';kb.build(source,index)
 assert not kb.search(index,'账号注册规则',at=datetime(2029,1,1,tzinfo=timezone.utc))
 assert kb.search(index,'账号注册规则',at=datetime(2030,6,1,tzinfo=timezone.utc))
 assert not kb.search(index,'账号注册规则',at=datetime(2032,1,1,tzinfo=timezone.utc))


def test_bounded_chunks_preserve_long_table_headers():
 header='| 商品 | 净销量 |\n| --- | --- |'
 table=header+'\n'+'\n'.join(f'| 鞋款{i} | {i} |' for i in range(100))
 chunks=kb.split_chunks(table,maximum=200)
 assert len(chunks)>1 and all(x.startswith(header) and len(x)<=200 for x in chunks)
 assert sum(x.count('| 鞋款') for x in chunks)==100

def test_long_paragraph_not_silently_truncated():
 text='这是一条很长的知识规则。'*500
 chunks=kb.split_chunks(text)
 assert all(len(x)<=1400 for x in chunks)
 assert ''.join(chunks)==text


def test_draft_revision_does_not_override_published(tmp_path):
 import json
 source=tmp_path/'source';source.mkdir()
 base={'id':'policy','title':'账号说明','version':'1','status':'published','visibility':'public','data_kind':'reference','period':''}
 for name,meta,body in [('approved',base,'账号使用原用户名登录。'),('draft',{**base,'version':'2','status':'draft'},'账号规则未审核草稿不可引用。')]:
  (source/(name+'.md')).write_text('<!-- '+json.dumps(meta,ensure_ascii=False)+' -->\n## 账号\n'+body,encoding='utf-8')
 index=tmp_path/'index.sqlite';kb.build(source,index)
 hits=kb.search(index,'账号');assert hits and all(x['version']=='1' for x in hits)
