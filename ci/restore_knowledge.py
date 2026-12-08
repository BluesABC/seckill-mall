"""从受控Secret恢复已经评测的知识制品；不生成虚假的模型评测。"""
import base64
import gzip
import json
import os
import hashlib
from pathlib import Path

data=json.loads(gzip.decompress(base64.b64decode(os.environ['KNOWLEDGE_RELEASE_B64'],validate=True)))
# 历史评测绑定原始字节；允许仅换行格式不同，代码文本任何变化都要求重新评测。
for name,artifact in {'scripts/knowledge.py':'knowledge_index.py','src/support/knowledge_runtime.py':'knowledge_runtime.py'}.items():
    evaluated=base64.b64decode(data['sources'][name],validate=True)
    if hashlib.sha256(evaluated).hexdigest()!=data['evaluation']['artifacts'][artifact]:
        raise ValueError('Evaluated source checksum mismatch')
    path=Path(name)
    if path.read_text(encoding='utf-8')!=evaluated.decode('utf-8').replace('\r\n','\n'):
        raise ValueError('Knowledge code changed; real evaluation required')
    path.write_bytes(evaluated)
target=Path('deploy/knowledge-release');target.mkdir(parents=True,exist_ok=True)
(target/'knowledge.sqlite').write_bytes(base64.b64decode(data['index'],validate=True))
(target/'knowledge-evaluation.json').write_text(json.dumps(data['evaluation']),encoding='utf-8')
