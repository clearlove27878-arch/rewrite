import hashlib,json,sys,re,collections,itertools,math,unicodedata
from decimal import Decimal
from 交稿检查 import paragraphs,split,nchar
def dec(s):return Decimal(s.translate(str.maketrans('−–﹣－＋','----+')))
num=r'[+＋−–﹣－-]?\d+(?:\.\d+)?'
rx=re.compile(rf'(?P<x>{num})\s*[，,]?\s*(?:的)?(?P<a>其绝对值|按绝对值|绝对值|降幅|幅度|其幅度)?(?:则|仍|明显|略|要|却|还|更|为|在数值上)*(?P<sig>显著)?(?P<op>高于|低于|大于|小于|超过|不及|比)\s*(?:前两列的|其余两列的|第一列的|第[（(]?\d+[）)]?列的|两列的|估计值|系数为|同组的|该组的|的|对照组的|约为)*\s*(?P<y>{num})(?:\s*(?:和|及|与|、)\s*(?P<z>{num}))?(?P<suffix>更高|更低|还高|还低|更大|更小|大|小|高|低)?')
def comparisons(text,has_test=False):
 out=[]
 for s in split(text):
  for m in rx.finditer(s):
   x=dec(m['x']);nums=[dec(n)for n in [m['y'],m['z']]if n]
   op=m['op'];pre=s[max(0,m.start()-12):m.start()]
   if re.search(r'置信区间|p值|比率|不同单位',pre)or s[m.end():].startswith(('%','个百分点')):continue
   if op=='比'and not m['suffix']:continue
   abs_mode=bool(m['a']or re.search(r'绝对值|降幅|幅度',pre))
   up=(op in ('高于','大于','超过')) if op!='比' else m['suffix'][-1]in '大高'
   vals=[abs(x),*map(abs,nums)]if abs_mode else [x,*nums]
   fail=[str(v) for v in vals[1:]if (vals[0]<=v if up else vals[0]>=v)]
   if fail:out.append(('大小关系',s,('绝对值'if abs_mode else'有符号值'),str(vals[0]),fail))
   if m['sig']and not has_test:out.append(('缺差异检验',s))
 return out
