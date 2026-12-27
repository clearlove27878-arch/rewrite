from pathlib import Path
import sys,os,re,json,hashlib,collections,math,itertools,random
Y=Path(__file__).resolve().parent
V=Y.parents[1]/'assets'
def read(p):return json.loads(p.read_text('utf-8-sig'))
"""自动识别初稿的局部问题，允许执笔者跨越机械单行边界返修。
本地执行，不联网，不覆盖源稿。Word中表图须与纯文本的[[Tn]]标签另外对照。
"""
from scene35 import *
from reward35 import gain,weights
def auto_split(ps,protect):
 # Dynamic programming: prefer actual shifts of time, action or point of view over uniform slicing.
 n=len(ps);cuts=[];frozen=[];cost=[1e9]*(n+1);last=[0]*(n+1);cost[0]=0
 lengths=[nchar(x)for x in ps]
 for r in range(1,n+1):
  total=0
  for l in range(r-1,max(-1,r-29),-1):
   total+=lengths[l]
   if r-l>=2 and any(l<i<=r for i in protect):break
   if r-l>1 and total>260:break
   penalty=1.7+max(0,70-total)/25+max(0,total-200)/55
   if r in protect:penalty=0
   if r<n:
    start=ps[r]
    if re.match('第二天|半夜|夜里|那天|昨天|天亮|天黑|直到|后来|过了|当天|这时|忽然|再后来|三天后|上一次|等到|刚才|临出门|回到|那一刻|没过|那年|到了|从那天|那时候|原先|不久|起初|最初',start):penalty-=1.8
    elif re.match('可|但|等|转身|隔了|我刚|我把|我站|我想起',start):penalty-=.52
    if ps[r-1][-1:]in '：，、'or start[:1] in '，、”':penalty+=6
    if ps[r-1].endswith(('？','?'))and len(start)<11:penalty+=1.8
    if ps[r-1].endswith(('。','！','？”','。”'))and re.match('“|「',start):penalty-=.2
   if cost[l]+penalty<cost[r]:cost[r]=cost[l]+penalty;last[r]=l
 j=n
 while j>0:cuts.append(j);j=last[j]
 cuts.reverse()
 frozen=[i for i,(l,r)in enumerate(zip([0]+cuts[:-1],cuts),1)if r-l==1 and r in protect]
 return cuts,frozen
def prepare_base(g,s,limit=4,green=False,protect=(),cuts=None,detail=None):
 ps=paragraphs(s);stat=pstats(ps)
 if any(i<=0 or i>len(ps)for i in protect):raise ValueError('保护行号越界')
 clustered=(g=='N'and len(ps)>=10 and stat['独句段']/len(ps)>.55 and stat['十字内']/max(1,stat['句数'])>.24 and not tags(s))
 if clustered and not cuts:cuts,keep=auto_split(ps,set(protect))
 elif cuts:
  if g!='N'or tags(s):raise ValueError('不能跨越表图重新分组')
  keep=[i for i,(l,r)in enumerate(zip([0]+cuts[:-1],cuts),1)if any(l<k<=r for k in protect)]
 if not cuts:
  b=make_packet(g,s,limit,green,protect,detail)
  b['原始摘要']=source(s);return b
 text,v=scenes(s,cuts,keep,detail)
 idx=v['目标'][:limit];chunks=paragraphs(text)
 if len(v['目标'])>limit or len(v['给执笔者'])>4100:
  ix=[]
  for j in idx:
   if len(revise(text,v,ix+[j]))<3880:ix.append(j)
  v['目标']=ix;v['给执笔者']=revise(text,v,ix)if ix else''
 v['原始行保护']=list(protect);v['原始统计']={k:u for k,u in stat.items()if k not in ['长串','明细']}
 v['其余警报']=[int(k)for k in v['动作']if int(k)not in v['目标']]
 return v
def receive_base(s,b,reply):
 if source(s)!=b['原始摘要']:raise ValueError('原稿版本不符')
 if '场景范围' not in b:return validate(s,b,reply)
 ps=paragraphs(s);bounds=b['场景范围']
 text='\n'.join(''.join(ps[l:r])for l,r in bounds)
 data,_,_=validate(text,b,reply)
 edits=extract(reply,b['目标'])
 def build(keys):
  final=[]
  for i,(l,r)in enumerate(bounds,1):
   if i in keys:final.append(edits[i])
   else:final.extend(ps[l:r])
  return '\n\n'.join(final)
 raw=build(edits);after=build(data['自动候选段'])
 data['保持未改行后的统计']=pstats(paragraphs(after))
 return data,raw,after
def prepare35(g,s,limit=4,green=False,protect=(),cuts=None,detail=None,anchors=(),history=()):
 if any(a not in s for a in anchors):raise ValueError('保护的关键内容未在底稿找到')
 b=prepare_base(g,s,limit,green,protect,cuts,detail)
 risk,w,prior=weights(g,s,history)
 b['奖励依据']=dict(初稿风险=risk,权重=w,历史系数=prior,锚点=anchors)
 taxonomy={'连续切断':'连续短句','多行碎句':'切段过密','长句堆叠':'长句拥挤','详略复读':'详略复读','段落负担':'详略复读','经济解释':'缺少经济解释','统计密集':'报数过密','显著星号':'报数过密','限定复读':'防御性复读'}
 def rank(k):
  return max(level*(1+1.5*w.get(taxonomy.get(name,''),0)) if level<10 else level+10 for level,name,_ in b['动作'][k])
 slots=[int(i)for i in sorted(b['动作'],key=rank,reverse=True)]
 b['优先顺序']=slots
 if '场景范围'not in b:
  sel=[]
  for i in slots:
   if len(sel)>=limit:break
   if len(revise(s,b,sorted(sel+[i])))<3870:sel.append(i)
  b['目标']=sorted(sel);b['给执笔者']=revise(s,b,b['目标'])if sel else''
 else:
  ps=paragraphs(s);text='\n'.join(''.join(ps[l:r])for l,r in b['场景范围'])
  sel=[]
  for i in slots:
   if len(sel)>=limit:break
   if len(revise(text,b,sorted(sel+[i])))<3870:sel.append(i)
  b['目标']=sorted(sel);b['给执笔者']=revise(text,b,b['目标'])if sel else''
 b['其余警报']=[i for i in slots if i not in b['目标']]
 if b['给执笔者']and anchors:
  b['给执笔者']+='\n原有关键动作或用语请保留，不要自行增补到其他段。'+'、'.join(anchors)
 return b
def receive35(s,b,reply):
 data,trial,after=receive_base(s,b,reply)
 if '奖励依据'in b:
  spec=b['奖励依据'];g=b['体裁']
  for key,tv in [('返修稿',trial),('自动候选',after)]:
   v=gain(g,s,tv,green=b['专用表'],anchors=spec['锚点'],locked=spec)
   data[key+'动态复核']=v
  reward=data['自动候选动态复核']
  if reward['阻断']or reward['需复读']or reward['原始变化']<=0:
   data['暂缓采用段']=data['自动候选段'];data['自动候选段']=[];after=s
   data['提示']='待复读。底稿仍可能带有原始问题。'
 return data,trial,after
