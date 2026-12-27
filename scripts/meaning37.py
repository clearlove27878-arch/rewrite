"""Align claims with their own evidence. No free-form correction, especially for numbers."""
from collections import defaultdict
import re
from reader37 import score,windows
from trim37 import PARAM
NUM=r'(?:负|正|−|-|\+)?\d+(?:\.\d+)?'
UNIT=r'(?:个百分点|万元|亿元|天|小时|分钟|人|户|%|元|倍|家|次|公斤|千克|吨|岁|月|年|个基点)'
def tidy(s):return s.replace('负','-').replace('−','-').replace('正','').replace('％','%').replace('+','')
def quantities(s):return [(tidy(m[1]),m[2])for m in re.finditer('('+NUM+')('+UNIT+')',tidy(s))]
def bounds(s):
    return [(tidy(m[1]),tidy(m[2])) for m in re.finditer(r'(?:置信|估计)?区间(?:为|是|从|约为)?(?:缩短|提高|增加|降低|减少)?[（(【\[]?('+NUM+')(?:%|天|元|公斤)?(?:至|到|，|,|~|～)('+NUM+')',s)]
def relations(s):
    out=[]
    for m in re.finditer(r'([一-龥]{1,12}?)(?:向|给|付给)([一-龥]{1,9}?)(?:一次性|直接|按期|提前)?(预付|支付|转让|退还|付款|汇款|交付|转交|提供|缴纳|偿还|赔付|发放|收取|借入|借出|放款|付清)',s):
        a,b,v=m.groups()
        a=re.sub('^(?:随后|并由|再由|同时|由|若|当|合同规定|合同约定|根据约定|后来)','',a)
        a=re.sub('(?:应当|负责|应|需|到期|先|再|随后|直接|仍|已|将|可自行|可以|继续|则|也|先行|便|才|按期)+$','',a)
        if a and len(b)>1:
            if v in ('收取','借入'):a,b=b,a
            out.append((a,b,'流向'))
    for m in re.finditer(r'(费用|费|成本|开支|损失|风险|税款|价款|运费|手续费)(?:仍然|仍|将|均)?由([一-龥]{2,10}?)(承担|负担|缴纳|垫付|支付)',s):
        out.append((m[2],m[1],'负担'if m[3]in('承担','负担')else m[3]))
    return out
def assignments(s):
    pairs={}
    for part in re.split('[，。；：！？\n]',s):
        if part.count('分别')!=1:continue
        first,end=part.split('分别');nums=quantities(end)
        names=re.search(r'([一-龥A-Za-z0-9]{1,9}组)(?:和|与|及|、)([一-龥A-Za-z0-9]{1,9}组)(?:的)?([^组]*)$',first)
        if names and len(nums)==2 and nums[0][1]==nums[1][1]and nums[0]!=nums[1]:
            a,b=names[1],names[2]
            a=re.sub('^(?:比较|在|其中|对于|进一步看|按|上文的)','',a)
            if a!=b:pairs[tuple(sorted((a,b)))]={a:nums[0],b:nums[1]}
    return pairs
def _marks(s,words):
    return {w for w in words if w in s}
