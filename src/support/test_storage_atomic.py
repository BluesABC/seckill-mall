"""标准库测试：备份原子发布及失败清理；不依赖模型或业务服务。"""
from contextlib import closing
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from maintenance import backup


class AtomicBackupTest(unittest.TestCase):
    def test_snapshot_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as root:
            source,target=Path(root)/'source.db',Path(root)/'backup.db'
            with closing(sqlite3.connect(source)) as db:
                db.execute('CREATE TABLE pending(state TEXT)')
                db.execute("INSERT INTO pending VALUES('PENDING')")
                db.commit()
            backup(source,target)
            with closing(sqlite3.connect(target)) as db:
                self.assertEqual(db.execute('SELECT state FROM pending').fetchone()[0],'CANCELLED')
            before=target.read_bytes()
            with self.assertRaises(FileExistsError):backup(source,target)
            self.assertEqual(target.read_bytes(),before)
            self.assertEqual(list(Path(root).glob('.support-backup-*')),[])

    def test_publish_failure_leaves_no_partial_destination(self):
        with tempfile.TemporaryDirectory() as root:
            source,target=Path(root)/'source.db',Path(root)/'backup.db'
            with closing(sqlite3.connect(source)) as db:db.execute('CREATE TABLE pending(state TEXT)')
            with patch('maintenance.os.link',side_effect=OSError('injected publish failure')):
                with self.assertRaises(OSError):backup(source,target)
            self.assertFalse(target.exists())
            self.assertEqual(list(Path(root).glob('.support-backup-*')),[])


if __name__=='__main__':unittest.main()
