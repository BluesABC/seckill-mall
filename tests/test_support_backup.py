"""自动备份发布拒绝坏库/覆盖，真实SQLite且不接触生产库。"""
import importlib.util
import sqlite3
from pathlib import Path
import pytest
spec=importlib.util.spec_from_file_location('backup',Path(__file__).parents[1]/'scripts/support-backup.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def test_backup_publisher_rejects_corruption_and_overwrite(tmp_path):
    source,target=tmp_path/'source',tmp_path/'backup'
    source.write_bytes(b'bad database')
    with pytest.raises(Exception):module.verify_and_publish(source,target)
    assert not target.exists()
    source.unlink()
    with sqlite3.connect(source) as db:db.execute('CREATE TABLE conversations(id TEXT)')
    assert len(module.verify_and_publish(source,target))==64
    with pytest.raises(FileExistsError):module.verify_and_publish(source,target)


def test_knowledge_backup_can_restore_readable_release(tmp_path):
 import sys
 sys.path.insert(0,str(Path(__file__).parents[1]/'src/support'))
 from knowledge_lifecycle import engine,install
 source=tmp_path/'source';source.mkdir()
 text=(Path(__file__).parents[1]/'knowledge/public/shopping.md').read_text(encoding='utf-8')
 (source/'policy.md').write_text(text,encoding='utf-8')
 index=tmp_path/'current.sqlite';engine().build(source,index)
 target=tmp_path/'snapshot.sqlite';checksum=module.verify_and_publish(index,target,'chunks')
 restored=tmp_path/'restored';assert install(target,restored)['active']==checksum
 assert engine().search(restored/'current.sqlite','账号')


def test_restore_preserves_revocations_before_activation(tmp_path,monkeypatch):
 import json,sys
 sys.path.insert(0,str(Path(__file__).parents[1]/'src/support'))
 import knowledge_lifecycle as lifecycle
 spec=importlib.util.spec_from_file_location('restore_kb',Path(__file__).parents[1]/'scripts/restore-knowledge-backup.py');restore=importlib.util.module_from_spec(spec);spec.loader.exec_module(restore)
 source=tmp_path/'source';source.mkdir();(source/'policy.md').write_text((Path(__file__).parents[1]/'knowledge/public/shopping.md').read_text(encoding='utf-8'),encoding='utf-8')
 index=tmp_path/'backup.sqlite';lifecycle.engine().build(source,index)
 monkeypatch.setenv('MALL_SUPPORT_MODEL','fixture')
 report={'model':'fixture','label_origin':'unit fixture','summary':{'positive':100,'negative':50,'evidence_recall':1,'false_acceptance':0,'verification_errors':0},'groups':{},'artifacts':{'index.sqlite':lifecycle.digest(index),'knowledge_index.py':lifecycle.digest(lifecycle.engine().__file__),'knowledge_runtime.py':lifecycle.digest(Path(lifecycle.__file__).with_name('knowledge_runtime.py'))}}
 manifest=tmp_path/'manifest.json';manifest.write_text(json.dumps({'index_sha256':lifecycle.digest(index),'evaluation':report,'backup_revocations':{'revoked':['shopping-help'],'events':[]}}))
 destination=tmp_path/'restored';restore.restore(index,manifest,destination)
 assert lifecycle.read_revocations(destination)==['shopping-help']
 assert not lifecycle.engine().search(destination/'current.sqlite','账号',excluded_document_ids=lifecycle.read_revocations(destination))
 with pytest.raises(ValueError):restore.restore(index,manifest,destination)
