"""持久任务状态失败不覆盖最后成功时间。"""
import importlib.util
import json
from pathlib import Path
spec=importlib.util.spec_from_file_location('job_status',Path(__file__).parents[1]/'scripts/support_job_status.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def test_failure_preserves_durable_last_success(tmp_path):
    module.record('backup',True,tmp_path,1000)
    module.record('backup',False,tmp_path,1100)
    state=json.loads((tmp_path/'backup.json').read_text())
    assert state=={'last_attempt':1100,'last_success':1000,'status':'FAILED'}
