"""历史真实评测不得因checkout换行改变而失效，也不得放行代码变化。"""
import base64
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from restore_knowledge import restore

class KnowledgeArtifactTests(unittest.TestCase):
    def setup_payload(self,root):
        sources={};hashes={}
        for name,artifact in {'scripts/knowledge.py':'knowledge_index.py','src/support/knowledge_runtime.py':'knowledge_runtime.py'}.items():
            path=root/name;path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(b'print("fixture")\n')
            evaluated=b'print("fixture")\r\n'
            sources[name]=base64.b64encode(evaluated).decode()
            hashes[artifact]=hashlib.sha256(evaluated).hexdigest()
        return {'sources':sources,'evaluation':{'artifacts':hashes},'index':base64.b64encode(b'fixture-index').decode()}

    def encode(self,value):return base64.b64encode(gzip.compress(json.dumps(value).encode())).decode()

    def test_only_line_endings_may_differ(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);value=self.setup_payload(root);restore(self.encode(value),root)
            self.assertEqual((root/'scripts/knowledge.py').read_bytes(),b'print("fixture")\r\n')
            self.assertEqual((root/'deploy/knowledge-release/knowledge.sqlite').read_bytes(),b'fixture-index')

    def test_code_change_requires_real_evaluation(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);value=self.setup_payload(root)
            (root/'scripts/knowledge.py').write_text('print("changed")\n')
            with self.assertRaisesRegex(ValueError,'real evaluation required'):restore(self.encode(value),root)
            self.assertFalse((root/'deploy/knowledge-release').exists())

    def test_report_binding_cannot_be_bypassed(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);value=self.setup_payload(root)
            value['evaluation']['artifacts']['knowledge_index.py']='0'*64
            with self.assertRaisesRegex(ValueError,'checksum mismatch'):restore(self.encode(value),root)
