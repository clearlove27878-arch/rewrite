from pathlib import Path
import sys,os,re,json,hashlib,collections,math,itertools,random
Y=Path(__file__).resolve().parent
V=Y.parents[1]/'assets'
def read(p):return json.loads(p.read_text('utf-8-sig'))
"""R35.1 推理时的返修奖励。已训练的五个判断分支完全冻结，不将模型名编码进风险。"""
from feedback35 import *
import statistics
clip=lambda x:min(max(float(x),0.),1.)
def mean(v):return sum(v)/max(1,len(v))
def trace(g,s,protect=()):
 ps=paragraphs(s);pars=[p for i,p in enumerate(ps,1)if i not in protect]
 if not pars:raise ValueError('全文保护时不用计算偏好')
 st=pstats(pars);seqs=[z for p in pars for z in split(p)]
 analysis=pars
 if g=='N' and st['独句段']/max(1,len(pars))>.55 and len(pars)>8:
  # Score contiguous windows as well, so extreme fragmentation cannot earn zero redundancy penalty.
  analysis=[''.join(seqs[i:i+10])for i in range(0,len(seqs)-3,6)]
 nn=score(g,analysis)
 def belief(j,indices):
  v=[1/(1+math.exp(-float(nn[i,j])))for i in indices]
  return .7*mean(v)+.3*mean(sorted(v,reverse=True)[:2])
 if g=='N':
  # Judge even if the author split every sentence onto its own line.
  many=[i for i,p in enumerate(analysis)if nchar(p)>=36 and len(split(p))>1]
  ls=[nchar(z)for z in seqs]
  runs=[len(list(z))for b,z in itertools.groupby(ls,lambda x:x<=10)if b]
  chain=clip(sum(max(0,k-2)for k in runs)/len(ls)*4.5)
  short=clip(.38*chain+.32*clip((max(runs or[0])-3)/6)+.30*belief(1,many))
  lng=clip(.40*clip(sum(max(0,k-50)for k in ls)/sum(ls)*4)+.32*clip((max(ls)-60)/38)+.28*belief(2,[i for i in many if max(nchar(t)for t in split(analysis[i]))>=48]))
  sg=st['独句段']/max(len(pars),1)
  boundary=clip((sg-.20)/.52)if len(pars)>=5 else 0.
  # Only local redundancy is automatically scored. What deserves more space needs a scene intent or an editor.
  unique=[clean(x)for x in seqs if nchar(x)>8]
  redundancy=clip(.75*belief(3,many)+.25*clip((len(unique)-len(set(unique)))/max(1,len(unique))*15))
  return {'连续短句':short,'长句拥挤':lng,'切段过密':boundary,'详略复读':redundancy},st['句数']
 indices=[i for i,p in enumerate(pars)if re.search('DID|估计|显著|交互|回归|系数|差异|表[0-9]',p)]
 def whole(p):return bool(re.search(r'均值的|标准差的|以相同|同等|单位成交额|每(?:增加|减少|提高|上升|降低)|相对于|相比|差距|意味着|对应|实际|反映|多出|多降|成本|支付|承担|盈利|获得|价格冲击|幅度',p))
 econ=clip(.56*belief(0,indices)+.44*mean([not whole(pars[i])for i in indices]))
 generic=r'不足以说明|不能据此|谨慎解读|不能直接|尚不能|无法据此|尚难视为|需要指出的是|这并不意味着|应当注意的是|尚不意味着|仍有待|还需进一步|未做.{0,6}检验'
 caut=clip(.42*belief(4,indices)+.58*clip(4*sum(1 for p in pars if re.search(generic,p)and not re.search('相反|样本不同|不显著|方向不一致',p))/max(len(pars),1)))
 dense=clip(mean([min(1.,max(0,len(signed(pars[i]))-3)/3+.65*bool(re.search(r'\d\*',pars[i])))for i in indices])*2.5)
 breath=clip(.55*mean([nchar(q)>60 for q in seqs])+.45*clip((max(map(nchar,seqs))-75)/65))
 return {'缺少经济解释':econ,'防御性复读':caut,'报数过密':dense,'长句拥挤':breath},len(seqs)
def weights(g,s,history=()):
 # Only older, same-author AND same-genre samples may be supplied, never a permanent model label.
 r,n=trace(g,s)
 base=[.28,.24,.16,.32]if g=='N'else[.40,.23,.19,.18]
 alpha=(min(.12,len(history)/(len(history)+20))*(20/(20+n)))if len(history)>=3 else 0.
 if alpha:
  old=[trace(g,t)[0]for t in history[-8:]]
  prior={k:statistics.median(z[k]for z in old)for k in r}
 else:prior=r
 w={k:b*(1+3*((1-alpha)*v+alpha*prior[k]))for b,(k,v)in zip(base,r.items())}
 return r,{k:v/sum(w.values())for k,v in w.items()},alpha
def gain(g,src,candidate,history=(),green=False,anchors=(),locked=None):
 old,w,alpha=weights(g,src,history)if locked is None else(locked['初稿风险'],locked['权重'],locked['历史系数'])
 new,_=trace(g,candidate)
 reject=[];recheck=[]
 if tags(src)!=tags(candidate):reject.append('图表变动')
 for line in anchors:
  if line in src and line not in candidate:reject.append('保护内容变动')
 if g=='E':
  risky=[h for p in paragraphs(candidate)for h in hard(p)]
  if risky:reject.append('存在数值或方向问题')
  if signed(candidate)-signed(src):recheck.append('新增数字需查表')
  # Repeated mentions in one paragraph do not add independent evidence.
  def nonsig(text):
   return {i for i,p in enumerate(paragraphs(text),1)if re.search(r'不显著|未(?:能|达|通过|呈现|发现|表现出|显示出|见到|见).{0,4}显著|无显著|不具有统计显著',p)}
  omitted=nonsig(src)-nonsig(candidate)
  if omitted:recheck.append('原有不显著结果需核对段落 '+','.join(map(str,sorted(omitted))))
 if re.search('核查清单|返修要求|本段意图|审稿意见|评分标准|模型指令|改写要求',candidate):reject.append('审阅意见泄漏')
 if nchar(candidate)<.65*nchar(src):recheck.append('大幅删减，核对情节或证据')
 # Check the main purpose separately from readability or a reduction in figures.
 if g=='E'and new['缺少经济解释']>old['缺少经济解释']+.05:recheck.append('经济解释可能受损，请对照交易、成本或行为含义')
 if g=='N'and new['详略复读']>old['详略复读']+.05:recheck.append('详略可能失衡，请复核场景目的和人物选择')
 for k in old:
  if new[k]>old[k]+.20 and new[k]>.35:recheck.append(k+'明显增加')
 if g=='N'and (new['连续短句']>.55 or new['长句拥挤']>.55):recheck.append('句法风险仍高')
 if recheck:recheck=list(dict.fromkeys(recheck))
 delta={k:round(w[k]*(old[k]-new[k])*100,2)for k in old}
 rew=round(sum(delta.values()),2)
 status='退回'if reject else'复读'if recheck else'进入试读'if rew>0 else'倾向保留原稿'
 return dict(初稿风险=old,候选风险=new,初稿确定的权重=w,历史占比=alpha,贡献=delta,原始变化=rew,可直接采纳的奖励=None if reject or recheck else rew,阻断=reject,需复读=recheck,建议=status)
