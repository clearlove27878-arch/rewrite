"""离线原型。仅定位和返回修改任务，不改正文。以 UTF-8 纯文本为输入，空行或单换行分段。
python 交稿检查.py E 稿件.txt --out 核对.json  （N 为小说，--fit 表示有拟合比较任务）
输出供流程调度使用，退出 2 表示需返查，不能据此直接删除任何句子。
"""
import argparse, re, json, collections,sys
from pathlib import Path
qnum=r'[+−–—-]?\d+(?:\.\d+)?'
def nchar(s):return len(re.sub(r'[^\w一-鿿]','',s))
def split(p):return [s for s in re.findall(r'[^。！？!?…\n]+(?:[。！？!?…]+[”’」]?)?',p)if nchar(s)]
def paragraphs(text):return [p.strip()for p in text.splitlines()if p.strip()and not re.fullmatch(r'\[\[[A-Z0-9]+\]\]',p.strip())]
def groups(seq,ok):
 cur=[]
 for a in seq:
  if ok(a):cur.append(a)
  elif cur:yield cur;cur=[]
 if cur:yield cur
def check(g,text,fit=False,protect=()):
 ps=paragraphs(text)
 if not ps or g not in ('E','N'):raise ValueError('需指定文体 E / N 及非空正文')
 alerts=[];data=[];short=[];protect=set(protect)
 def note(i,j,kind,why,level='复核'):
  alerts.append(dict(段落=[i,j],类型=kind,处置=level,任务=why))
 for i,p in enumerate(ps,1):
  ss=split(p)
  if g=='E':
   # Preserve numerical identity, the original sign, spelling and position.
   figures=[{'原值':m[0],'起点':m.start()}for m in re.finditer(qnum+r'(?:%|个百分点)?',p)]
   t=len(re.findall(r'(?<![A-Za-z])[tT]\s*[=＝]\s*'+qnum,p))
   decimal=len(re.findall(r'\d+\.\d+',p))
   br=re.findall(r'[（(]([^()（）]{1,80})[）)]',p)
   explain=[v for v in br if '、' in v or ('，'in v and not re.search(r't\s*[=＝]',v))]
   data.append(dict(段号=i,数字=figures,小数=decimal,t统计量=t,列举括注=explain))
   if t>=2:note(i,i,'重复报告t值','按同一经济判断归并多列。只在检验本身需要时保留统计量。','退回')
   if decimal>=7 and t<2:note(i,i,'数字集中','逐个标明其对比较、量级或结论的增量。涉及不利结果、反向排序、实质分歧时保留。')
   fitref=r'(?:拟合优度|决定系数|拟合(?:效果|表现|程度)|(?<![a-zA-Z])R(?:[²2]|\^2|方)|(?<![A-Za-z])R[- ]squared)'
   if not fit:
    for phrase in ss:
     if not re.search(fitref,phrase,re.I):continue
     if re.search(r'股价同步性|指标构造|计算公式|指标定义',phrase)and re.search(r'构造|定义|计算|测算|取对数|转换',phrase)and not re.search(r'(?:拟合优度|决定系数|R[2²])\s*(?:为|[=＝])\s*\d',phrase):continue
     note(i,i,'常规正文复述拟合','留在表中。仅在指定拟合比较任务或构造指标确有必要时说明。','退回');break
   if len(explain)>=2:note(i,i,'并排列举括注','按比较对象组织这句。保留必要的列号、变量定义和首次缩写。')
   for s in ss:
    cues=re.findall(r'未作|未直接|不宜|不能据此|不对[^。，；]{0,12}横比|不推定|不代表|无法直接|不能视为|不构成|并不意味着|结论界定为|不等于',s)
    if len(cues)>=2 and not re.search(r'未显著|不显著|反转|方向相反|排序相反',s):
     note(i,i,'限定语堆叠','把影响主判断的限制与相应结果放在一起。只为排除未提出的推论而写的说明留给核验。')
     break
   if re.search(r'绝对值(?:扩大|上升|增加|降|减小|下降)?(?:为|至|到)\s*[-−]\s*\d',p):note(i,i,'负的绝对值','回查带符号估计与绝对值，核对比较方向。','退回')
   if re.search(r'越显著(?:的)?(?:额外)?(?:流动性)?(?:降幅|增幅|下降|上升)|降幅越显著',p):note(i,i,'幅度和显著性','核对交互项方向及检验对象，不能由显著水平排列效应大小。')
  else:
   voice=p.startswith(('“','「','『')) and p.endswith(('”','」','』'))
   data.append(dict(段号=i,句数=len(ss),净字数=nchar(p),独句=len(ss)==1,完整对话=voice,保护=i in protect))
   for s in ss:short.append((i,s,nchar(s)<=10 and i not in protect and not voice))
 if g=='N':
  for seq in groups(short,lambda x:x[2]):
   if len(seq)>=4:note(seq[0][0],seq[-1][0],'连续短句','连读整段行动与感知。检查停顿是否对应情绪变化，保留人物话音和刻意停顿。')
  for seq in groups(data,lambda x:x['独句']and x['净字数']<=12 and not x['完整对话']and not x['保护']):
   if len(seq)>=2:note(seq[0]['段号'],seq[-1]['段号'],'连续短独句段','辨别每次换段是否改变了叙述对象、时间、动作目标或情绪。孤立物件和连续动作优先复核。')
  flags=[x for x in alerts if x['类型']=='连续短独句段']
  if len(flags)>=2:note(flags[0]['段落'][0],flags[-1]['段落'][-1],'多处重复切段','逐处确认必要停顿。仅向原执笔模型返回存在问题的局部，保留有意留白。')
 # One isolated style alert needs review, not mandatory deletion.
 state='退回' if any(v['处置']=='退回'for v in alerts)else '待核' if alerts else '本项通过'
 return dict(状态=state,文体=g,段数=len(ps),分项=dict(collections.Counter(a['类型'] for a in alerts)),定位=alerts,记录=data)
