"""从公开文档和最终销售PDF构建候选索引，禁止以原销售Markdown冒充PDF来源。"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile

ROOT=Path(__file__).resolve().parents[1]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

def build(destination,pdf):
    """快照输入再提取，保证来源哈希对应实际参与构建的字节。"""
    destination=Path(destination);destination.parent.mkdir(parents=True,exist_ok=True)
    inputs={}
    with tempfile.TemporaryDirectory(prefix='knowledge-source-') as temporary:
        root=Path(temporary);source=root/'corpus';public=source/'public';public.mkdir(parents=True)
        for path in sorted((ROOT/'knowledge/public').rglob('*.md')):
            if path.is_symlink():raise ValueError('SYMLINK_SOURCE_NOT_ALLOWED')
            data=path.read_bytes();relative=path.relative_to(ROOT/'knowledge/public')
            target=public/relative;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
            inputs['public/'+relative.as_posix()]=hashlib.sha256(data).hexdigest()
        if not inputs:raise ValueError('NO_PUBLIC_DOCUMENTS')
        snapshot=root/Path(pdf).name;shutil.copyfile(pdf,snapshot)
        converter=load('knowledge_pdf_import',ROOT/'scripts/import-knowledge-pdf.py')
        extracted=converter.convert(snapshot,source/'sales-pdf.md')
        engine=load('knowledge_build',ROOT/'scripts/knowledge.py')
        engine.build(source,destination)
        return {'index':str(destination),'index_sha256':hashlib.sha256(destination.read_bytes()).hexdigest(),'public_inputs':inputs,'pdf':extracted,'requires_fresh_evaluation':True}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--index',type=Path,required=True)
    parser.add_argument('--pdf',type=Path,default=ROOT/'output/pdf/sales-2026-Q3-demo.pdf')
    args=parser.parse_args();print(json.dumps(build(args.index,args.pdf),ensure_ascii=False,indent=2))
