"""R34: per-sentence role features and lossless evidence side record. No destructive compression."""
import sys,re,math,functools,collections,hashlib
from pathlib import Path
import numpy as np
import gzip,json
H=Path(__file__).resolve().parents[2]/'assets'
def loadlex():return json.loads(gzip.decompress((H/'lex32.gz').read_bytes()))
assert hashlib.sha256((H/'lex32.gz').read_bytes()).hexdigest()=='e0ab5aaa1154e00a237a96b180848fbe84aba07c3c8446f76e8ce67675682211'
LEX=loadlex()
NAMES=['统计复述','多余限定','并列括注','连续截句','独句密集']
def seq(text):
 out=[]
 for p,t in enumerate(line.strip()for line in text.splitlines()if line.strip()):
  ss=[m[0].strip() for m in re.finditer(r'[^。！？?!…\n]+[。！？?!…]*[”」’]*',t)if re.search(r'\w',m[0])]
  for j,s in enumerate(ss):out.append((p,j,s,len(ss)))
 return out
def clean(s):return re.sub('[^一-龥a-zA-Z0-9]','',s)
def symbols(t):
 return [(m[0],m.start())for m in re.finditer(r'[+-−－]?(?:\d+\.)?\d+(?:%|个百分点|个基点)?',t)]
def mem(t):
 return [dict(段=p+1,句=j+1,原句=s,数字与位置=symbols(s),称谓=re.findall('我|你|她|他|它|他们|她们',s),引表=re.findall(r'表\s*\d+',s)) for p,j,s,n in seq(t)]
pat=[
r'表\s*\d|图\s*\d',r'第?[(（]?\d+[）)]?列',r'\d+\.\d+',r'[−-]0\.',r'[+＋]0\.',r'(?:\d+%|个百分点)',r'(?<![A-Za-z])[tTzZ]\s*(?:[=＝]|值|统计量)',r'拟合|R[²2方]|决定系数',r'样本量|观测数|观测值',r'系数|交互项|边际|标准误',r'显著|置信|拒绝',r'未通过|未达到|不显著|未显著|排序相反|不一致|逆转|反转',r'参照|对照|相对于|比较|相比',r'基期|条件|分别|分组|主项|取零',r'增加|减少|上升|下降|扩大|提高|降低|减弱|增强',r'若|当|由于|可能|因为|原因|从而',r'不宜|不能|不可|无法|不应|不足以|未必|不能据此|尚不能|不等于',r'未检验|未直接|未作|没有|不具备|未经|只说明|仅说明|仅限|仅能|并不',r'因果|机制|识别|解释|关联|推断|推论|证据|直接证明',r'需要|应当|必须|值得|指出|注意|谨慎|强调|说明的是',r'然而|但|同时|因而|因此|也|而且|并且|同样|此外|从而',r'[（(]',r'[（(]\d+[）)]',r'[（(][^（）()]*[、，,][^（）()]*[)）]',r'[（(][一-龥]{2,}[^（）()]*[)）]',r'[（(][a-zA-Z]{2,}[)）]',r'[，,]',r'[：:；;]',r'、',r'[？！!?…]',r'我|他|她|你',r'看|抬|走|盯|听|拉|问|推|想|进|说|低|愣|望|转|伸|摸|跑|开|笑',r'才|却|忽然|突然|直到|原来|明明|还以为|终于|只好|偏偏|本来',r'[“”「」]',r'不是|而是|而非|既|又|也许',r'[\u4e00-\u9fa5]得|有点|真的|就|呢|啊|呀|吧']
pat=[re.compile(p)for p in pat]
@functools.lru_cache(16000)
def stats(s,g):
 t=clean(s);l=len(t);br=re.findall('[（(]([^（）()]+)[）)]',s)
 a=[min(1.,l/100),math.log1p(l)/5,float(l<=10),float(l<=16),float(l>=65),float(g=='N'),float(g=='E'),float(bool(re.match('[“「]',s))),min(1,sum(map(len,br))/(len(s)+1)),min(1,len(symbols(s))*15/(l+4))]
 a+=[min(len(p.findall(s)),5)/3 for p in pat]
 lex=[]
 for j in range(2,6):
  pairs=[t[i:i+j]for i in range(len(t)-j+1)]if g=='E'else []
  vec=[LEX['counts'].get(w,0) for w in pairs];ter=[LEX['lex'].get(w,0)for w in pairs]
  lex+=[sum(c>0 for c in vec)/(1+len(vec)),math.log1p(max(vec or [0]))/7,sum(c>0 for c in ter)/(1+len(ter)),math.log1p(max(ter or [0]))/7]
 return a,lex
def feats(g,text):
 ss=seq(text);a=[]
 for ix,(p,j,s,n) in enumerate(ss):
  y,lex=stats(s,g)
  ll=ss[ix-1][2]if ix else ''
  ts=set(re.findall('[一-龥]',s));us=set(re.findall('[一-龥]',ll))
  l0=len(clean(ll));l1=len(clean(s))
  link=[int(j==0),int(j==n-1),int(n==1),min(n/8,1),int(ix>0 and p!=ss[ix-1][0]),int(ix>0 and abs(l0-l1)<4),min(abs(l0-l1)/65,1),len(ts&us)/(1+len(ts|us)),int(ix>0 and ll[:1]==s[:1]),min((j+1)/6,1)]
  a.append([1]+y+link+lex)
 if not a:raise ValueError('没有句子')
 return np.array(a,dtype='f')
WIDTH=1+10+len(pat)+10+16
def windows(g,t):
 f=feats(g,t);n=len(f);starts=[0]if n<=12 else sorted(set(list(range(0,n-11,6))+[n-12]))
 return [(i,np.pad(f[i:i+12],((0,max(0,12-(n-i))),(0,0))))for i in starts]
