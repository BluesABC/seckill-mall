"""固定问题集检索评测；不调用模型，负例误命中与Recall分别统计。"""
import argparse,json,time
from pathlib import Path
from knowledge import build,search,ROOT
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--index',type=Path,default=ROOT/'build/wsl/knowledge-eval.sqlite');a=p.parse_args()
build(ROOT/'knowledge',a.index)
rows=[]
for line in (ROOT/'tests/knowledge/evaluation.jsonl').read_text(encoding='utf-8').splitlines():
 case=json.loads(line);start=time.perf_counter();hits=search(a.index,case['query'],internal=case['role']=='ADMIN',include_demo=case['include_demo'],period=case['period'],limit=5)
 ranks=[i+1 for i,x in enumerate(hits) if (case['expected_section'] and x['section']==case['expected_section']) or (case['expected_document'] and x['id']==case['expected_document'])]
 rows.append({**case,'hit':bool(ranks),'rank':min(ranks) if ranks else None,'returned':len(hits),'sections':[x['section'] for x in hits],'elapsed_ms':round((time.perf_counter()-start)*1000,3)})
summary={}
for split in ('dev','test'):
 group=[x for x in rows if x['split']==split];positive=[x for x in group if x['answerable']];negative=[x for x in group if not x['answerable']]
 summary[split]={'positive':len(positive),'negative':len(negative),'recall_at_5':sum(x['hit'] for x in positive)/len(positive),'negative_hit_rate':sum(x['returned']>0 for x in negative)/len(negative),'mrr':sum(1/x['rank'] if x['rank'] else 0 for x in positive)/len(positive)}
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps({'label_origin':'AI-authored seed questions grounded in repository sources; not independent human certification','summary':summary,'cases':rows},ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(summary))
