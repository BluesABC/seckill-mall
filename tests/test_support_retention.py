"""30天界限及执行中幂等状态保留，真实SQLite小夹具。"""
import importlib.util
import sqlite3
from pathlib import Path
spec=importlib.util.spec_from_file_location('retention',Path(__file__).parents[1]/'scripts/support-retention.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def test_retention_boundary_and_pending_preservation(tmp_path):
    import sys
    sys.path.insert(0,str(Path(__file__).parents[1]/'src/support'))
    from maintenance import prune
    now=2000000000;before=module.cutoff(now)
    path=tmp_path/'state.db'
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE turns(id INTEGER PRIMARY KEY,created INTEGER)')
        db.execute('CREATE TABLE pending(state TEXT)')
        db.execute("INSERT INTO pending VALUES('EXECUTING')")
        db.executemany('INSERT INTO turns(created) VALUES(?)',[(before-1,),(before,),(before+1,)])
    assert prune(path,before,1000)==1
    with sqlite3.connect(path) as db:
        assert db.execute('SELECT count(*) FROM turns').fetchone()[0]==2
        assert db.execute('SELECT state FROM pending').fetchone()[0]=='EXECUTING'
