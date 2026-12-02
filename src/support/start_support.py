"""客服启动：首次初始化持久知识版本，重启保留已发布版本，再交给Uvicorn。"""
import os
import json
from pathlib import Path
import sys
from knowledge_lifecycle import publish_index,validate,validate_gate,digest


def bootstrap():
    index=Path(os.getenv('MALL_KNOWLEDGE_INDEX','/data/knowledge/current.sqlite'))
    if index==Path('/data/knowledge/current.sqlite') and not os.path.lexists(index):
        publish_index('/app/knowledge.sqlite',index.parent,'/app/knowledge-evaluation.json')
    validate(index)
    if index==Path('/data/knowledge/current.sqlite'):
        metadata=json.loads((index.parent/'releases'/(digest(index)+'.json')).read_text())
        validate_gate(index,metadata['evaluation'])


if __name__=='__main__':
    bootstrap()
    command=sys.argv[1:]
    if not command:raise ValueError('Missing service command')
    os.execvp(command[0],command)
