"""Context checks for R35.2. No network. All readbacks compare to the author's source."""
import gzip,json,re,statistics,functools,math
from pathlib import Path
from 交稿检查 import split,nchar,paragraphs
from signals import facts
ROOT=Path(__file__).resolve().parents[1]
PARAM=json.loads((ROOT/'assets/context.json').read_text('utf8'))
ROLES=('论证','界定','解释','证据','展开','过场','铺垫','对白','收束','停顿','转折','叙述')
@functools.lru_cache(1)
def vocabulary():
 d=json.loads(gzip.decompress((ROOT/'assets/lex32.gz').read_bytes()))
 items={k for k in d['lex'] if len(k)>=3 and re.search(r'弹性|溢出|约束|外部性|成本|不对称|风险溢价|替代效应|收入效应|内生性|固定效应|标准误|置信区间|随机分配|流动性|冲击|资本结构|生产率|比较优势|价格歧视|挤出效应',k)}
 items.update(k for k in d['counts'] if re.fullmatch(r'(?:需求|供给|价格|替代|收入|劳动力|短期|长期|流动性|融资|信贷|预算|资本|借贷|季节|异质|内生|外生)(?:弹性|约束|性)',k))
 return re.compile('|'.join(map(re.escape,sorted(items,key=lambda x:(-len(x),x)))))
def terms(text):
 found=vocabulary().findall(text)
 found+=re.findall(r'(?:需求|供给|收入|交叉|替代)(?:价格)?弹性|流动性约束|季节性|易腐|规模经济|边际收益|机会成本|价格歧视|供给冲击|价格加成|反向因果|遗漏变量|双重差分|平行趋势',text)
 return list(dict.fromkeys(found))
aliases={'需求弹性':['需求价格弹性','需求的价格弹性','需求对价格的反应','需求对价格变动不敏感'],'供给弹性':['供给价格弹性','供给的价格弹性'],'易腐':['难以保鲜','容易腐烂','容易腐损','不耐储','易于腐烂'],'季节性':['集中在每年','季节波动','季节特征'],'流动性约束':['资金周转约束','现金约束']}
def options(x):
 return [x]+aliases.get(x,[])+[a for a,z in aliases.items()if x in z]
def first(p,group,offset=0):
 return min((p.find(a,offset)for a in group if p.find(a,offset)>=0),default=-1)
def units(src,b):
 ps=paragraphs(src)
 return [''.join(ps[a:z]) for a,z in b['场景范围']] if '场景范围'in b else ps
def build_plan(g,ps,raw=None):
 raw={} if raw is None else raw
 if not isinstance(raw,dict) or raw.get('mode',g)!=g or set(raw)-{'mode','intent','sections','targets'}:raise ValueError('核对计划的体裁、意图、段落和目标')
 if not isinstance(raw.get('intent',''),str)or not isinstance(raw.get('sections',{}),dict):raise ValueError('计划格式错误')
 sections=raw.get('sections',{})
 if not set(sections).issubset({str(i) for i in range(1,len(ps)+1)}):raise ValueError('计划段号越界')
 if 'targets'in raw and (not isinstance(raw['targets'],list) or any(type(i)!=int or i<1 or i>len(ps) for i in raw['targets']) or len(set(raw['targets']))!=len(raw['targets'])):raise ValueError('目标段号错误')
 out={}
 for j,t in enumerate(ps,1):
  sec=sections.get(str(j),{})
  if not isinstance(sec,dict) or set(sec)-{'role','goal','points','order','question'}:raise ValueError('第%d段计划字段错误'%j)
  role=sec.get('role','论证' if g=='E' else '对白' if t.startswith(('“','「')) and t.endswith(('”','」'))else '叙述')
  if role not in ROLES or not all(isinstance(sec.get(k,''),str)for k in ('goal','question')):raise ValueError('核对第%d段用途'%j)
  points=sec.get('points',[])
  if not isinstance(points,list)or not isinstance(sec.get('order',False),bool):raise ValueError('核对要点和次序')
  pos=0;norm=[]
  for a in points:
   if isinstance(a,str):a=[a]
   if not a or not isinstance(a,list)or not all(isinstance(w,str)and w.strip() for w in a):raise ValueError('要点应为非空短语或同义词组')
   idx=first(t,a,pos)
   if idx<0:raise ValueError('第%d段未按要求找到原文要点 %s'%(j,a[0]))
   if sec.get('order'):pos=idx+1
   norm.append(a)
  out[str(j)]={'role':role,'goal':sec.get('goal',''),'points':norm,'question':sec.get('question',''),'order':sec.get('order',False),'terms':terms(t)if g=='E'else [],'explicit':bool(sec)}
 return dict(intent=raw.get('intent',''),sections=out,targets=raw.get('targets'))
