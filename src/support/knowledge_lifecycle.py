"""知识索引版本发布与回退。只供受控运维CLI使用，不开放用户上传接口。"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import tempfile
from contextlib import closing,contextmanager
import fcntl


def engine():
    try:import knowledge_index;return knowledge_index
    except ModuleNotFoundError:
        spec=importlib.util.spec_from_file_location('knowledge_index',Path(__file__).resolve().parents[2]/'scripts/knowledge.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def digest(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def sync_directory(path):
    descriptor=os.open(path,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(descriptor)
    finally:os.close(descriptor)

def atomic_manifest(path,data):
    descriptor,name=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(descriptor,'wb') as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
        os.chmod(name,0o600);os.replace(name,path);sync_directory(path.parent)
    finally:
        if os.path.exists(name):os.unlink(name)


def validate(index):
    with closing(sqlite3.connect(Path(index).resolve().as_uri()+'?mode=ro',uri=True)) as db:
        if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('INDEX_INTEGRITY_FAILED')
        if db.execute('SELECT COUNT(*) FROM chunks').fetchone()[0]<1:raise ValueError('EMPTY_INDEX')
        db.execute('SELECT COUNT(*) FROM search').fetchone()
        for row in db.execute('SELECT metadata FROM chunks'):
            meta=json.loads(row[0])
            if not meta.get('valid_from') or not meta.get('valid_until'):raise ValueError('INDEX_SCHEMA_INCOMPATIBLE')


def validate_gate(index, evaluation, model=None):
    """门禁绑定实际索引、检索代码和模型；样本不足或成绩未达标不允许发布。"""
    report=json.loads(Path(evaluation).read_text(encoding='utf-8')) if isinstance(evaluation,(str,Path)) else evaluation
    summary=report['summary'];positive=summary['positive'];negative=summary['negative']
    if positive<100 or negative<50:raise ValueError('EVALUATION_SAMPLE_TOO_SMALL')
    if summary['evidence_recall']<0.95 or summary['false_acceptance']>0.02 or summary['verification_errors']/(positive+negative)>0.01:raise ValueError('EVALUATION_GATE_FAILED')
    for name,group in report.get('groups',{}).items():
        required=0.98 if name=='unanswerable' else 0.95
        if group['cases'] and group['correct']/group['cases']<required:raise ValueError('EVALUATION_GROUP_FAILED')
    artifacts=report['artifacts']
    if artifacts['index.sqlite']!=digest(index):raise ValueError('EVALUATION_INDEX_MISMATCH')
    if artifacts['knowledge_index.py']!=digest(engine().__file__):raise ValueError('EVALUATION_ENGINE_MISMATCH')
    if artifacts['knowledge_runtime.py']!=digest(Path(__file__).with_name('knowledge_runtime.py')):raise ValueError('EVALUATION_VERIFIER_MISMATCH')
    if report.get('model')!=(model or os.getenv('MALL_SUPPORT_MODEL','deepseek-chat')):raise ValueError('EVALUATION_MODEL_MISMATCH')
    return report


def publish_index(index,root,evaluation):
    report=validate_gate(index,evaluation)
    with release_lock(root):
        # 同一文档版本不能悄悄改变正文；恢复/回退使用已存在的不可变版本。
        documents={}
        with closing(sqlite3.connect(Path(index).resolve().as_uri()+'?mode=ro',uri=True)) as db:
            for row in db.execute('SELECT metadata FROM chunks'):
                meta=json.loads(row[0]);documents[meta['id']]={'version':meta['version'],'source_sha256':meta['source_sha256']}
        current=Path(root)/'current.sqlite'
        if os.path.lexists(current):
            previous=json.loads((Path(root)/'releases'/(digest(current)+'.json')).read_text())
            for name,value in documents.items():
                old=previous.get('documents',{}).get(name)
                if old and old['version']==value['version'] and old['source_sha256']!=value['source_sha256']:raise ValueError('CONTENT_CHANGED_WITHOUT_VERSION')
        return _install(index,root,documents,report)


def read_revocations(root):
    path=Path(root)/'revocations.json'
    if not path.exists():return []
    data=json.loads(path.read_text(encoding='utf-8'));ids=data['revoked']
    if not isinstance(ids,list) or len(ids)>1000 or any(not isinstance(x,str) or not re.fullmatch('[a-z0-9][a-z0-9_-]{0,99}',x) for x in ids):raise ValueError('INVALID_REVOCATIONS')
    return ids


def set_revocation(root,document,reason,revoke=True,evaluation=None):
    if not re.fullmatch('[a-z0-9][a-z0-9_-]{0,99}',document) or not reason or len(reason)>200:raise ValueError('INVALID_REVOCATION_REQUEST')
    with release_lock(root):
        root=Path(root).resolve();ids=set(read_revocations(root));path=root/'revocations.json'
        if not revoke:validate_gate(root/'current.sqlite',evaluation)
        if revoke:ids.add(document)
        else:ids.discard(document)
        data=json.loads(path.read_text()) if path.exists() else {'events':[]}
        from datetime import datetime,timezone
        data['revoked']=sorted(ids);data['events']=data.get('events',[])+[{'id':document,'revoked':revoke,'reason':reason,'at':datetime.now(timezone.utc).isoformat(),'uid':os.getuid()}]
        atomic_manifest(path,json.dumps(data,ensure_ascii=False,indent=2).encode())
        return {'document':document,'revoked':revoke}


def _activate(root,version):
    root=Path(root).resolve()
    if not re.fullmatch('[0-9a-f]{64}',version):raise ValueError('INVALID_RELEASE_ID')
    target=root/'releases'/(version+'.sqlite');manifest=root/'releases'/(version+'.json')
    if not manifest.is_file() or digest(target)!=version:raise ValueError('RELEASE_HASH_MISMATCH')
    if json.loads(manifest.read_text())['index_sha256']!=version:raise ValueError('MANIFEST_MISMATCH')
    validate(target)
    descriptor,name=tempfile.mkstemp(prefix='.pointer-',dir=root);os.close(descriptor);os.unlink(name)
    try:
        os.symlink('releases/'+version+'.sqlite',name);os.replace(name,root/'current.sqlite');sync_directory(root)
    finally:
        if os.path.lexists(name):os.unlink(name)
    return {'active':version}


def _install(index,root,documents=None,evaluation=None):
    validate(index)
    if documents is None:
        with closing(sqlite3.connect(Path(index).resolve().as_uri()+'?mode=ro',uri=True)) as db:
            documents={}
            for row in db.execute('SELECT metadata FROM chunks'):
                meta=json.loads(row[0]);documents[meta['id']]={'version':meta['version'],'source_sha256':meta['source_sha256']}
    root=Path(root).resolve();root.mkdir(parents=True,exist_ok=True,mode=0o700)
    releases=root/'releases';releases.mkdir(exist_ok=True,mode=0o700)
    version=digest(index);target=releases/(version+'.sqlite')
    if not target.exists():
        descriptor,name=tempfile.mkstemp(dir=releases);os.close(descriptor)
        try:
            shutil.copyfile(index,name);os.chmod(name,0o600)
            with open(name,'rb') as stream:os.fsync(stream.fileno())
            os.replace(name,target);sync_directory(releases)
        finally:
            if os.path.exists(name):os.unlink(name)
    if digest(target)!=version:raise ValueError('RELEASE_HASH_MISMATCH')
    manifest=releases/(version+'.json')
    if not manifest.exists() or evaluation is not None:
        metadata={'index_sha256':version,'documents':documents or {}}
        if evaluation is not None:metadata['evaluation']={key:evaluation[key] for key in ('summary','artifacts','model','label_origin','groups')}
        atomic_manifest(manifest,json.dumps(metadata,ensure_ascii=False,indent=2).encode())
    return _activate(root,version)


def _publish(source,root):
    source=Path(source).resolve();root=Path(root).resolve();root.mkdir(parents=True,exist_ok=True,mode=0o700)
    with tempfile.TemporaryDirectory(prefix='.snapshot-',dir=root) as name:
        snapshot=Path(name);documents={};total=0
        for path in source.rglob('*.md'):
            if path.is_symlink():raise ValueError('SYMLINK_SOURCE_NOT_ALLOWED')
            content=path.read_bytes();total+=len(content)
            content=content.decode('utf-8').replace('\r\n','\n').replace('\r','\n').encode('utf-8')
            if len(content)>2_000_000 or total>20_000_000:raise ValueError('SOURCE_TOO_LARGE')
            copy=snapshot/path.relative_to(source);copy.parent.mkdir(parents=True,exist_ok=True);copy.write_bytes(content)
            first=content.decode('utf-8').splitlines()[0];meta=json.loads(first[5:-4])
            if meta.get('status')!='published':continue
            if meta['id'] in documents:raise ValueError('DUPLICATE_DOCUMENT')
            documents[meta['id']]={'version':meta['version'],'source_sha256':hashlib.sha256(content).hexdigest()}
        current=root/'current.sqlite'
        if os.path.lexists(current):
            validate(current);previous=json.loads((root/'releases'/(digest(current)+'.json')).read_text())
            for document,value in documents.items():
                old=previous.get('documents',{}).get(document)
                if old and old['version']==value['version'] and old['source_sha256']!=value['source_sha256']:raise ValueError('CONTENT_CHANGED_WITHOUT_VERSION')
        descriptor,name=tempfile.mkstemp(suffix='.sqlite',dir=root);os.close(descriptor);os.unlink(name)
        try:
            engine().build(snapshot,Path(name));return _install(name,root,documents)
        finally:
            if os.path.exists(name):os.unlink(name)


@contextmanager
def release_lock(root):
    root=Path(root).resolve();root.mkdir(parents=True,exist_ok=True,mode=0o700)
    with (root/'.release.lock').open('a') as lock:
        os.chmod(root/'.release.lock',0o600);fcntl.flock(lock,fcntl.LOCK_EX)
        try:yield
        finally:fcntl.flock(lock,fcntl.LOCK_UN)

def activate(root,version):
    with release_lock(root):return _activate(root,version)

def install(index,root,documents=None):
    with release_lock(root):return _install(index,root,documents)

def publish(source,root):
    with release_lock(root):return _publish(source,root)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['bootstrap','publish','rollback','status','revoke','unrevoke']);parser.add_argument('--root',type=Path,required=True);parser.add_argument('--index',type=Path);parser.add_argument('--source',type=Path);parser.add_argument('--version');parser.add_argument('--evaluation',type=Path);parser.add_argument('--document');parser.add_argument('--reason');args=parser.parse_args()
    if args.action in ('revoke','unrevoke'):
        result=set_revocation(args.root,args.document,args.reason,args.action=='revoke',args.evaluation)
    elif args.action=='bootstrap':
        if not os.path.lexists(args.root/'current.sqlite'):result=install(args.index,args.root)
        else:validate(args.root/'current.sqlite');result={'active':digest(args.root/'current.sqlite')}
    elif args.action=='publish':
        if args.index is None or args.evaluation is None:raise ValueError('Prebuilt index and evaluation are required')
        result=publish_index(args.index,args.root,args.evaluation)
    elif args.action=='rollback':
        if not args.version or not re.fullmatch('[0-9a-f]{64}',args.version):raise ValueError('INVALID_RELEASE_ID')
        metadata=json.loads((args.root/'releases'/(args.version+'.json')).read_text())
        validate_gate(args.root/'releases'/(args.version+'.sqlite'),metadata['evaluation'])
        result=activate(args.root,args.version)
    else:validate(args.root/'current.sqlite');result={'active':digest(args.root/'current.sqlite')}
    print(json.dumps(result))
