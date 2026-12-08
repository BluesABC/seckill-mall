"""从受控Secret恢复已经评测的知识制品；不生成虚假的模型评测。"""
import base64
import gzip
import json
import os
import hashlib
from pathlib import Path

def restore(encoded,root=Path('.')):
    data=json.loads(gzip.decompress(base64.b64decode(encoded,validate=True)))
    # 历史评测绑定原始字节；仅换行格式可不同，代码文本变化要求重新评测。
    sources={}
    for name,artifact in {'scripts/knowledge.py':'knowledge_index.py','src/support/knowledge_runtime.py':'knowledge_runtime.py'}.items():
        evaluated=base64.b64decode(data['sources'][name],validate=True)
        if hashlib.sha256(evaluated).hexdigest()!=data['evaluation']['artifacts'][artifact]:
            raise ValueError('Evaluated source checksum mismatch')
        path=root/name
        if path.read_text(encoding='utf-8')!=evaluated.decode('utf-8').replace('\r\n','\n'):
            raise ValueError('Knowledge code changed; real evaluation required')
        sources[path]=evaluated
    for path,evaluated in sources.items():path.write_bytes(evaluated)
    target=root/'deploy/knowledge-release';target.mkdir(parents=True,exist_ok=True)
    (target/'knowledge.sqlite').write_bytes(base64.b64decode(data['index'],validate=True))
    (target/'knowledge-evaluation.json').write_text(json.dumps(data['evaluation']),encoding='utf-8')

if __name__=='__main__':restore(os.environ['KNOWLEDGE_RELEASE_B64'])