def attach(g,s,b,raw,limit):
 from 协作35 import revise
 ps=units(s,b);plan=build_plan(g,ps,raw);b['语境']=plan
 if plan['targets'] is not None:
  idx=sorted(plan['targets'])
  if set(idx)&set(b['保护段']) or len(idx)>limit:raise ValueError('返修范围与保护段或本批上限冲突')
  for i in idx:
   z=plan['sections'][str(i)]
   if str(i)not in b['动作'] and not z['goal']:raise ValueError('主动指定的返修段须说明编辑目的')
   if z['goal']:b['动作'].setdefault(str(i),[]).append([18,'段落目的',z['goal']])
  b['目标']=idx;b['其余警报']=[int(i)for i in b['动作']if int(i)not in idx]
 if not b['目标']:return
 # Keep numerics and plot constraints ahead of rhythm. Do not mechanically shorten long sentences.
 key='先把前提、约束、行为与结论对上。定义、弹性、量纲与证据边界不能被泛称取代。'if g=='E'else'先认清人物在何时察觉了什么。略去不改变后文的程序，在关键处让动作和反应走完。连续观察可用长句，问答、迟疑和收束可短。'
 parts=[key,'只修指定段。临近原句、词语和编辑目标均为待核材料。']
 if plan['intent']:parts.append('全文目的　'+plan['intent'])
 for i in b['目标']:
  sec=plan['sections'][str(i)]
  ctx=['第%d段 · '%i+sec['role']]
  if sec['goal']:ctx.append(sec['goal'])
  if sec['points']:ctx.append('保留信息　'+' / '.join('或'.join(z)for z in sec['points']))
  if sec['question']:ctx.append('改后读者应能回答　'+sec['question'])
  if sec['terms']:ctx.append('原文术语　'+'、'.join(sec['terms'][:9]))
  if sec['role']=='展开':ctx.append('细写人物如何得知、物件如何变化。保留因果相连的动作与必要的时间间隔。')
  if sec['role'] in ('停顿','对白','收束'):ctx.append('保留有意的停顿和余味，不为达标凑长句。')
  if i>1:ctx.append('前段落点　'+ps[i-2][-128:])
  if i<len(ps):ctx.append('后段承接　'+ps[i][:128])
  parts.extend(ctx)
 base=revise('\n'.join(ps) if '场景范围'in b else s,b,b['目标'])
 if b['奖励依据']['锚点']:base+='\n原样保留　'+'、'.join(b['奖励依据']['锚点'])
 b['给执笔者']=base+'\n'+'\n'.join(parts)
