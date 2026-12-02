"""保存知识验收结果，覆盖当前视图前按内容哈希归档历史证据。"""
import hashlib
import json
from pathlib import Path

def save_report(path,report):
    path=Path(path)
    if path.exists():
        previous=path.read_bytes();checksum=hashlib.sha256(previous).hexdigest()
        archive=path.parent/'knowledge-history';archive.mkdir(exist_ok=True)
        historical=archive/(path.stem+'-'+checksum+'.json')
        if not historical.exists():historical.write_bytes(previous)
    temporary=path.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    temporary.replace(path)
