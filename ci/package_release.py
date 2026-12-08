#!/usr/bin/env python3
"""打包本次源码构建的镜像和数据库校验和；不读取生产凭据。"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

def package(project,revision):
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

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('project');parser.add_argument('revision')
    arguments=parser.parse_args();package(arguments.project,arguments.revision)
