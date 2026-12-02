"""真实SQLite备份与恢复测试，业务HTTP仍为替身。"""
import sqlite3
import pytest
from maintenance import backup,prune
from test_agent import setup,TOKEN,chat


def test_backup_restore_and_bounded_prune(setup,tmp_path):
    make,_=setup
    a=make()
    proposed=chat(make(intent='add_to_cart',sku_id='12',quantity=2))
    sid=proposed['session_id']
    assert not chat(a,confirmation=proposed['confirmation']).get('error')
    target=tmp_path/'backup.sqlite'
    backup(a.path,target)
    with pytest.raises(FileExistsError):backup(a.path,target)
    restored=make()
    restored.path=str(target)
    assert restored.history(sid,TOKEN)['turns']
    assert not chat(restored,confirmation=proposed['confirmation']).get('error')
    with sqlite3.connect(target) as db:
        db.execute('UPDATE turns SET created=1')
    assert prune(target,2,1)==1
    # 清理消息不能删除已执行确认的幂等结果。
    assert not chat(restored,confirmation=proposed['confirmation']).get('error')
