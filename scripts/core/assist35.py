from pathlib import Path
import sys,os,re,json,hashlib,collections,math,itertools,random
Y=Path(__file__).resolve().parent
V=Y.parents[1]/'assets'
def read(p):return json.loads(p.read_text('utf-8-sig'))
from representation35 import *
from net35 import Net35,t
from 交稿检查 import paragraphs,split,nchar
from 经济复检 import comparisons
from 复核流程 import pstats,extract,apply
import assist34
t.set_num_threads(3)
@functools.lru_cache(1)
def load35():
 s=t.load(V/'R35.pt',weights_only=True,map_location='cpu')
 models=[]
 for state in s['states']:
  net=Net35();net.load_state_dict(state);models.append(net.eval())
 return models,np.asarray([r['th']for r in s['policy']])
@t.inference_mode()
def score(g,ps):
 nets,th=load35();xx=[];ii=[]
 for p in ps:
  for r in spans(g,p):xx.append(r)
  ii.append(len(xx))
 out=[]
 for x in t.tensor(np.array(xx)).split(128):out.append(t.stack([net(x)for net in nets]).mean(0).numpy())
 z=np.concatenate(out)-th
 return np.array([z[i:j].max(axis=0)for i,j in zip([0]+ii,ii)])
def profile(g,s):
 ps=paragraphs(s);st=pstats(ps);idx=[0,4] if g=='E'else[1,2,3]
 z=score(g,ps)
 hits={names[j]:[i+1 for i,a in enumerate(z[:,j])if a>=0]for j in idx}
 focus={names[j]:[int(i)+1 for i in np.argsort(-z[:,j])[:3]if z[i,j]>=0]for j in idx}
 short=st['十字内']/max(st['句数'],1);long=st['超过60字']/max(st['句数'],1)
 if g=='N':
  shortside=st['连续最长']>=5 or (short>.32 and st['段内最长']>=3)
  longside=long>=.075 or st['最长句']>=85
  mode=('两端并存'if shortside and longside else '短句聚集'if shortside else '转念拥挤'if longside else '按局部情境')
 else:mode='经济含义与依据'
 return dict(方向=mode,命中=hits,重点=focus,净分=[{names[j]:round(float(r[j]),4)for j in idx}for r in z],统计=st)
# Prompt only contains editorial actions. Retain evidence at the receiving end, never transfer an audit checklist as prose.
