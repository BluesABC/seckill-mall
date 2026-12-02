"""只读云端迁移核对；连接凭据仅由容器内环境使用，不输出或落盘。"""
import hashlib
import json
import shlex
import subprocess
from pathlib import Path

remote=r'''
import json,subprocess
command='MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql -uroot -N -B "$MYSQL_DATABASE" -e "SELECT version,sha256 FROM schema_migrations ORDER BY version"'
r=subprocess.run(['docker','exec','seckill-mall-cloud-mysql-1','sh','-c',command],capture_output=True,text=True)
if r.returncode:raise RuntimeError('read-only migration query failed')
print(json.dumps([line.split('\t') for line in r.stdout.splitlines()]))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=10','root@1.12.76.148','python3 -c '+shlex.quote(remote)],capture_output=True,text=True,check=True)
applied=dict(json.loads(r.stdout))
files={p.stem:hashlib.sha256(p.read_text(encoding='utf-8').encode()).hexdigest() for p in Path('scripts/sql').glob('*.sql')}
result={'applied_versions':list(applied),'missing_versions':sorted(set(files)-set(applied)),'checksum_mismatches':[name for name,digest in applied.items() if name in files and files[name]!=digest]}
Path('tests/reports/SUPPORT-cloud-migrations.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result))
assert not result['checksum_mismatches'],'historical migration mismatch'
