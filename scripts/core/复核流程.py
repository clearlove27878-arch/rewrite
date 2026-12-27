import hashlib,json,sys,re,collections,itertools,math,unicodedata
from decimal import Decimal
from 交稿检查 import paragraphs,split,nchar
def pstats(ps):
 out=[];seq=[]
 for i,p in enumerate(ps,1):
  ss=split(p)
  for j,s in enumerate(ss):seq.append((i,j+1,s,nchar(s)))
  groups=[list(gr)for b,gr in itertools.groupby(ss,lambda s:nchar(s)<=10)if b]
  out.append(dict(段=i,句数=len(ss),段内最长=max([len(z)for z in groups]or[0]),短句数=sum(map(len,groups)),疑问=p.count('？')+p.count('?'),最长句=max([nchar(t)for t in ss]or[0]),长逗号链=max([s.count('，') for s in ss]or[0]),完全对话=p.startswith(('“','「'))and p.endswith(('”','」'))))
 streaks=[list(gr)for b,gr in itertools.groupby(seq,lambda v:v[-1]<=10)if b]
 return dict(段数=len(ps),字数=sum(map(nchar,ps)),句数=len(seq),独句段=sum(t['句数']==1 for t in out),十字内=sum(v[-1]<=10 for v in seq),连续最长=max([len(z)for z in streaks]or[0]),段内最长=max([v['段内最长']for v in out]or[0]),问号=sum(v['疑问']for v in out),超过60字=sum(v[-1]>60 for v in seq),最长句=max((v[-1]for v in seq),default=0),长串=[dict(段落=[z[0][0],z[-1][0]],长度=len(z),原句=[v[2] for v in z])for z in streaks if len(z)>=4],明细=out)
def split_tags(s):
 return [z.strip()for z in s.splitlines()if z.strip()]
def extract(s,required):
 marks=re.findall('(?m)^\\s*【([0-9]{1,7})】',s)
 if len(set(marks))!=len(marks):raise ValueError('重复段号')
 m=re.split('(?m)^\\s*【([0-9]{1,7})】\\s*',s.strip())
 if m[0].strip():raise ValueError('多余开头')
 changes={int(a):b.strip()for a,b in zip(m[1::2],m[2::2])}
 if set(changes)!=set(required) or any(not s or '\n' in s or '[['in s or s.startswith('#')for s in changes.values()):raise ValueError(('修改范围或格式不匹配',list(changes),required))
 return changes
def apply(raw,changes):
 n=0;out=[]
 for line in split_tags(raw):
  if re.fullmatch(r'\[\[[A-Z0-9]+\]\]',line):out.append(line);continue
  n+=1;out.append(changes.get(n,line))
 if not set(changes)<=set(range(1,n+1)):raise ValueError('段编号不存在')
 s='\n\n'.join(out)
 assert re.findall(r'\[\[\w+\]\]',raw)==re.findall(r'\[\[\w+\]\]',s)
 assert all(i in changes or p==q for i,(p,q) in enumerate(zip(paragraphs(raw),paragraphs(s),strict=True),1))
 return s