def check_roles(g,a,b):
    out=[]
    def warn(key,tip,hard=False):
        if (key,tip,hard)not in out:out.append((key,tip,hard))
    if g=='E':
        old,new=relations(a),relations(b)
        for u,v,t in old:
            if t=='流向' and (v,u,t)in new and (v,u,t)not in old and (u,v,t)not in new and u!=v:
                warn('主体方向','原材料中由'+u+'向'+v+'转移。核实改稿是否颠倒了双方。',True)
            if t!='流向':
                cand=[x for x,y,z in new if y==v and z==t]
                if len(cand)==1 and u not in cand[0] and cand[0]not in u and len([q for q in old if q[1:]==(v,t)])==1:
                    warn('责任主体',v+'的'+t+'方从'+u+'变为'+cand[0]+'，请核对垫付与负担。',True)
        x,y=assignments(a),assignments(b)
        for labels in x.keys()&y.keys():
            if sorted(x[labels].values())==sorted(y[labels].values())and x[labels]!=y[labels]:
                warn('组别与数值','、'.join(labels)+'的数值发生了对调。',True)
        t,u=quantities(a),quantities(b)
        for n,v in t:
            if v in('%','个百分点')and(n,v)not in u:
                q='%'if v=='个百分点'else'个百分点'
                if (n,q)in u and(n,q)not in t:warn('量纲',n+v+'被改成'+n+q+'。核对相对变化和占比之差。',True)
        f,h=bounds(a),bounds(b)
        if len(f)==len(h)==1 and f!=h:warn('区间','区间端点或正负写法改变。按估计对象核对。')
        if re.search('不显著|未达.{0,6}显著|未通过.{0,6}检验',a) and not re.search('不显著|未达.{0,6}显著|未通过|尚不能|证据不足|未能|未发现|包含零|跨越零|不精确',b) and re.search('显著|证实|确认|完全没有|没有任何|证明',b):
            warn('统计判断','原文未通过显著性检验。确认改稿没有改成显著或认定为零。')
        if re.search('相关|同期|伴随|无法识别|缺少|没有观察',a)and re.search('必然|证明了|引发了|导致了|完全由|完全归因|已经证实',b)and not re.search('不能|没有|不应|尚无',b):
            warn('因果层次','原文描述共变或缺少一环。请指出什么证据支持新增的因果动词。')
    else:
        for limb in ('手','脚','臂'):
            def parts(s):return re.findall('([一-龥]{0,4}?)(左|右)'+limb+'(?:[一-龥]{0,3}?)(举|握|抬|拿|拉|推|提|抓|写|按|指|接|托|踩|踢|扛|拎|扶|牵|捏|扣|敲|戴)',s)
            x,y=parts(a),parts(b)
            if len(x)==len(y)==1 and x[0][1]!=y[0][1]and x[0][2]==y[0][2]:
                k,j=x[0][0],y[0][0]
                if not k or not j or k in j or j in k:warn('动作方位',limb+'的左右发生变化，核对人物与动作。')
        if re.search('直到|后来才|事后才|没看见|并不知|不知情|一直以为|还不知道|只听说|没见过|只是猜',a) and re.search('早已|当时就|还没.{0,10}就知道|一早就|早就知道|亲眼看见|亲眼目睹|本来就知道|早已料到',b):
            warn('人物认知','对照人物获知信息的时间，别把事后听说写成当时亲见。')
        for act in ('递给','交给','塞给','送给','借给','推给','还给','转给','告诉'):
            t=re.search('([一-龥]{1,4})'+act+'([一-龥]{1,4})[，。！？]',a)
            if t and t[1]!=t[2] and t[2]+act+t[1] in b and t[2]+act+t[1] not in a:
                warn('人物关系','核对'+act+'的方向，确认谁先拿到或得知。')
    return out
def chunks(s):
    return [v for v in windows(s,width=130) if v.strip()]

def check(g,refs,new):
    from roles37 import extra,ahead
    from source37 import replay
    from alignment37 import match_segments,roles,order_changes
    if len(refs)!=len(new):raise ValueError('对照材料与候选段未对齐')
    intervals=[];pairs=[];prompts=[];pending=[];source_pile=[]
    if g=='N':prompts.extend(ahead(refs,new))
    for i,(a,b) in enumerate(zip(refs,new),1):
        if not a or a==b:continue
        for key,msg,urgent in check_roles(g,a,b)+extra(g,a,b):
            prompts.append(dict(段=i,类别=key,意见=msg,阻断=urgent))
        for j,chunk in enumerate(chunks(b)):
            if chunk in a:continue
            v=chunks(a)
            if not v:continue
            pending.append((i,j,chunk));source_pile.append((v,chunk))
    if pending:
        from reader37 import stem
        stem()
    for (i,j,chunk),(ref,match,pointer) in zip(pending,match_segments(source_pile)):
        intervals.append(dict(段=i,块=j+1,依据=ref,原位=chunk,重合=match,定位=pointer))
        pairs.append((ref,chunk))
    sequences=order_changes(g,pairs)
    seen={(p['段'],p['类别']) for p in prompts}
    for idx,((a,b),where) in enumerate(zip(pairs,intervals)):
        options=list(roles(g,a,b))
        if idx in sequences:options.append(sequences[idx])
        for label,msg in options:
            key=(where['段'],label)
            if key in seen:continue
            seen.add(key)
            prompts.append(dict(段=key[0],类别=key[1],意见=msg,阻断=False,依据块=where['块']))
    scores=score('relation',pairs)
    prior=replay(pairs)
    for row,pr,old in zip(intervals,scores,prior):
        row['概率']=pr
        row['独立对读']=old
        row['提示']=pr[2]-pr[1]>=PARAM['relation_margin'] and row['重合']>=PARAM['min_alignment']
        if old['提示'] and not row['提示']:
            prompts.append(dict(段=row['段'],类别='独立对读',意见='对读'+old['类型']+'关系。原材料“'+row['依据'][:49]+'”，改稿“'+old['位置'][:49]+'”。',阻断=False))
        if row['提示']:
            prompts.append(dict(段=row['段'],类别='语义复读',意见='对读“'+row['依据'][:39]+'”与“'+row['原位'][:39]+'”，核查'+('主体、条件和因果方向。' if g=='E' else '人物视角与动作先后。'),阻断=False))
    return dict(逐块=intervals,需核对=prompts,状态='全部对应块保留，模型提示只供复核')
