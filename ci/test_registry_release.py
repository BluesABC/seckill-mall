"""国内私有仓库发布边界：精确项目/提交/digest，禁止凭据进入参数和制品。"""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import MagicMock, patch
import deploy_release as release
from package_release import publish_prepared, push_registry

SHA='a'*40
HOST='ccr.ccs.tencentyun.com'
PROJECT='learning-workbench'
REPO=HOST+'/fixture/learning-workbench'

def manifest():
    return {'project':PROJECT,'revision':SHA,'transport':'registry',
        'images':{s:f'{PROJECT}-release-{s}:{SHA}' for s in ('app','worker')},
        'registry_images':{s:f'{REPO}:{s}-{SHA}@sha256:'+('b'*64) for s in ('app','worker')},
        'migrations':{'001':'c'*64}}

def policy():return {'host':HOST,'repositories':{PROJECT:REPO}}

class RegistryTests(unittest.TestCase):
    def test_prepared_archive_is_verified_before_docker_load(self):
        with tempfile.TemporaryDirectory() as folder:
            directory=Path(folder)
            archive=directory/'images.tar.gz'
            archive.write_bytes(b'wrong image data')
            prepared=manifest()
            prepared['bundle_sha256']=hashlib.sha256(b'original image data').hexdigest()
            (directory/'release.json').write_text(json.dumps(prepared))
            with patch('package_release.Path',return_value=directory), patch('package_release.subprocess.run') as command:
                with self.assertRaisesRegex(ValueError,'checksum mismatch'):
                    publish_prepared(PROJECT,SHA)
                command.assert_not_called()

    def test_exact_approved_reference(self):
        release.validate(manifest(),PROJECT,SHA)
        self.assertEqual(len(release.registry_references(manifest(),PROJECT,SHA,policy())),2)

    def test_other_repository_and_mutable_tags_rejected(self):
        for reference in (f'{HOST}/other/project:app-{SHA}@sha256:'+('b'*64),REPO+':latest'):
            value=manifest();value['registry_images']['app']=reference
            with self.assertRaisesRegex(ValueError,'outside approved'):release.registry_references(value,PROJECT,SHA,policy())

    def test_other_registry_rejected(self):
        value=policy();value['host']='evil.example'
        with self.assertRaisesRegex(ValueError,'Unapproved'):release.registry_references(manifest(),PROJECT,SHA,value)

    def test_schema_gate_precedes_registry_credentials_and_pull(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);incoming=root/'incoming'/PROJECT/SHA;incoming.mkdir(parents=True)
            (incoming/'release.json').write_text(json.dumps(manifest()))
            with patch.object(release,'applied_migrations',return_value={}),patch.object(release,'pull_registry') as pull:
                with self.assertRaisesRegex(ValueError,'SCHEMA_GATE'):release.deploy(PROJECT,SHA,root)
                pull.assert_not_called()

    def test_registry_deploy_never_requires_large_archive(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);incoming=root/'incoming'/PROJECT/SHA;incoming.mkdir(parents=True)
            (incoming/'release.json').write_text(json.dumps(manifest()))
            calls=[]
            def command(args):
                calls.append(args)
                return json.dumps([{'State':{'Running':True},'RestartCount':0}]) if args[:2]==['docker','inspect'] else ''
            with patch.object(release,'applied_migrations',return_value=manifest()['migrations']),patch.object(release,'pull_registry') as pull,patch.object(release,'service_config',return_value=(['docker','compose'],'sha256:old')),patch.object(release,'command',side_effect=command),patch.object(release.time,'sleep'):
                release.deploy(PROJECT,SHA,root);pull.assert_called_once()
            self.assertFalse(any('load' in c for c in calls))

    def test_push_passes_password_only_via_stdin_and_binds_digest(self):
        calls=[]
        def run(args,**kwargs):
            calls.append((args,kwargs))
            return subprocess.CompletedProcess(args,0,stdout='digest: sha256:'+('b'*64),stderr='')
        process=MagicMock()
        process.__enter__.return_value=process
        process.stdout=iter(['digest: sha256:'+('b'*64)])
        process.wait.return_value=0
        with patch('package_release.subprocess.run',side_effect=run), patch('package_release.subprocess.Popen',return_value=process):
            refs=push_registry({'app':PROJECT+'-release-app:'+SHA},HOST,REPO,'fixture-user','fixture-secret')
        self.assertTrue(refs['app'].endswith('@sha256:'+('b'*64)))
        self.assertTrue(all('fixture-secret' not in ' '.join(args) for args,_ in calls))
        self.assertEqual(calls[0][1]['input'],'fixture-secret\n')
