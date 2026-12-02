"""语义证据必须逐字出自授权候选，不允许模型捏造引用。"""
import importlib.util
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/support'))
from knowledge_runtime import verify_evidence


def test_verification_errors_have_bounded_private_categories():
 import httpx
 from knowledge_runtime import verification_failure_reason
 from observability import Metrics
 cases=[(TimeoutError('secret'),'timeout'),(httpx.ReadTimeout('secret'),'timeout'),(ValueError('secret'),'invalid_evidence'),(httpx.ConnectError('secret'),'provider_error'),(RuntimeError('secret'),'unexpected')]
 metrics=Metrics()
 for error,expected in cases:
  assert verification_failure_reason(error)==expected
  metrics.verification_failure(expected)
 assert 'secret' not in metrics.render()
 with pytest.raises(ValueError):metrics.verification_failure('unbounded-user-input')

def test_verified_quote_is_exact_subset():
 hits=[{'chunk_id':'doc:1','text':'购物车不预留库存。','section':'购物车'}]
 result=verify_evidence('购物车锁库存吗',hits,None,lambda *_:{'answerability':'evidence_found','evidence':[{'chunk_id':'doc:1','quote':'不预留库存。'}]})
 assert result[0]['text']=='购物车不预留库存。'

@pytest.mark.parametrize('chunk,quote',[('secret:1','原文'),('doc:1','七天无理由退款')])
def test_invented_quote_and_outside_candidate_are_rejected(chunk,quote):
 with pytest.raises(ValueError):verify_evidence('问题',[{'chunk_id':'doc:1','text':'原文','section':'说明'}],None,lambda *_:{'answerability':'evidence_found','evidence':[{'chunk_id':chunk,'quote':quote}]})

def test_no_evidence_is_not_answer():
 assert not verify_evidence('资料没有的信息',[{'chunk_id':'doc:1','text':'原文','section':'说明'}],None,lambda *_:{'answerability':'evidence_found','evidence':[]})


def test_explicit_period_never_silently_uses_previous_quarter():
 from datetime import datetime
 from zoneinfo import ZoneInfo
 from knowledge_runtime import resolve_period
 now=datetime(2026,11,25,tzinfo=ZoneInfo('Asia/Shanghai'))
 assert resolve_period('2025年第三季度演示销售',now)==('2025Q3',False)
 assert resolve_period('今年销售额',now)==('',True)
 assert resolve_period('2026Q5销售排行',now)==('',True)
 assert resolve_period('上个季度的销量',now)==('2026Q3',False)
 assert resolve_period('本季度销量',now)==('2026Q4',False)
 assert resolve_period('历史销售额能证明订单状态吗',now)==('',False)


def test_pdf_whitespace_is_mapped_back_to_original():
 hits=[{'chunk_id':'pdf:1','text':'AERO/01\n1140 双','section':'PDF第2页'}]
 result=verify_evidence('净销量',hits,None,lambda *_:{'answerability':'evidence_found','evidence':[{'chunk_id':'pdf:1','quote':'AERO/01 1140 双'}]})
 assert result[0]['text']=='AERO/01\n1140 双'
 with pytest.raises(ValueError):verify_evidence('净销量',hits,None,lambda *_:{'answerability':'evidence_found','evidence':[{'chunk_id':'pdf:1','quote':'AERO/011140 双'}]})


def test_negation_and_numeric_boundaries_are_preserved():
 hits=[{'chunk_id':'doc:1','text':'商品不可以退款，价格为1140元。','section':'说明'}]
 result=verify_evidence('是否可以退款',hits,None,lambda *_:{'answerability':'evidence_found','evidence':[{'chunk_id':'doc:1','quote':'可以退款'}]})
 assert '不可以退款' in result[0]['text']
 for value in ('140元','1.140元'):
  with pytest.raises(ValueError):verify_evidence('价格',hits,None,lambda *_:{'answerability':'evidence_found','evidence':[{'chunk_id':'doc:1','quote':value}]})


def test_history_rechecks_role_revocation_and_validity(tmp_path,monkeypatch):
 from knowledge_runtime import visible_history
 from knowledge_lifecycle import set_revocation
 monkeypatch.setenv('MALL_KNOWLEDGE_INDEX',str(tmp_path/'current.sqlite'))
 internal={'answer':'内部数字','citations':[{'id':'sales','visibility':'internal','data_kind':'demo'}]}
 assert visible_history(internal,'ADMIN')==internal
 assert not visible_history(internal,'USER')['citations']
 public={'answer':'公开正文','citations':[{'id':'help','visibility':'public','data_kind':'reference'}]}
 assert visible_history(public,'USER')==public
 set_revocation(tmp_path,'help','撤回测试')
 assert not visible_history(public,'ADMIN')['citations']
 expired={'answer':'过期正文','citations':[{'id':'old','valid_until':'2020-01-01T00:00:00+00:00'}]}
 assert not visible_history(expired,'ADMIN')['citations']
 (tmp_path/'revocations.json').write_text('invalid')
 assert not visible_history(internal,'ADMIN')['citations']
