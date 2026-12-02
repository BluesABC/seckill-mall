"""客服状态运维：一致性快照及有界历史清理；不重置待确认/未知写操作。"""
from contextlib import closing
import argparse
import os
import sqlite3
import tempfile
from pathlib import Path


def backup(source, destination):
    """备份到新文件，拒绝覆盖；SQLite backup API保证并发写时的快照一致性。"""
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if source == destination:
        raise ValueError('source equals destination')
    if destination.exists():
        raise FileExistsError(destination)
    # 同目录临时文件，校验/刷盘成功才原子发布，避免外部备份器捡到半成品。
    fd, temporary = tempfile.mkstemp(prefix='.support-backup-', dir=destination.parent)
    os.close(fd)
    try:
        with closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(temporary)) as dst:
            src.backup(dst)
            dst.execute("UPDATE pending SET state='CANCELLED' WHERE state='PENDING'")
            dst.commit()
            if dst.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                raise RuntimeError('backup integrity failed')
        with open(temporary, 'r+b') as snapshot:
            os.fsync(snapshot.fileno())
        # 硬链接发布拒绝覆盖并发创建的目标；不使用可能覆盖旧文件的replace。
        os.link(temporary, destination)
        if os.name == 'posix':
            directory_fd = os.open(destination.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
    finally:
        Path(temporary).unlink(missing_ok=True)



def prune(path, before, batch=1000):
    """只清除到期消息正文；幂等/确认/业务审计记录保留，避免恢复时重复写。"""
    if not 1 <= batch <= 10000:
        raise ValueError('batch must be 1..10000')
    with closing(sqlite3.connect(Path(path).resolve().as_uri()+'?mode=rw',uri=True)) as db:
        cursor=db.execute('DELETE FROM turns WHERE id IN (SELECT id FROM turns WHERE created<? ORDER BY created LIMIT ?)',(before,batch))
        db.commit()
        return cursor.rowcount


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation',choices=['backup','prune'])
    parser.add_argument('--state',required=True)
    parser.add_argument('--destination')
    parser.add_argument('--before',type=int,help='明确指定Unix秒截止时间；小于此时间的消息被删除')
    parser.add_argument('--batch',type=int,default=1000)
    args=parser.parse_args()
    if args.operation=='backup':
        if not args.destination:parser.error('--destination required')
        backup(args.state,args.destination)
        print('backup integrity: ok')
    else:
        if args.before is None:parser.error('--before required')
        print('deleted turns:',prune(args.state,args.before,args.batch))

