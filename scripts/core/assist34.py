"""R34 长文辅助。R32 比稿冻结，长文按文体及校准策略路由，原句和带符号数值始终可查。"""
import sys,json,re,functools,hashlib,argparse,collections
from pathlib import Path
import torch as t
import numpy as np
from 特征34 import windows,WIDTH,NAMES,mem,seq,LEX
from net34 import Net34,route
from 交稿检查 import check,paragraphs
from 证据复核 import review as fact_review
Y=Path(__file__).resolve().parent;V=Y.parents[1]/'assets'
def read(p):return json.loads(p.read_text('utf-8-sig'))
@functools.lru_cache(1)
def load():
 f=V/'R34.pt'
 pack=t.load(f,map_location='cpu',weights_only=True);models=[]
 for state in pack['states']:
  m=Net34(WIDTH);m.load_state_dict(state);models.append(m.eval())
 return models,pack['policy']
@t.inference_mode()
def score(g,blocks):
 nets,policy=load();idx=[0,1,2] if g=='E'else [3,4]
 active=[j for j in idx if policy[j]['mix']>0]
 xs=[];meta=[]
 for i,s in enumerate(blocks):
  for start,x in windows(g,s):xs.append(x);meta.append((i,start))
 pred=[]
 for x in t.tensor(np.array(xs)).split(128):
  outputs=[m(x,active)for m in nets]
  p,q=[t.stack(z).mean(0)for z in zip(*outputs)]
  pred.extend(route(p,q,policy).tolist())
 rows=[]
 for i in range(len(blocks)):
  values=[(start,z)for (ii,start),z in zip(meta,pred)if i==ii]
  hits={}
  for j in idx:
   start,value=max([(start,z[j])for start,z in values],key=lambda a:a[1])
   margin=value-policy[j]['threshold']
   hits[NAMES[j]]=dict(复核=bool(margin>=0),距阈值=round(margin,4),句窗起点=start+1,专家占比=policy[j]['mix'])
  rows.append(hits)
 return rows
def inspect(g,txt,fit=False,protect=()):
 ps=paragraphs(txt);guard=check(g,txt,fit,protect)
 spans=[(i,i+1)for i in range(len(ps))]if g=='E'else[(max(0,i-1),min(len(ps),i+3))for i in range(len(ps))]
 samples=['\n'.join(ps[i:j])for i,j in spans]
 pred=score(g,samples);c=collections.Counter();rows=[]
 for (i,j),p in zip(spans,pred):
  for k,v in p.items():
   if v['复核']:c[k]+=1
  rows.append(dict(段号=[i+1,j],诊断=p))
 # Neural alerts never delete or rewrite; rule pass cannot waive a fact error. Keep windows as coordinates.
 words=sorted({w for w in LEX['lex']if w in txt},key=lambda t:(-len(t),t))if g=='E'else []
 status=guard['状态']
 if c and status=='本项通过':status='人工复核'
 supplement=fact_review(txt)if g=='E'else []
 if any(r['处置']=='退回'for r in supplement):status='退回'
 elif supplement and status=='本项通过':status='人工复核'
 return dict(状态=status,新增证据核查=supplement,规则=guard,模型触发窗口=dict(c),窗口=rows,术语命中=words,全文记忆=mem('\n'.join(ps)))
