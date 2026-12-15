#!/usr/bin/env python3
"""打包本次源码构建的镜像和数据库校验和；不读取生产凭据。"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import os
import tempfile

def push_registry(images,host,repository,username,password):
    if host!='ccr.ccs.tencentyun.com' or not re.fullmatch(re.escape(host)+r'/[a-z0-9_-]+/[a-z0-9_-]+',repository):
        raise ValueError('Invalid approved registry repository')
    if not username or not password:raise ValueError('Missing registry credentials')
    references={}
    with tempfile.TemporaryDirectory(prefix='release-registry-') as temporary:
        client=['docker','--config',temporary]
        login=subprocess.run(client+['login',host,'--username',username,'--password-stdin'],input=password+'\n',text=True,capture_output=True)
        if login.returncode:raise RuntimeError('Registry login failed')
        for service,image in images.items():
            revision=image.rsplit(':',1)[1]
            target=repository+':'+service+'-'+revision
            subprocess.run(['docker','tag',image,target],check=True)
            print(f'Pushing image for {service}: {target}',flush=True)
            digest=None
            last_status={}
            with subprocess.Popen(client+['push',target],text=True,stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT) as push:
                for line in push.stdout:
                    item=line.strip()
                    matched=re.search(r'\bdigest: (sha256:[0-9a-f]{64})\b',item)
                    if matched:
                        digest=matched.group(1)
                    # Log only Docker's known layer states. Avoid dumping responses
                    # that can contain signed registry or object storage URLs.
                    state=re.fullmatch(r'([0-9a-f]{12,64}): (Waiting|Preparing|Pushed|Layer already exists|Mounted from [a-zA-Z0-9_./-]+|Retrying in \d+ seconds?)',item)
                    if state and last_status.get(state[1])!=state[2]:
                        last_status[state[1]]=state[2]
                        print(item,flush=True)
                if push.wait()!=0:
                    raise RuntimeError('Registry push failed for '+service)
            if digest is None:raise RuntimeError('Registry digest missing for '+service)
            print(f'Published {service} at {digest}',flush=True)
            references[service]=target+'@'+digest
    return references

def package(project,revision,registry=False):
    if project not in ('seckill-mall','learning-workbench') or not re.fullmatch('[0-9a-f]{40}',revision):
        raise ValueError('Invalid project or revision')
    if project=='seckill-mall':
        sources={'order':'seckill-mall-order:local','seckill':'seckill-mall-cpp:local',
                 'relay':'seckill-mall-cpp:local','support':'seckill-mall-support:local','gateway':'seckill-mall-web:local'}
        migrations={p.stem:hashlib.sha256(p.read_text(encoding='utf-8').encode()).hexdigest()
                    for p in sorted(Path('scripts/sql').glob('[0-9][0-9][0-9]_*.sql'))}
    else:
        sources={'app':'learning-workbench:ci','worker':'learning-workbench:ci'}
        migrations={p.parent.name:hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in sorted(Path('prisma/migrations').glob('*/migration.sql'))}
    images={s:f'{project}-release-{s}:{revision}' for s in sources}
    for service,source in sources.items():subprocess.run(['docker','tag',source,images[service]],check=True)
    destination=Path('build/release');destination.mkdir(parents=True,exist_ok=True)
    if registry:
        references=push_registry(images,os.environ['REGISTRY_HOST'],os.environ['REGISTRY_REPOSITORY'],
                                 os.environ['REGISTRY_USERNAME'],os.environ['REGISTRY_PASSWORD'])
        (destination/'release.json').write_text(json.dumps({'project':project,'revision':revision,'transport':'registry',
            'images':images,'registry_images':references,'migrations':migrations},indent=2),encoding='utf-8')
        return
    # 管道两端都检查退出码；Docker失败不能生成一个表面有效的空包。
    with (destination/'images.tar.gz').open('wb') as output:
        producer=subprocess.Popen(['docker','save',*images.values()],stdout=subprocess.PIPE)
        try:
            compressor=subprocess.run(['gzip','-1'],stdin=producer.stdout,stdout=output)
            producer.stdout.close()
            if producer.wait()!=0 or compressor.returncode!=0:raise RuntimeError('Image package failed')
        finally:
            if producer.poll() is None:producer.kill();producer.wait()
    with (destination/'images.tar.gz').open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    (destination/'release.json').write_text(json.dumps({'project':project,'revision':revision,
        'images':images,'bundle_sha256':digest,'migrations':migrations},indent=2),encoding='utf-8')

def publish_prepared(project, revision):
    """Publish the exact scanned images saved by the successful build job."""
    directory=Path('build/release')
    manifest_path=directory/'release.json'
    manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
    if manifest.get('project')!=project or manifest.get('revision')!=revision:
        raise ValueError('Saved release does not match this commit')
    services={
        'seckill-mall': ('order','seckill','relay','support','gateway'),
        'learning-workbench': ('app','worker'),
    }
    expected={service:f'{project}-release-{service}:{revision}' for service in services[project]}
    if manifest.get('images')!=expected:
        raise ValueError('Unexpected saved image tags')
    archive=directory/'images.tar.gz'
    with archive.open('rb') as stream:
        digest=hashlib.file_digest(stream,'sha256').hexdigest()
    if digest!=manifest['bundle_sha256']:
        raise ValueError('Saved image archive checksum mismatch')
    subprocess.run(['docker','load','--input',str(archive)],check=True)
    references=push_registry(expected,os.environ['REGISTRY_HOST'],os.environ['REGISTRY_REPOSITORY'],
                             os.environ['REGISTRY_USERNAME'],os.environ['REGISTRY_PASSWORD'])
    manifest.pop('bundle_sha256')
    manifest.update(transport='registry',registry_images=references)
    manifest_path.write_text(json.dumps(manifest,indent=2),encoding='utf-8')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('project');parser.add_argument('revision');parser.add_argument('--registry',action='store_true')
    parser.add_argument('--publish-prepared',action='store_true')
    arguments=parser.parse_args()
    if arguments.publish_prepared:
        publish_prepared(arguments.project,arguments.revision)
    else:
        package(arguments.project,arguments.revision,arguments.registry)