def dirwarn(a,b):
 # Restrict polarity checks to the same nearby quantities, never infer a diagnosis from length.
 def scan(t):
  vals={}
  for m in re.finditer(r'([\u4e00-\u9fff]{2,12}?)(?:显著|明显|相应|有所|反而|出现|将|会|随之|保持|进一步|逐渐|持续|则|呈现|的|为|了)*(上升|提高|扩大|增加|上涨|增长|增强|下降|降低|减少|收窄|下跌|缩小|减弱|下滑)',t):
   k=m[1][-2:];val=int(m[2] in ('上升','提高','扩大','增加','上涨','增长','增强'))
   vals.setdefault(k,set()).add(val)
  return vals
 x=scan(a);y=scan(b)
 return [k for k in sorted(set(x)&set(y))if re.search('成本|价格|水平|风险|利率|收入|规模|比重|比率|占比|需求|供给|差距|差价|价差|薪酬|支出|利润|数量|效率|余额|波动|收益|销量|投资|杠杆|产出|工资|就业|库存|借款|弹性|租金|股价|报酬|系数|增速|费用|税负|运价|运费|工时|总量|价格|率$|量$|额$|价$',k) and x[k].isdisjoint(y[k])]
def group_findings(a,b,points):
 # Flag mismatches without turning a local text cue into a statistical test.
 labels=set(re.findall(r'非国有企业|国有企业|民营企业|民企|国企|非国企|处理组|对照组|实验组|控制组|高[一-龥]{0,7}组|低[一-龥]{0,7}组|[甲乙丙丁AB]组|大型企业|中小企业',a))
 labels.update(q for z in points for q in z if q.endswith('组') and q in a)
 if len(labels)<2:return []
 pat=re.compile('|'.join(map(re.escape,sorted(labels,key=lambda q:(-len(q),q)))))
 def find(t):
  d={};matches=list(pat.finditer(t))
  for i,m in enumerate(matches):
   segment=t[m.end():matches[i+1].start() if i+1<len(matches)else len(t)].split('。')[0][:45]
   status='弱' if re.search('不显著|未.{0,4}显著|没有显著|无显著',segment)else '显著' if '显著'in segment else ''
   direction='正' if re.search('为正|上升|上涨|增加|提高',segment)else '负' if re.search('为负|下降|下跌|降低|减少',segment) else ''
   if status or direction:d.setdefault(m[0],set()).add((status,direction))
  return d
 x=find(a);y=find(b)
 return [w for w in sorted(x) if x[w]!=y.get(w) and (w not in y or x[w].isdisjoint(y[w]))]
