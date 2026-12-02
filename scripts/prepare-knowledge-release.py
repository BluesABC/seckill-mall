"""复制已评测的同一索引和评测文件供镜像构建；不包含模型密钥。"""
import argparse,json,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src/support'))
from knowledge_lifecycle import validate_gate
p=argparse.ArgumentParser();p.add_argument('--index',type=Path,required=True);p.add_argument('--evaluation',type=Path,required=True);p.add_argument('--output',type=Path,default=ROOT/'deploy/knowledge-release');a=p.parse_args()
report=json.loads(a.evaluation.read_text(encoding='utf-8'));validate_gate(a.index,report,model=report['model'])
a.output.mkdir(parents=True,exist_ok=True)
shutil.copyfile(a.index,a.output/'knowledge.sqlite');shutil.copyfile(a.evaluation,a.output/'knowledge-evaluation.json')
print(json.dumps({'prepared':True,'model':report['model'],'index_sha256':report['artifacts']['index.sqlite']}))
