"""Additional observations only. They are never fed into frozen scores."""
import re,unicodedata,html,difflib
from collections import defaultdict, Counter
try:
 from rapidfuzz import fuzz
 from rapidfuzz.distance import Levenshtein
 engine='RapidFuzz'
except ImportError:
 engine='difflib'
def diff(a,b):
 if a==b:return html.escape(a),html.escape(b)
 if max(len(a),len(b))>12000:return html.escape(a),html.escape(b)
 ops=Levenshtein.opcodes(a,b) if engine=='RapidFuzz' else difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes()
 left=[];right=[]
 for tag,x,y,u,v in ops:
  before,after=html.escape(a[x:y]),html.escape(b[u:v])
  left.append(before if tag=='equal' or not before else '<del>'+before+'</del>')
  right.append(after if tag=='equal' or not after else '<ins>'+after+'</ins>')
 return ''.join(left),''.join(right)
def norm(txt):
 return re.sub(r'[\W_]+','',unicodedata.normalize('NFKC',txt)).lower()
def similarity(x,y):
 if x==y:return 100.
 if min(len(x),len(y))*1.25<max(len(x),len(y)):return 0.
 if engine=='RapidFuzz':return fuzz.ratio(x,y,score_cutoff=88)
 return 100*difflib.SequenceMatcher(None,x,y,autojunk=False).ratio()
def signals(ps,g):
 out=defaultdict(list)
 def add(i,name,msg):
  if not any(v[0]==name for v in out[i]):out[i].append([name,msg])
 recent=[];chain=[]
 for i,p in enumerate(ps,1):
  for z in re.findall(r'[^。！？…\n]+[。！？…]*[”」]?',p):
   val=norm(z)
   if not val:continue
   if 18<=len(val)<=600:
    s,j=max([(similarity(val,q),k)for k,q in recent]+[(0,0)])
    if s>=88:add(i,'近似复述',('本段前文' if j==i else '第'+str(j)+'段')+'有相似表述。核对两句是否增加了新的判断，保留有意的照应。')
    recent=(recent+[(i,val)])[-12:]
   m=re.match(r'(?:[“「\s]*)(据此|因此|由此可见|结果表明|具体而言|进一步|与此同时|能否|是否|为了)',z)
   chain=(chain+[m[1]if m else None])[-3:]
   if m and len(chain)==3 and len(set(chain))==1:add(i,'句首重复','相邻三句以相同词语起笔。若无递进或排比作用，尝试直接写出下一层意思。')
  if len(re.findall(r'(?:并非|不是|并不在于)[^。！？\n]{1,55}(?:而是|而在于)',p))>=2:
   add(i,'转折重复','同段反复先否定后转折。保留真正需要纠正的判断。')
  if p.count('：')>=3 and g=='E':add(i,'解释过密','连续引出解释，看看哪些内容可直接并入论述。')
  if g=='E' and len(re.findall('（[^）\n]{3,48}）',p))>=3:
   stripped=re.sub('（[^（）]*(?:[12][09][0-9]{2}|第.{0,6}列|[0-9][.%])[^（）]*）','',p)
   if stripped.count('（')>=3:add(i,'插入说明','多处括注打断正文。术语首次定义和必要引文照留。')
  if g=='E' and len(re.findall('能否|是否|何以|为何|如何',p))>=3 and p.count('？')>=2:add(i,'连续设问','先交代本节要比较的对象，保留真正需要提出的问题。')
 return out
def facts(s):
 return Counter(re.findall(r'[+−－-]?\d+(?:\.\d+)?(?:%|个百分点|个基点|倍|万元|亿元|元|公斤|千克|吨|家|户|人|年|个月|月|日|天|分钟|小时|次)?',s.replace('−','-').replace('－','-').replace('％','%')))
def reminders(g,a,b,anchors=()):
 notes=[]
 if g=='E':
  x,y=facts(a),facts(b)
  for label,vals in [('原稿数据',x-y),('改稿数据',y-x)]:
   if vals:notes.append([label,'核对数值、单位和比较对象。'+'、'.join(list(vals.elements())[:12])])
  if re.search('不显著|未通过|未达|含零',a) and not re.search('不显著|未通过|未达|含零',b):notes.append(['显著性','原稿有不显著结果，核对其去向。'])
 for z in anchors:
  if z in a and z not in b:notes.append(['保护内容','核查原位置的“'+z+'”。'])
 return notes
