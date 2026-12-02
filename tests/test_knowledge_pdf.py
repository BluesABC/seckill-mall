"""从最终PDF实际提取并独立检索，不读取原始Markdown正文。"""
import importlib.util
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[1]
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
kb=module('pdf_kb',ROOT/'scripts/knowledge.py')
pdf=module('pdf_import',ROOT/'scripts/import-knowledge-pdf.py')

def test_pdf_roundtrip_and_permissions(tmp_path):
 source=tmp_path/'extracted';result=pdf.convert(ROOT/'output/pdf/sales-2026-Q3-demo.pdf',source/'sales.md')
 assert result['pages']==3
 index=tmp_path/'pdf-only.sqlite';built=kb.build(source,index);assert built['documents']==1
 for query,expected in [('季度销售总览','2,182,150'),('商品排行热卖净销量','1140'),('商品金额明细净销售额','910860')]:
  hits=kb.search(index,query,internal=True,include_demo=True,period='2026Q3')
  assert any(expected in x['text'] for x in hits),hits
  assert all(x['source_pdf_sha256']==result['sha256'] for x in hits)
  assert all(x['source_pdf']=='sales-2026-Q3-demo.pdf' and 'PDF第' in x['section'] for x in hits)
 assert not kb.search(index,'销售排行',internal=True)
 assert not kb.search(index,'销售排行',include_demo=True)
