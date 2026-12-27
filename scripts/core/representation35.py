from pathlib import Path
import sys,os,re,json,hashlib,collections,math,itertools,random
Y=Path(__file__).resolve().parent
V=Y.parents[1]/'assets'
def read(p):return json.loads(p.read_text('utf-8-sig'))
import functools, numpy as np
from 特征34 import feats,seq,clean
names=['经济含义不足','连续截句','长句挤压','叙事冗余','泛化防御']
pats=[
 '企业|银行|市场|投资者|家庭|居民|融资|消费者|股东|农户|出口|进口|信贷|交易|工人|员工|劳动|价格|投资|收入|成本',
 '回归|本文|模型|结论|结果|系数|显著|检验|假说|表\\d|变量|估计|实证|水平上|各列|统计',
 '提高|下降|上升|增长|回落|减少|增加|促进|降低|扩大|收窄|压缩|抑制|改善|挤出|上调|缓解|变动|变化|更容易|更多|更少|损失|获得|越大|越小|更高|越低',
 '相当于|相比|相对|每增加|每提高|相同|同等|样本均值|标准差|百分点|单位|意味着|反映|表明|说明|表现在|原因|由于|从而|导致',
 '不可|尚未|不宜|无法|不一定|未能|不足|不代表|谨慎|不能|不意味|仅限|并非|仍需|难以|有待',
 '差异|两组|不显著|反向|不一致|符号|排序|分组|基准|口径|区间|不同|合并|分歧|相反',
 '于是|然而|不过|后来|明明|否则|倒是|原来|好在|可我|刚才|偏偏|忽然|其实|才知道|只好|没想到|直到|竟然|偏要|总算|终于|没敢|又想|却',
 '一下|一遍|随后|接着|紧跟|先是|然后|又把|缓缓|慢慢|再把|接下|最后|接下来|时候|当时',
 '心里|明白|害怕|记得|以为|怀疑|心想|觉得|琢磨|想到|终于|意味|说明|紧张|感到|感觉|多么|情绪|重要|心情|犹豫|心头|一切',
 '手|灯|门|屋|背|衣|口袋|眼|桌|纸|床|楼|头|脚|水|椅|巷|杯|帽|车|碗|窗|包|衣|路|镜|手机',
 '说|问|答|喊|道|念|猜|听|看|推|摸|站|抬|掏|走|蹲|撞|抓|转|打开|坐|放|拿|递|拉|伸|合上|跑',
 '我|你|他|她|它','如果|倘若|假如|哪怕|虽|但是|因为|不仅|只要|尽管|还要|要是|而且|以至|以及|不但|并且|然而|就算|也许|何况|原本|甚至|可不|一旦',
]
pats=[re.compile(p)for p in pats]
def gram(s,n):return {s[i:i+n]for i in range(len(s)+1-n)}
def overlap(a,b):return len(a&b)/max(1,min(len(a),len(b)))
@functools.lru_cache(24000)
def v35(g,text):
 ss=seq(text);z=feats(g,text);d=[];prev='';bag=set();cum=0
 for i,(p,j,raw,n)in enumerate(ss):
  s=clean(raw);l=len(s);prior=i>0 and p!=ss[i-1][0]
  counts=[len(q.findall(raw))for q in pats];economic,method,change,meaning,neg,limit,turn,step,interior,obj,action,who,cond=counts
  clauses=re.split('[，、；：,;—]',raw);cs=[clean(w)for w in clauses if clean(w)];c=len(cs)
  bi=gram(s,2);tri=gram(s,3);last=gram(prev,2)
  cum=(cum+1)if l<=10 else 0
  q=[min(1,h/5)for h in counts]+[economic/(1+method+economic),min(1,(change+meaning)/(1+method)),float(method>0 and not (change or meaning)),float(economic>0 and change>0),float(neg>0 and limit>0),float(l<=6),float(l<=14),min(l/130,1.5),min(cum/5,1),min(c/10,1.5),min(1,(c-1)*l/550),min(1,(who+cond)*c/32),sum(len(s1)<9 for s1 in cs)/max(c,1),len(set(s))/max(1,l),overlap(bi,last),len(tri&bag)/max(1,len(tri)),float(s[:2]==prev[:2]),float(raw.endswith(('？','?'))),float(j==n-1),float(i==len(ss)-1),min(1,(interior+step)/(action+obj+turn+1)),min(1,(turn+cond)*l/180),float(prior),float(any(k in raw for k in ['“','”'])),min((l+len(prev))/160,1.3)]
  d.append(q);bag|=tri;prev=s
 return np.concatenate((z,np.array(d,'f')),1)
def matrix(g,text):
 a=v35(g,text)
 if len(a)>16:raise ValueError(len(a))
 return np.pad(a,((0,16-len(a)),(0,0)))
def spans(g,text):
 a=v35(g,text)
 for i in ([0]if len(a)<=16 else sorted(set(list(range(0,len(a)-15,8))+[len(a)-16]))):
  b=a[i:i+16];yield np.pad(b,((0,16-len(b)),(0,0)))
