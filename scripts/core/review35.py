from pathlib import Path
import sys,os,re,json,hashlib,collections,math,itertools,random
Y=Path(__file__).resolve().parent
V=Y.parents[1]/'assets'
def read(p):return json.loads(p.read_text('utf-8-sig'))
from assist35 import *
from decimal import Decimal as Dec
def source(t):return hashlib.sha256(t.encode()).hexdigest()
def tags(s):return re.findall(r'\[\[([A-Z0-9]+)\]\]',s)
def signed(s):return set(re.findall(r'[+\-]?\d+\.\d+%?',s.replace('−','-').replace('－','-')))
def numeric_roles(p,known):
 # A decline expressed as a positive magnitude may be valid. A coefficient is signed.
 out=[];review=[]
 for q in split(p.replace('−','-').replace('－','-')):
  for m in re.finditer(r'(?<![.\d])[+-]?\d+\.\d+%?',q):
   v=m[0];pre=q[max(0,m.start()-30):m.start()]
   magnitude=bool(re.search(r'降幅|收窄|缩小|绝对值|下降|下滑|额外减少|减少|低于|多降|跌幅|降低|升幅|上升|增加|扩大|增幅|提高',pre))
   coefficient=bool(re.search(r'(?:交互项|系数|主项|估计值)(?:均为|分别为|是|为|为正|为负|为正值|为负值|达到)?\s*$',pre))
   if v in known:continue
   if not v.startswith('-')and '-'+v in known and not coefficient:
    if not magnitude:review.append(v)
   else:out.append(v)
 return sorted(set(out)),sorted(set(review))
def hard(p):
 r=[w[0]for w in comparisons(p) if w[0]=='大小关系']
 for x in split(p):
  if re.search('(?:降幅|下降幅度|增幅|减少幅度)(?:达到|为|是|约为)[－−-]',x):r.append('带符号降幅')
  if re.search('(?:安慰剂|随机模拟|虚拟处理).{0,18}(?:也显著为负|方向一致|同样显著|仍为负|均为负|亦维持负向|保持负向|均维持负向)',x):r.append('模拟检验')
  if re.search('(?:未能|不显著|并未|没有|未达到)',x):continue
  if re.search('(?:价差|价格冲击|流动性|成交额)的?(?:变化|下降|增加|上升)?.{0,7}充分证明|证明了.{0,12}机制|能够证明.{0,9}中介',x):r.append('过强机制')
 return sorted(set(r))