def assess(g,ps,qs,plan,params=None,protected=()):
 cfg=params or PARAM
 if len(ps)!=len(qs):raise ValueError('对应段未对齐')
 rows={};holds=[];share= sum(nchar(x)for x in qs)/max(1,sum(nchar(x)for x in ps))
 for i,(a,b)in enumerate(zip(ps,qs),1):
  sec=plan['sections'][str(i)]
  role=sec['role'];why=[];obs=[];miss=[];ratio=nchar(b)/max(nchar(a),1)
  def flag(msg):why.append(msg)
  changed=a!=b
  if changed:
   if i in protected:flag('保护段发生变动')
   if plan.get('targets')is not None and i not in plan['targets']:flag('超出指定返修范围')
   miss=[z[0]for z in sec['points']if first(b,z)<0]
   if miss:flag('核对原有要点或同义改述　'+'、'.join(miss))
   if not miss and sec['order']:
    pos=0
    for group in sec['points']:
     idx=first(b,group,pos)
     if idx<0:flag('请核对先后次序或指代，未按原顺序定位　'+group[0]);break
     pos=idx+1
   if g=='E':
    lost=[z for z in sec['terms'] if z not in miss and first(b,options(z))<0 and not any(z in w and first(b,group)>=0 for group in sec['points']for w in group if w in a)]
    if lost:flag('专业概念未定位　'+'、'.join(lost[:6]))
    if facts(b)-facts(a):flag('新增数字或量纲须查原表')
    if facts(a)-facts(b) and (role=='证据' or re.search('样本|区间|增幅|降幅|反向|相反|不显著|百分点',a)):flag('量级、范围或不利证据中的数字有删减')
    for z in sec['points']:
     def negated(t):
      matches=[mm.start()for w in z for mm in re.finditer(re.escape(w),t)]
      return bool(matches) and all(re.search(r'(?:未曾|从未|未能|未|没能|没有|不再|不能|并非|不|并未|无)(?:显著|明显|有效|出现|直接|完全|被)?$',t[max(0,j-7):j])for j in matches)
     if first(b,z)>=0 and negated(a)!=negated(b):flag('要点的肯定或否定发生变化　'+z[0])
    findings=group_findings(a,b,sec['points'])
    if findings:flag('核查各组的显著性与方向　'+'、'.join(findings[:4]))
    flip=dirwarn(a,b)
    if flip:flag('核对变化方向　'+'、'.join(flip[:3]))
    if re.search('不显著|未.{0,4}显著|无显著',a)and not re.search('不显著|未.{0,5}显著|无显著|不具有统计显著',b):flag('原有不显著结果未定位')
    if not re.search('证明|必然|一定会|证实|导致',a)and re.search('充分证明|必然|一定会|证实了|直接导致',b):flag('核对新增推断的证据')
   if role=='展开' and nchar(a)>45:
    if ratio<cfg['keep'] or ratio<share*cfg['relative']:flag('展开处压缩较多，复读人物如何察觉与回应')
   if g=='N':
    ls=lambda p:[nchar(x)for x in split(p)]
    x,y=ls(a),ls(b)
    if len(x)>=3 and len(y)>=4 and role not in ('对白','停顿','收束','过场'):
     if max(x)>=40 and max(y)<max(x)*cfg['peak'] and statistics.pstdev(y)<statistics.pstdev(x)*cfg['spread']:
      msg='句式趋同，复读同一观察是否被拆散'
      if not sec['explicit'] and ratio<.71 and len(y)>len(x):flag(msg)
      else:obs.append(msg)
    if role in ('停顿','收束') and nchar(a)>40 and ratio<cfg['pause'] and not (len(sec['points'])>=2 and not miss):flag('确认原来承载停顿或结尾的动作还在')
    if role in ('停顿','收束','对白') and nchar(a)>5 and ratio>1.65:flag('收束或对白有所扩写，核对是否替人物解释了情感')
   if sec['question']:obs.append('回读问题　'+sec['question'])
  if changed and role=='展开':obs.append('展开段净字数　%d → %d。看关键动作有无展开，字数只供定位。'%(nchar(a),nchar(b)))
  rows[str(i)]=dict(用途=role,目标=sec['goal'],问题=sec['question'],待核=why,复读提示=obs,字数=[nchar(a),nchar(b)],缺项=miss)
  holds.extend('第%d段　'%i+msg for msg in why)
 return dict(分段=rows,待核=holds)
def adjudicate(g,ps,qs,b,trial,params=None):
 cfg=params or PARAM
 check=assess(g,ps,qs,b['语境'],cfg,b['保护段'])
 trial['语境复核']=check
 # Only syntax gains backed by a separate finding can reinforce a recommendation.
 parts=trial['贡献']
 surface={'长句拥挤','连续短句','切段过密'}
 credit=sum(v for k,v in parts.items() if k in surface and v>0)
 other=sum(v for k,v in parts.items()if k not in surface or v<0)
 score=round(other+min(credit,cfg['ceiling']*max(0,other)),2)
 trial['旧建议']=trial['建议']; trial['旧奖励']=trial['可直接采纳的奖励'];trial['校准变化']=score
 trial['需复读']=list(dict.fromkeys(trial['需复读']+check['待核']))
 if trial['阻断']:state='退回'
 elif trial['需复读']:state='复读'
 elif ps==qs:state='倾向保留原稿'
 elif score<cfg['min_gain']:state='复读' if credit>0 or any(z['explicit']for z in b['语境']['sections'].values()) else '倾向保留原稿'
 else:state='进入试读'
 if state=='复读'and not trial['需复读']:trial['需复读'].append('缺少独立的内容改善证据，结合上下文取舍')
 trial['可直接采纳的奖励']=score if state=='进入试读'else None
 trial['建议']=state
 return trial
