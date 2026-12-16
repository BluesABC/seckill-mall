#!/usr/bin/env python3
"""服务器发布入口：仅更新白名单业务镜像，数据库版本不同则拒绝发布。"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
import tarfile
import signal
import stat
import base64
import tempfile

SERVICES={
 'seckill-mall':['order','seckill','relay','support','gateway'],
 'learning-workbench':['app','worker'],
}

def command(args,**kwargs):
    return subprocess.run(args,check=True,capture_output=True,text=True,timeout=900,**kwargs).stdout

def validate(manifest,project,revision):
    if project not in SERVICES or not re.fullmatch('[0-9a-f]{40}',revision):raise ValueError('Invalid release')
    if manifest.get('project')!=project or manifest.get('revision')!=revision:raise ValueError('Release identity mismatch')
    if set(manifest['images'])!=set(SERVICES[project]):raise ValueError('Unexpected service')
    for service,image in manifest['images'].items():
        if image!=f'{project}-release-{service}:{revision}':raise ValueError('Unexpected image')
    transport=manifest.get('transport','bundle')
    if transport=='bundle':
        if not re.fullmatch('[0-9a-f]{64}',manifest['bundle_sha256']):raise ValueError('Invalid checksum')
    elif transport=='registry':
        if set(manifest.get('registry_images',{}))!=set(SERVICES[project]):raise ValueError('Missing registry image')
    else:raise ValueError('Invalid transport')
    if not manifest.get('migrations'):raise ValueError('Missing migration evidence')

def registry_references(manifest,project,revision,policy):
    """仓库由root预先指定；CI不能指定任意镜像源，引用同时绑定tag和digest。"""
    host=policy['host']
    if host!='ccr.ccs.tencentyun.com':raise ValueError('Unapproved registry host')
    repository=policy['repositories'][project]
    if not re.fullmatch(re.escape(host)+r'/[a-z0-9_-]+/[a-z0-9_-]+',repository):raise ValueError('Invalid approved repository')
    refs=manifest['registry_images']
    for service,reference in refs.items():
        if not re.fullmatch(re.escape(repository+':'+service+'-'+revision)+r'@sha256:[0-9a-f]{64}',reference):
            raise ValueError('Registry image outside approved repository or revision')
    return refs

def pull_registry(manifest,project,revision,policy_path=Path('/etc/project-deploy/registry.json')):
    info=policy_path.stat()
    if info.st_uid!=0 or info.st_mode&0o077:raise ValueError('Registry credentials must be root-owned 0600')
    policy=json.loads(policy_path.read_text(encoding='utf-8'))
    refs=registry_references(manifest,project,revision,policy)
    # 私有登录配置仅在本次pull期间存在，不写全局Docker凭据，不进入容器环境。
    with tempfile.TemporaryDirectory(prefix='project-registry-') as temporary:
        auth=base64.b64encode((policy['username']+':'+policy['password']).encode()).decode()
        path=Path(temporary)/'config.json'
        path.write_text(json.dumps({'auths':{policy['host']:{'auth':auth}}}));path.chmod(0o600)
        for service,reference in refs.items():
            tagged,digest=reference.split('@',1)
            pinned=tagged.rsplit(':',1)[0]+'@'+digest
            command(['docker','--config',temporary,'pull',pinned])
            command(['docker','tag',pinned,manifest['images'][service]])

def applied_migrations(project):
    if project=='seckill-mall':
        output=command(['docker','exec','seckill-mall-cloud-mysql-1','sh','-c',
            'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot -N -B seckill_mall -e "SELECT version,sha256 FROM schema_migrations ORDER BY version"'])
    else:
        output=command(['docker','exec','learning-workbench-postgres-1','sh','-c',
            'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -At -F "|" -c \'SELECT migration_name,checksum FROM "_prisma_migrations" WHERE finished_at IS NOT NULL AND rolled_back_at IS NULL ORDER BY migration_name\''])
    return dict(line.split('\t' if project=='seckill-mall' else '|',1) for line in output.strip().splitlines())

def validate_archive(path,images):
    """不解包文件；仅允许本次发布标签进入Docker，防止覆盖其他项目镜像。"""
    with tarfile.open(path,'r:gz') as archive:
        member=archive.getmember('manifest.json')
        if member.size>1024*1024:raise ValueError('Oversized Docker manifest')
        entries=json.load(archive.extractfile(member))
        tags=[tag for entry in entries for tag in entry.get('RepoTags',[])]
        if set(tags)!=set(images.values()):raise ValueError('Unexpected archive image tags')
        if any(not entry.get('RepoTags') for entry in entries):raise ValueError('Untagged archive image')

def support_environment(root, files):
    """从已挂载的客服 Compose 文件定位专属配置，不依赖 shell 或某次发布目录名。"""
    matches=[Path(f) for f in files if Path(f).name=='compose.support.yml']
    if len(matches)!=1:
        raise ValueError('SUPPORT_CONFIG_GATE: missing or ambiguous support compose')
    env=matches[0].parent.parent/'.env.support'
    if (not env.resolve().is_relative_to(root.resolve()) or env.is_symlink()
            or not env.is_file() or env.stat().st_mode & 0o077):
        raise ValueError('SUPPORT_CONFIG_GATE: private support environment required')
    return env

def check_support_config(args, container):
    """只在内存中比对配置，避免发布和回滚时丢失模型凭据或静默切换模型。"""
    resolved=json.loads(command(args+['config','--format','json']))['services']['support']['environment']
    running=dict(v.split('=',1) for v in container['Config']['Env'])
    for key in ('MALL_SUPPORT_API_KEY','MALL_SUPPORT_MODEL','MALL_SUPPORT_ENDPOINT'):
        if not (resolved.get(key) or '').strip() or resolved[key]!=running.get(key):
            raise ValueError('SUPPORT_CONFIG_GATE: verify support configuration before release')

def service_config(project,service):
    prefix='seckill-mall-cloud' if project=='seckill-mall' else project
    container=json.loads(command(['docker','inspect',f'{prefix}-{service}-1']))[0]
    labels=container['Config']['Labels']
    files=labels['com.docker.compose.project.config_files'].split(',')
    root=Path('/opt')/project
    # 上次流水线的镜像override只负责镜像引用，不继承以免每次发布累积-f文件。
    files=[path for path in files if not Path(path).resolve().is_relative_to(Path('/var/lib/project-deploy/releases'))]
    for path in files:
        if not Path(path).resolve().is_relative_to(root.resolve()):raise ValueError('Compose path outside project')
    args=['docker','compose','-p',labels['com.docker.compose.project']]
    env=root/('deploy/.env.stack' if project=='seckill-mall' else '.env')
    args+=['--env-file',str(env)]
    support=project=='seckill-mall' and service=='support'
    if support:
        args+=['--env-file',str(support_environment(root,files))]
    for path in files:args+=['-f',path]
    if support:
        check_support_config(args,container)
    return args,container['Image']

def deploy(project,revision,root=Path('/var/lib/project-deploy')):
    incoming=root/'incoming'/project/revision
    release=root/'releases'/f'{project}-{revision}'
    if release.exists():raise ValueError('Release already attempted; use a new commit or inspect rollback state')
    release.mkdir(parents=True,mode=0o700)
    # 拒绝上传目录内符号链接；复制到root私有目录后才校验并加载镜像。
    directory=os.open(incoming,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        # 先复制小型清单；registry模式不再跨境传输完整Docker归档。
        names=['release.json']
        for name in names:
            fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=directory)
            info=os.fstat(fd)
            limit=1024*1024 if name=='release.json' else 8*1024**3
            if not stat.S_ISREG(info.st_mode) or info.st_size>limit:
                os.close(fd);raise ValueError('Invalid upload file')
            if name=='images.tar.gz' and shutil.disk_usage(root).free<info.st_size*3+2*1024**3:
                os.close(fd);raise ValueError('Insufficient disk space for safe image load')
            with os.fdopen(fd,'rb') as src,open(release/name,'xb') as dst:shutil.copyfileobj(src,dst,1024*1024)
            os.chmod(release/name,0o600)
            if name=='release.json':
                copied=json.loads((release/name).read_text(encoding='utf-8'))
                validate(copied,project,revision)
                if copied.get('transport','bundle')=='bundle':names.append('images.tar.gz')
    finally:os.close(directory)
    manifest=json.loads((release/'release.json').read_text())
    validate(manifest,project,revision)
    registry=manifest.get('transport')=='registry'
    if not registry:
        with open(release/'images.tar.gz','rb') as src:
            digest=hashlib.file_digest(src,'sha256').hexdigest()
        if digest!=manifest['bundle_sha256']:raise ValueError('Bundle checksum mismatch')
        validate_archive(release/'images.tar.gz',manifest['images'])
    if applied_migrations(project)!=manifest['migrations']:
        raise ValueError('SCHEMA_GATE: database differs; validate migrations in staging before enabling this release')
    saved={s:service_config(project,s) for s in SERVICES[project]}
    rollback={s:f'{project}-rollback-{s}:{revision}' for s in SERVICES[project]}
    for service in SERVICES[project]:command(['docker','tag',saved[service][1],rollback[service]])
    if registry:pull_registry(manifest,project,revision)
    else:command(['docker','load','-i',str(release/'images.tar.gz')])
    for s,image in manifest['images'].items():
        command(['docker','image','inspect',image])
    # 加载后由Docker保留镜像；不长期积压第二份大体积归档。
    (release/'images.tar.gz').unlink(missing_ok=True)
    def up(service,image,label):
        override=release/f'{service}-{label}.json'
        config={'image':image,'pull_policy':'never'}
        if project=='learning-workbench' and service=='app':
            config['healthcheck']={'test':['CMD','node','-e',"fetch('http://127.0.0.1:3000/api/health').then(r=>{if(!r.ok)process.exit(1)}).catch(()=>process.exit(1))"],
                'interval':'10s','timeout':'5s','retries':12,'start_period':'20s'}
        override.write_text(json.dumps({'services':{service:config}}))
        os.chmod(override,0o600)
        command(saved[service][0]+['-f',str(override),'up','-d','--no-deps','--no-build','--pull','never','--wait','--wait-timeout','120',service])
    changed=[]
    try:
        for service in SERVICES[project]:
            changed.append(service)
            up(service,manifest['images'][service],'candidate')
        # 保留原Docker健康检查；无healthcheck的worker另检查稳定运行。
        time.sleep(15)
        prefix='seckill-mall-cloud' if project=='seckill-mall' else project
        for service in SERVICES[project]:
            inspected=json.loads(command(['docker','inspect',f'{prefix}-{service}-1']))[0]
            state=inspected['State']
            if inspected.get('RestartCount',0)>0 or not state['Running'] or state.get('Health',{}).get('Status','healthy')!='healthy':raise RuntimeError('Health gate failed')
        (release/'result.json').write_text(json.dumps({'revision':revision,'status':'healthy'}))
    except Exception:
        failures=[]
        for service in reversed(changed):
            try:up(service,rollback[service],'rollback')
            except Exception:failures.append(service)
        (release/'result.json').write_text(json.dumps({'revision':revision,'status':'failed','rollback_failed':failures}))
        raise RuntimeError('Deployment failed; application rollback attempted; inspect private result.json') from None

if __name__=='__main__':
    signal.signal(signal.SIGHUP,signal.SIG_IGN)
    parser=argparse.ArgumentParser();parser.add_argument('project',choices=SERVICES);parser.add_argument('revision');a=parser.parse_args()
    if not re.fullmatch('[0-9a-f]{40}',a.revision):raise SystemExit('Invalid revision')
    # 两个项目共用小内存主机，跨仓库串行部署。
    with open('/var/lock/project-deploy.lock','w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        try:deploy(a.project,a.revision)
        except Exception as error:raise SystemExit(str(error)) from None
        finally:
            archive=Path('/var/lib/project-deploy/releases')/f'{a.project}-{a.revision}'/'images.tar.gz'
            archive.unlink(missing_ok=True)
