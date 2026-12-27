from pathlib import Path
import sys,os,re,json,hashlib,collections,math,itertools,random
Y=Path(__file__).resolve().parent
V=Y.parents[1]/'assets'
def read(p):return json.loads(p.read_text('utf-8-sig'))
"""R35 local post-writing loop, accepts UTF-8 lines. No network calls. The authoring model is a separate explicit step."""
from review35 import *
import argparse
def make_packet(g,s,limit=4,green=False,protect=(),review=None):
 v=analyze(g,s,protect=protect,green=green)
 if review:
  assert not(set(review)&set(protect))
  for i,a in review.items():
   assert 1<=i<=len(paragraphs(s))
   v['动作'].setdefault(str(i),[]).append([15,'主控补充',a])
  v['主控补充']=review
 rank=sorted(v['动作'],key=lambda i:-max(w[0]for w in v['动作'][i]))
 selected=[]
 for k in rank:
  if len(selected)>=limit:break
  ns=sorted(selected+[int(k)])
  if len(revise(s,v,ns))<3990:selected=ns
 v['目标']=selected;v['其余警报']=[int(i)for i in rank if int(i)not in selected]
 v['给执笔者']=revise(s,v,selected)if selected else ''
 return v
def risk(p):
 return dict(不显著=bool(re.search('不显著|未.{0,6}显著|未能拒绝|未通过|包含零|均含零',p)),反向=bool(re.search('分歧|不一致|相反|不相同|相异|反转|排序不同|截然不同|有别|逆转|却指向',p)))
def validate(s,b,reply):
 if source(s)!=b['文本摘要']:raise ValueError('底稿已变化')
 if not b['目标'] or set(b['目标']) & set(b['保护段']):raise ValueError('范围无效')
 g=b['体裁'];ed=extract(reply,b['目标']);orig=paragraphs(s)
 if not all(len(split(p))for p in ed.values()):raise ValueError('空句')
 trial=apply(s,ed);r=analyze(g,trial,b['保护段'],b['专用表'])
 ok={};report={}
 for i,p in ed.items():
  o=orig[i-1];why=[];look=[];ob=b['档案']['统计']['明细'][i-1];nb=r['档案']['统计']['明细'][i-1]
  if hard(p)and g=='E':why+=hard(p)
  if re.search(r'【\d+】|审校|返修要求|联调|校核要求|本段任务|局改|按照?提示|核对清单|原表未做|原表未提供|主控|编辑要求|此处应当',p):why.append('编校语言')
  if g=='E':
   extra=signed(p)-signed(o)
   if extra:look.append('新小数待查'+str(sorted(extra)))
   for key,hit in risk(o).items():
    if hit and not risk(p)[key]:look.append('确认保留'+key)
   if any(t in p for t in ['1%','5%','10%'])and set(re.findall(r'\d+%',p))-set(re.findall(r'\d+%',o)):look.append('补充了百分数')
   for w in ('组间','合并模型','模拟','标准差','未匹配'):
    if w in o and w not in p:look.append('对应信息'+w)
  else:
   if nb['段内最长']>=4 and nb['段内最长']>ob['段内最长']:look.append('核对新增短句的停顿用途')
   if nb['最长句']>=85 and nb['最长句']>ob['最长句']:look.append('新增长句是否承载连续观察或铺陈')
   if nchar(p)>nchar(o)*1.45:look.append('段落明显扩写')
   for w in b.get('奖励依据',{}).get('锚点',[]):
    if w in o and w not in p:look.append('细节复核'+w)
  for name,val in r['档案']['净分'][i-1].items():
   before=b['档案']['净分'][i-1][name]
   if val>=0 and before<0:look.append('新提示'+name)
  if p==o:look.append('原样返回')
  if str(i) in r['动作']:look.append('仍有提示'+','.join(t[1]for t in r['动作'][str(i)]))
  if not why and not look:ok[i]=p
  report[i]=dict(阻断=why,待核=look,旧=b['档案']['净分'][i-1],新=r['档案']['净分'][i-1])
 after=apply(s,ok)
 return dict(结果=report,自动候选段=list(ok),全收时检查=r,局部保留后检查=analyze(g,after,b['保护段'],b['专用表'])),trial,after