def analyze(g,s,protect=(),green=False):
 ps=paragraphs(s);v=profile(g,s);stats=v['统计'];orig=assist34.inspect(g,s,protect=protect)
 alerts=collections.defaultdict(list);manual=[];block=[];z=v['净分']
 def add(i,level,why,task):
  if i in protect:manual.append([i,why]);return
  if why not in [a[1]for a in alerts[i]]:alerts[i].append([level,why,task])
 for i,p in enumerate(ps,1):
  d=stats['明细'][i-1];u=z[i-1]
  if g=='E':
   evidence='突出观察到的变化和比较对象。'
   h=hard(p)
   if h:block.append([i,h]);add(i,20,'数值或证据冲突','回看原表，先核对带符号数值、估计的幅度与比较对象。'+evidence)
   if any(a[0]=='缺差异检验' for a in comparisons(p)):add(i,11,'差异检验','各项显著性应与各自的检验对象对应。')
   old=orig['窗口'][i-1]['诊断']
   if old['多余限定']['复核'] or re.search('需要指出|不能直接|未做.{0,7}检验|不能据此|尚不足|仅限于|谨慎解读|未设三者|仍需注意|据此认定|不宜(?:直接)?比较|不能简单|不能由此|无法据此|有待进一步',p):
    add(i,7,'限定复读','保留会改变结论的证据或分歧，其余篇幅给经济解释。'+evidence)
   elif u['泛化防御']>=0:manual.append([i,'新分支单独提示限定，核对实际分歧'])
   if old['统计复述']['复核']or old['并列括注']['复核']or len(signed(p))>=5:
    add(i,6,'统计密集','合并方向相同的结果，数字用于解释量级或冲突。'+evidence)
   if u['经济含义不足']>=0 and re.search('系数|交互|显著|估计结果|回归|降幅差异',p):
    add(i,5+min(2,u['经济含义不足']),'经济解释',evidence)
   if re.search(r'\d\*{1,3}',p):add(i,9,'显著星号','把显著性融入解释，正文不搬运星号及逐列数字。'+evidence)
  else:
   if d['完全对话']or d['句数']<2 or nchar(p)<35:continue
   if d['段内最长']>=4 or (d['段内最长']>=3 and u['连续截句']>=0)or d['疑问']>=4:
    add(i,7+d['段内最长']/3,'连续切断','同一念头不要反复询问，让人物的下一步行动接住转念，保留有用的短停顿。')
   if d['最长句']>=85 or (d['最长句']>=55 and u['长句挤压']>=0 and d['长逗号链']>=4):
    add(i,6+min(4,d['最长句']/45),'长句堆叠','抓住人物改变主意的瞬间自然换气，给真正改变判断的动作留出位置。')
   if u['叙事冗余']>=0 and nchar(p)>=70:add(i,6+min(2,u['叙事冗余']),'详略复读','从人物目的看这段。合并重复反应，留下改变其选择的细节。')
   if nchar(p)>310 and d['句数']>=6:add(i,6,'段落负担','挑出真正的转折，略写过场和没有后果的动作。')
  if re.search('审稿|校验|题目要求|复核要求|模型指令|本段需要|写作规范|不可虚构|改写要求|核查清单',p):add(i,15,'编辑指令泄漏','只留本段叙述。')
 if g=='N':
  for t1 in stats['长串']:
   if t1['段落'][0]!=t1['段落'][1]:manual.append([t1['段落'],'跨段复读，判断是不是转折'])
  if stats['字数']>2250:
   for i in sorted(range(1,len(ps)+1),key=lambda i:-nchar(ps[i-1]))[:3]:
    if nchar(ps[i-1])>165:add(i,5,'篇幅','优先压缩重复交代的心理和动作。')
 rank=sorted(alerts,key=lambda i:(-max(x[0]for x in alerts[i]),-len(alerts[i]),i))
 return dict(档案=v,旧模型=orig['模型触发窗口'],退回=block,待复读=manual,动作={str(i):alerts[i]for i in rank},文本摘要=source(s),体裁=g,专用表=green,保护段=list(protect))
def revise(s,r,idx):
 ps=paragraphs(s);g=r['体裁']
 assert source(s)==r['文本摘要']and set(idx)<=set(map(int,r['动作']))and not(set(idx)&set(r['保护段']))
 msg='''这是一次同作者定点返修。只输出下列目标编号的完整替换段，各占一行，每行以【数字】开头。前后文字仅供参考，不要重写。若该段已经适当，原样返回。同一段号只交一段。无标题，无解释，无标记以外的内容。只读，不访问文件和网络。\\n'''
 if g=='E':
  msg+='中文经济学期刊正文。用经济活动解释估计含义，保留原有关键数据、指标定义、比较组、组间差异、不显著和相反结果。避免逐列复述和方法声明，不把编辑意见写入正文。\\n'
 else:
  msg+='沿用原稿的叙述视角与人称。原有的时序、人物认知与误判、物件归属、话语、情感方向和叙述人不变。让人物的动作和眼前情境带出转念。篇幅随情节轻重安排。\\n'
 for i in sorted(idx):
  actions0=[z[2]for z in sorted(r['动作'][str(i)],reverse=True)]
  msg+='前文　'+(ps[i-2][-22:]if i>1 else'开篇')+'\\n【'+str(i)+'】'+ps[i-1]+'\\n后文　'+(ps[i][:22]if i<len(ps)else'结束')+'\\n'+actions0[0]+'\\n'
 return msg.replace('\\n','\n')
