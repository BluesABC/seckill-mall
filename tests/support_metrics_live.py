"""容器内真实HTTP指标采集验证，不向公网开放指标。"""
import subprocess
from pathlib import Path
code="import urllib.request; print(urllib.request.urlopen('http://localhost:8090/metrics').read().decode())"
r=subprocess.run(['docker','exec','seckill-mall-support-lab-support-1','python','-c',code],capture_output=True,text=True,check=True)
assert 'mall_support_requests_total' in r.stdout
for stage in ('request','queue','model','tool'):
    assert f'mall_support_stage_seconds_count{{stage="{stage}"}}' in r.stdout
Path('tests/reports/wsl/support-metrics-real.prom').write_text(r.stdout)
print('PASS container HTTP metrics scrape')
