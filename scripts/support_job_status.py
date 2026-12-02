"""备份/清理任务的持久运行元数据，不含任何业务内容。"""
import json
import os
from pathlib import Path
import time


def record(job,success,directory=Path('/var/lib/seckill-mall-support-health'),now=None):
    if job not in ('backup','retention','knowledge-quality'):raise ValueError('INVALID_JOB')
    now=time.time() if now is None else now
    directory.mkdir(mode=0o755,parents=True,exist_ok=True)
    path=directory/(job+'.json')
    previous=json.loads(path.read_text()) if path.exists() else {}
    result={'last_attempt':now,'status':'OK' if success else 'FAILED','last_success':now if success else previous.get('last_success',0)}
    temporary=path.with_suffix('.tmp');temporary.write_text(json.dumps(result));os.chmod(temporary,0o644);temporary.replace(path)
