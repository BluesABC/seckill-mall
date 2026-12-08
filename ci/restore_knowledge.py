"""从受控Secret恢复已经评测的知识制品；不生成虚假的模型评测。"""
import base64
import gzip
import json
import os
from pathlib import Path

data=json.loads(gzip.decompress(base64.b64decode(os.environ['KNOWLEDGE_RELEASE_B64'],validate=True)))
target=Path('deploy/knowledge-release');target.mkdir(parents=True,exist_ok=True)
(target/'knowledge.sqlite').write_bytes(base64.b64decode(data['index'],validate=True))
(target/'knowledge-evaluation.json').write_text(json.dumps(data['evaluation']),encoding='utf-8')
