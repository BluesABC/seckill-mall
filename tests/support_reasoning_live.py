"""隔离环境真实模型Plan、tool_calls及Reflection审计验证。"""
import json
import subprocess
import uuid
from pathlib import Path
import httpx

c=httpx.Client(base_url='http://127.0.0.1:18891',timeout=90)
credentials={'username':'reasoning_'+uuid.uuid4().hex[:10],'password':uuid.uuid4().hex}
c.post('/api/auth/register',json=credentials).raise_for_status()
r=c.post('/api/auth/login',json=credentials);r.raise_for_status();session=r.json()
c.headers['Authorization']='Bearer '+session['token']
r=c.post('/api/support/chat',json={'messages':[{'role':'user','content':'查询我的订单'}]});r.raise_for_status()
assert not r.json().get('error'),r.json()
code="import sqlite3,sys;d=sqlite3.connect('/data/support.sqlite');print(d.execute('SELECT summary FROM agent_runs WHERE owner=? ORDER BY rowid DESC LIMIT 1',(sys.argv[1],)).fetchone()[0])"
trace=json.loads(subprocess.check_output(['docker','exec','seckill-mall-support-lab-support-1','python','-c',code,r.json()['session_id']],text=True))
assert trace['planning']=='model_plan',trace
assert trace['reflection']=='model_reflection',trace
assert trace['observations'][0]['protocol']=='model_tool_calls',trace
assert trace['verified'],trace
Path('tests/reports/wsl/support-reasoning-live.json').write_text(json.dumps(trace,ensure_ascii=False,indent=2))
print('PASS real model plan -> tool_calls -> observation -> model reflection -> verified result')
