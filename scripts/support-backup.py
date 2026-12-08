#!/usr/bin/env python3
"""每日客服本地一致性快照，原子发布，不自动删除历史备份；不输出正文。"""
import argparse
from contextlib import closing
import datetime
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import uuid


def verify_and_publish(temporary,destination,required_table="conversations"):
    if required_table not in ("conversations","chunks"):raise ValueError("INVALID_BACKUP_SCHEMA")
    os.chmod(temporary,0o600)
    with closing(sqlite3.connect(temporary.resolve().as_uri()+'?mode=ro',uri=True)) as db:
        if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise RuntimeError('BACKUP_INVALID')
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(required_table,)).fetchone():raise RuntimeError('BACKUP_SCHEMA_INVALID')
    with temporary.open('r+b') as f:
        os.fsync(f.fileno())
        digest=hashlib.file_digest(f,'sha256').hexdigest()
    os.link(temporary,destination)
    return digest


if __name__=='__main__':
    from support_job_status import record
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory',type=Path,required=True)
    parser.add_argument('--container',default='seckill-mall-cloud-support-1',help='Source support container; defaults to existing cloud job target')
    parser.add_argument('--status-directory',type=Path,default=Path('/var/lib/seckill-mall-support-health'))
    args=parser.parse_args()
    directory=args.directory.resolve();directory.mkdir(mode=0o700,parents=True,exist_ok=True);os.chmod(directory,0o700)
    name='support-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8]+'.sqlite'
    destination=directory/name
    code="import tempfile,pathlib,shutil,sys; from maintenance import backup; d=tempfile.TemporaryDirectory(); p=pathlib.Path(d.name)/'snapshot.sqlite'; backup('/data/support.sqlite',p); f=p.open('rb'); shutil.copyfileobj(f,sys.stdout.buffer); f.close(); d.cleanup()"
    fd,path=tempfile.mkstemp(prefix='.backup-',dir=directory);temporary=Path(path)
    stage='STATE_SNAPSHOT'
    try:
        with os.fdopen(fd,'wb') as stream:
            result=subprocess.run(['docker','exec',args.container,'python','-c',code],stdout=stream,stderr=subprocess.PIPE)
        if result.returncode:raise RuntimeError('BACKUP_SOURCE_UNAVAILABLE')
        digest=verify_and_publish(temporary,destination)
        stage='KNOWLEDGE_SNAPSHOT'
        knowledge_destination=directory/('knowledge-'+name.removeprefix('support-'))
        knowledge_code="import os,pathlib,shutil,sys; from knowledge_lifecycle import validate; p=pathlib.Path(os.environ['MALL_KNOWLEDGE_INDEX']).resolve(); validate(p); f=p.open('rb'); shutil.copyfileobj(f,sys.stdout.buffer); f.close()"
        temporary.unlink()
        with temporary.open('xb') as stream:
            result=subprocess.run(['docker','exec',args.container,'python','-c',knowledge_code],stdout=stream,stderr=subprocess.PIPE)
        if result.returncode:raise RuntimeError('KNOWLEDGE_BACKUP_SOURCE_UNAVAILABLE')
        knowledge_digest=verify_and_publish(temporary,knowledge_destination,'chunks')
        stage='KNOWLEDGE_MANIFEST'
        manifest_code="import os,pathlib,sys,json; from knowledge_lifecycle import read_revocations,release_lock; root=pathlib.Path(os.environ['MALL_KNOWLEDGE_INDEX']).parent; lock=release_lock(root); lock.__enter__(); data=json.loads((root/'releases'/'"+knowledge_digest+".json').read_text()); data['backup_revocations']={'revoked':read_revocations(root),'events':[]}; print(json.dumps(data)); lock.__exit__(None,None,None)"
        manifest=subprocess.run(['docker','exec',args.container,'python','-c',manifest_code],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        if manifest.returncode or json.loads(manifest.stdout)['index_sha256']!=knowledge_digest:raise RuntimeError('KNOWLEDGE_BACKUP_MANIFEST_INVALID')
        temporary.unlink()
        with temporary.open('xb') as stream:stream.write(manifest.stdout);stream.flush();os.fsync(stream.fileno())
        os.chmod(temporary,0o600);os.link(temporary,knowledge_destination.with_suffix('.manifest.json'))

        stage='DIRECTORY_SYNC'
        fd=os.open(directory,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
        stage='STATUS_RECORD'
        record('backup',True,directory=args.status_directory)
        print(json.dumps({'event':'support_backup','status':'OK','file':name,'sha256':digest,'bytes':destination.stat().st_size,'auto_delete':False,'knowledge_file':knowledge_destination.name,'knowledge_sha256':knowledge_digest}))
    except Exception as error:
        try:record('backup',False,directory=args.status_directory)
        except Exception:pass
        print(json.dumps({'event':'support_backup','status':'FAILED','stage':stage,'errorType':type(error).__name__,'errno':getattr(error,'errno',None)}));raise SystemExit(1)
    finally:temporary.unlink(missing_ok=True)
