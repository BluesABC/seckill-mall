"""发布门禁回归：拒绝非法包、数据库漂移，失败时按逆序恢复。"""
import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import deploy_release as release

SHA='a'*40
PROJECT='learning-workbench'

def manifest():
    return {'project':PROJECT,'revision':SHA,'images':{s:f'{PROJECT}-release-{s}:{SHA}' for s in ('app','worker')},
            'bundle_sha256':'b'*64,'migrations':{'001':'c'*64}}

class ReleaseTests(unittest.TestCase):
    def test_support_private_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            files=[str(root/'deploy/compose.support.yml')]
            env=root/'.env.support'
            with self.assertRaises(ValueError):release.support_environment(root,files)
            env.touch(mode=0o600)
            self.assertEqual(release.support_environment(root,files),env)
            env.chmod(0o644)
            with self.assertRaises(ValueError):release.support_environment(root,files)
            with self.assertRaises(ValueError):release.support_environment(root,files*2)

    def test_support_compose_model_gate(self):
        files='/opt/seckill-mall/incoming/test/deploy/compose.support.yml'
        env={'MALL_SUPPORT_MODEL':'evaluated','MALL_SUPPORT_API_KEY':'fixture','MALL_SUPPORT_ENDPOINT':'https://example.invalid'}
        labels={'com.docker.compose.project.config_files':files,'com.docker.compose.project':'seckill-mall-cloud'}
        container={'Config':{'Labels':labels,'Env':[k+'='+v for k,v in env.items()]},'Image':'old'}
        def run(args):
            if 'inspect' in args:return json.dumps([container])
            self.assertEqual(args.count('--env-file'),2)
            self.assertIn('/private/.env.support',args)
            return json.dumps({'services':{'support':{'environment':env}}})
        with patch.object(release,'command',side_effect=run),patch.object(release,'support_environment',return_value=Path('/private/.env.support')):
            args,_=release.service_config('seckill-mall','support')
            self.assertEqual(args.count('--env-file'),2)
            for key in env:
                with patch.dict(env,{key:''}):
                    with self.assertRaisesRegex(ValueError,'SUPPORT_CONFIG_GATE'):
                        release.service_config('seckill-mall','support')
            env['MALL_SUPPORT_MODEL']='other'
            with self.assertRaisesRegex(ValueError,'SUPPORT_CONFIG_GATE'):
                release.service_config('seckill-mall','support')

    def test_valid_identity(self):release.validate(manifest(),PROJECT,SHA)

    def test_reject_revision_argument(self):
        with self.assertRaises(ValueError):release.validate(manifest(),PROJECT,'--help')

    def test_reject_service_injection(self):
        value=manifest();value['images']['postgres']='evil:latest'
        with self.assertRaises(ValueError):release.validate(value,PROJECT,SHA)

    def test_reject_foreign_image(self):
        value=manifest();value['images']['app']='another-project:latest'
        with self.assertRaises(ValueError):release.validate(value,PROJECT,SHA)

    def test_reject_missing_migration_evidence(self):
        value=manifest();value['migrations']={}
        with self.assertRaises(ValueError):release.validate(value,PROJECT,SHA)

    def make_package(self,root,foreign=False):
        folder=root/'incoming'/PROJECT/SHA;folder.mkdir(parents=True)
        value=manifest()
        entries=[{'RepoTags':list(value['images'].values())+(['foreign:latest'] if foreign else [])}]
        data=json.dumps(entries).encode()
        with tarfile.open(folder/'images.tar.gz','w:gz') as archive:
            member=tarfile.TarInfo('manifest.json');member.size=len(data)
            archive.addfile(member,io.BytesIO(data))
        value['bundle_sha256']=hashlib.sha256((folder/'images.tar.gz').read_bytes()).hexdigest()
        (folder/'release.json').write_text(json.dumps(value))
        return folder

    def test_reject_archive_extra_tags(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);self.make_package(root,foreign=True)
            with patch.object(release,'command') as run,self.assertRaisesRegex(ValueError,'archive image'):
                release.deploy(PROJECT,SHA,root)
            run.assert_not_called()

    def test_schema_gate_runs_before_image_load(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);self.make_package(root)
            with patch.object(release,'applied_migrations',return_value={'002':'different'}),patch.object(release,'command') as run:
                with self.assertRaisesRegex(ValueError,'SCHEMA_GATE'):release.deploy(PROJECT,SHA,root)
                run.assert_not_called()

    def test_reject_symlink_upload_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);folder=self.make_package(root)
            moved=folder.with_name('other');folder.rename(moved);folder.symlink_to(moved,target_is_directory=True)
            with self.assertRaises(OSError):release.deploy(PROJECT,SHA,root)

    def test_failed_second_service_rolls_back_both_in_reverse_order(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);self.make_package(root);calls=[]
            def run(arguments):
                calls.append(arguments)
                if 'up' in arguments and 'worker-candidate.json' in ' '.join(arguments):raise RuntimeError('simulated crash')
                return ''
            with patch.object(release,'applied_migrations',return_value=manifest()['migrations']),patch.object(release,'service_config',return_value=(['docker','compose'],'sha256:old')),patch.object(release,'command',side_effect=run):
                with self.assertRaisesRegex(RuntimeError,'rollback attempted'):release.deploy(PROJECT,SHA,root)
            updates=[arguments for arguments in calls if 'up' in arguments]
            self.assertEqual([a[-1] for a in updates],['app','worker','worker','app'])
            for args in updates:self.assertIn('--no-deps',args);self.assertIn('--no-build',args)
            result=json.loads((root/'releases'/f'{PROJECT}-{SHA}'/'result.json').read_text())
            self.assertEqual(result['rollback_failed'],[])

    def test_success_health_gate(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);self.make_package(root)
            def run(arguments):
                return json.dumps([{'State':{'Running':True,'Health':{'Status':'healthy'}},'RestartCount':0}]) if arguments[:2]==['docker','inspect'] else ''
            with patch.object(release,'applied_migrations',return_value=manifest()['migrations']),patch.object(release,'service_config',return_value=(['docker','compose'],'sha256:old')),patch.object(release,'command',side_effect=run),patch.object(release.time,'sleep'):
                release.deploy(PROJECT,SHA,root)
            result=json.loads((root/'releases'/f'{PROJECT}-{SHA}'/'result.json').read_text())
            self.assertEqual(result['status'],'healthy')

    def test_postgres_migration_delimiter(self):
        with patch.object(release,'command',return_value='001|abc\n002|def\n'):
            self.assertEqual(release.applied_migrations(PROJECT),{'001':'abc','002':'def'})

if __name__=='__main__':unittest.main()
