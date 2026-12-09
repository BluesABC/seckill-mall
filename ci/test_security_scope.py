"""新功能、过期或扩大例外范围时必须重新安全评估。"""
from datetime import date
import json
from pathlib import Path
import tempfile
import unittest
from check_security_scope import check

class ScopeTests(unittest.TestCase):
    def fixture(self,root):
        policy=Path(__file__).resolve().parents[1]/'.trivyignore.yaml'
        (root/'.trivyignore.yaml').write_bytes(policy.read_bytes())
        source=root/'src/order/src/main';source.mkdir(parents=True)
        (root/'src/order/pom.xml').write_text('<version>3.5.16</version>')
        (source/'Api.java').write_text('@RestController class Api {}')
        return source

    def test_current_json_api_scope(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);self.fixture(root);self.assertEqual(check(root,date(2026,12,8)),1)

    def test_view_feature_invalidates_assessment(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source=self.fixture(root)
            (source/'Api.java').write_text('@RestController class Api { SseEmitter stream; }')
            with self.assertRaisesRegex(ValueError,'assessment invalid'):check(root,date(2026,12,8))

    def test_expired_assessment_blocks_release(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);self.fixture(root)
            with self.assertRaisesRegex(ValueError,'expired'):check(root,date(2027,1,8))

    def test_global_exception_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);self.fixture(root)
            path=root/'.trivyignore.yaml';value=json.loads(path.read_text());value['vulnerabilities'][0]['paths']=[]
            path.write_text(json.dumps(value))
            with self.assertRaisesRegex(ValueError,'scope widened'):check(root,date(2026,12,8))

    def test_expiry_uses_scanner_compatible_timestamp(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);self.fixture(root)
            path=root/'.trivyignore.yaml';value=json.loads(path.read_text());value['vulnerabilities'][0]['expired_at']='2027-01-07'
            path.write_text(json.dumps(value))
            with self.assertRaisesRegex(ValueError,'RFC3339'):check(root,date(2026,12,8))
