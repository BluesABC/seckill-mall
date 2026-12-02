#!/usr/bin/env python3
"""已批准30天活跃聊天正文保留策略；只读配置，容器内分批清理，不删确认/工单。"""
import json
import subprocess
import time


def cutoff(now):return int(now)-30*86400


def cleanup_code(before):
    # 上限10万条/次，避免一次长写事务阻塞客服；下次巡检继续处理积压。
    return f'''import json,sqlite3
from maintenance import prune
before={int(before)}
deleted=0
for _ in range(100):
 count=prune('/data/support.sqlite',before,1000)
 deleted+=count
 if count<1000:break
with sqlite3.connect('/data/support.sqlite') as db:
 remaining=db.execute('SELECT count(*) FROM turns WHERE created<?',(before,)).fetchone()[0]
print(json.dumps({{'deleted_turns':deleted,'remaining_expired_turns':remaining,'retention_days':30}}))
'''


if __name__=='__main__':
    from support_job_status import record
    r=subprocess.run(['docker','exec','-i','seckill-mall-cloud-support-1','python','-'],input=cleanup_code(cutoff(time.time())).encode(),capture_output=True)
    if r.returncode:
        record('retention',False)
        print(json.dumps({'event':'support_retention','status':'FAILED'}));raise SystemExit(1)
    result=json.loads(r.stdout)
    record('retention',True)
    print(json.dumps({'event':'support_retention','status':'OK',**result}))
