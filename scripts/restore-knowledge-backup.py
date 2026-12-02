"""只恢复到全新隔离目录；质量校验与撤回状态先于索引激活。"""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/support'))
from knowledge_lifecycle import atomic_manifest,digest,publish_index,read_revocations,validate_gate

def restore(index,manifest,destination):
    destination=Path(destination)
    if destination.exists():raise ValueError('RESTORE_REQUIRES_NEW_DIRECTORY')
    data=json.loads(Path(manifest).read_text(encoding='utf-8'))
    if digest(index)!=data['index_sha256']:raise ValueError('BACKUP_HASH_MISMATCH')
    validate_gate(index,data['evaluation'])
    # 旧备份缺少停用状态不能默认为空，需运维另行核对后迁移。
    revoked=data['backup_revocations']
    destination.mkdir(parents=True,mode=0o700)
    atomic_manifest(destination/'revocations.json',json.dumps(revoked).encode())
    read_revocations(destination)
    return publish_index(index,destination,data['evaluation'])

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--index',type=Path,required=True);parser.add_argument('--manifest',type=Path,required=True);parser.add_argument('--destination',type=Path,required=True)
    args=parser.parse_args();print(json.dumps(restore(args.index,args.manifest,args.destination)))
