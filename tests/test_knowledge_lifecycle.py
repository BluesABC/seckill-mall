"""知识版本原子发布/回退/损坏保护，在Linux真实文件系统测试。"""
import json
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/support'))
from knowledge_lifecycle import publish,activate,digest

def document(source,version,body):
 source.mkdir(exist_ok=True);meta={'id':'policy','title':'账号说明','version':version,'status':'published','visibility':'public','data_kind':'reference','period':''}
 (source/'policy.md').write_text('<!-- '+json.dumps(meta,ensure_ascii=False)+' -->\n## 账号\n'+body,encoding='utf-8')

def test_publish_version_and_rollback(tmp_path):
 source=tmp_path/'source';root=tmp_path/'runtime';document(source,'1','账号由原用户名登录。')
 first=publish(source,root)['active'];document(source,'2','账号长期保存，由原用户名登录。');second=publish(source,root)['active'];assert first!=second
 assert digest(root/'current.sqlite')==second
 activate(root,first);assert digest(root/'current.sqlite')==first

def test_same_version_change_and_bad_release_leave_active(tmp_path):
 source=tmp_path/'source';root=tmp_path/'runtime';document(source,'1','账号长期保存。');first=publish(source,root)['active']
 document(source,'1','悄悄修改政策。')
 with pytest.raises(ValueError):publish(source,root)
 assert digest(root/'current.sqlite')==first
 with pytest.raises(ValueError):activate(root,'../../etc/passwd')
 assert digest(root/'current.sqlite')==first


def test_corrupt_manifest_does_not_activate(tmp_path):
 source=tmp_path/'source';root=tmp_path/'runtime';document(source,'1','账号长期保留。');first=publish(source,root)['active']
 document(source,'2','账号资料保留，登录凭证过期后重新登录。');second=publish(source,root)['active']
 (root/'releases'/(first+'.json')).write_text('{"index_sha256":"wrong"}')
 with pytest.raises(ValueError):activate(root,first)
 assert digest(root/'current.sqlite')==second

def test_concurrent_readers_see_complete_release(tmp_path):
 from concurrent.futures import ThreadPoolExecutor
 from knowledge_lifecycle import engine
 source=tmp_path/'source';root=tmp_path/'runtime';document(source,'1','账号长期保留。');first=publish(source,root)['active']
 document(source,'2','账号资料保留，原用户名可以登录。');second=publish(source,root)['active']
 def read(_):
  for i in range(20):
   hits=engine().search(root/'current.sqlite','账号')
   assert hits and hits[0]['version'] in ('1','2')
 def switch(_):
  for i in range(20):activate(root,first if i%2 else second)
 with ThreadPoolExecutor(5) as pool:list(pool.map(lambda i:switch(i) if i==0 else read(i),range(5)))


def test_emergency_revocation_is_immediate_and_audited(tmp_path):
 from knowledge_lifecycle import set_revocation,read_revocations
 source=tmp_path/'source';root=tmp_path/'runtime';document(source,'1','账号长期保留。');publish(source,root)
 set_revocation(root,'policy','审核发现问题，立即停用')
 assert read_revocations(root)==['policy']
 assert not __import__('knowledge_lifecycle').engine().search(root/'current.sqlite','账号',excluded_document_ids=read_revocations(root))
 assert json.loads((root/'revocations.json').read_text())['events'][-1]['revoked']
 with pytest.raises(Exception):set_revocation(root,'policy','未经评测恢复',False,None)
 assert read_revocations(root)==['policy']


def test_release_gate_rejects_insufficient_quality_and_wrong_artifacts(tmp_path):
 import copy
 import knowledge_lifecycle as lifecycle
 source=tmp_path/'source';root=tmp_path/'runtime';document(source,'1','账号长期保留。');publish(source,root)
 index=root/'current.sqlite'
 report={'model':'fixture-model','summary':{'positive':136,'negative':84,'evidence_recall':1.0,'false_acceptance':0.0,'verification_errors':0},'groups':{'public':{'cases':100,'correct':100}},'artifacts':{'index.sqlite':digest(index),'knowledge_index.py':digest(lifecycle.engine().__file__),'knowledge_runtime.py':digest(Path(lifecycle.__file__).with_name('knowledge_runtime.py'))}}
 assert lifecycle.validate_gate(index,report,model='fixture-model')==report
 for section,key,value in [('summary','positive',99),('summary','evidence_recall',0.94),('summary','false_acceptance',0.03),('summary','verification_errors',3),('artifacts','index.sqlite','wrong'),('artifacts','knowledge_index.py','wrong'),('artifacts','knowledge_runtime.py','wrong')]:
  altered=copy.deepcopy(report);altered[section][key]=value
  with pytest.raises(ValueError):lifecycle.validate_gate(index,altered,model='fixture-model')
 altered=copy.deepcopy(report);altered['groups']['public']['correct']=94
 with pytest.raises(ValueError):lifecycle.validate_gate(index,altered,model='fixture-model')
 with pytest.raises(ValueError):lifecycle.validate_gate(index,report,model='different-model')
