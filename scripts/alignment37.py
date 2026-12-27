"""Evidence alignment and scoped review. These findings can never remove or replace words."""
import re
from reuse37 import search_vectors,sim

def shingles(x):
    return {x[j:j+2]for j in range(len(x)-1)if x[j:j+2].isalnum()}
def overlap(a,b):
    x=shingles(a);y=shingles(b)
    return len(x&y)/max(1,len(x|y))
def match_segments(pile):
    # Restrict to owner-supplied paragraph pairs. Each candidate sees every block
    # of the assigned source; do not borrow a convenient fact from another section.
    many=[(v,t)for v,t in pile if len(v)>1]
    vectors=search_vectors([w for group,t in many for w in group+[t]])if many else{}
    out=[]
    for v,t in pile:
        by_words=[overlap(a,t)for a in v]
        best=max(range(len(v)),key=by_words.__getitem__)
        by_model=[sim(vectors,a,t)for a in v] if len(v)>1 else []
        used=best
        if by_model:
            combined=[.44*x+.56*y for x,y in zip(by_words,by_model)]
            candidate=max(range(len(v)),key=combined.__getitem__)
            if by_model[candidate]>.5 and combined[candidate]-combined[best]>.035:used=candidate
        out.append((v[used],round(by_words[used],4),dict(定位=used+1,字面顺序=best+1,材料块数=len(v),语义相似度=round(by_model[used],5)if by_model else None)))
    return out

def belief(s):
    # Who is acting and who merely believes something are independent.
    do_not=r'(?:无从|哪里|并不|丝毫不|压根不|根本不|全然不|全不|尚不|不曾|从未|没能|未曾|尚未|并未|没|未|不)(?:曾|能|有|去|真|敢|会|再|太|就)?(?:知道|晓得|看见|见到|留意|发现|明白|察觉|听见|看清|知晓|看出|听出|知情|意识到|知|认出|料到|看穿|想到)|毫不知情|浑然不觉|毫无察觉|蒙在鼓里|瞒在鼓里|一无所知|全不知情|毫无所知|毫不知晓|毫无头绪'
    indirect=r'听(?:人|他|她|说|别人|旁人|邻居|同事|村里人|同学|朋友).{0,10}(?:说|讲|提)|听说|据说|转述|转告|传闻|听来|捎.{0,4}口信|别人告诉|告诉[我他她]说|信里说|报上说|得知|听来的|道听途说'
    conjecture=r'以为|只当|误以为|误会|没准|兴许|大概|没准儿|原以为|料想|说不定|只怕|猜(?:想|测|着|的|到)?|也许|可能|怀疑|想必|仿佛|似乎|好像|当成|未必|疑心|估摸|或许|多半|恐怕|推想|想来'
    neg=bool(re.search(do_not,s))
    plain=re.sub(do_not,' ',s)
    guess=bool(re.search(conjecture,plain))
    via=bool(re.search(indirect,plain))
    certain=bool(re.search('知道|明白|认出|晓得|清楚|确信|深信|有把握|知情|肯定|清晰|确定|分明|知晓|深知|看穿|心里有数|知道得|洞悉|断定|看破|意识到|察觉|看出|了解|认定|早知|已知|发现|的确|显然|原来|正是|果然|确实',plain))
    own=bool(re.search('亲眼|目睹|亲见|亲历|亲自|清清楚楚.{0,4}见|眼看着|看着.{0,20}(?:走|进|关|交|开)|眼见|亲耳|看在眼里|看见|当场看到',plain))
    return neg,guess,via,certain,own
LIMIT=re.compile('只(?:有|在|对|针对|涉及|适用|考察|覆盖|反映|包含|统计|适用于|包括|观察|追踪)|仅|只限|限于|局部|样本内|限在|不含|未含|不包括|不适用|剔除|排除|不代表|不等同|近乎无效|没有显著|未见明显|并不显著|几乎无效|未观察|尚未发现|未明显|变化不大|无明显')
ALL=re.compile('全(?:部|体|国|样本|域|行业|市|部人群)|所有|一概|普遍|无论|一律|一视同仁|都(?:有|能|显著|出现|受到|产生|明显|会|得到|有效|下降|上升|增加)|均(?:显著|有明显|能|提高|明显|增加|下降|上升|受益|适用|有效|扩大|缩小)|同样有效|皆|也(?:有|得到|提高|降低|增加|带来|让|减少|出现|显著|促进|改善)|广泛适用|整体平均')
NEG=re.compile('未|无|难以|尚难|不足|不能|不应|没有|不宜|并非|而非|非指|不等于|不意味着|不能|有限|仅|只(?:有|对|在|含|适用|追踪|是|限于|衡量)|不代表|不具备|很少|不包括|未必|恰好相反|不适用|约束|无效|未显著|不显著')
PAY=re.compile(r'(?:由|归|向|交由|改由|责成|应由|转由|转给|由原)([一-龥]{1,15}?)(?:先行|先期|全额|负责|先|最终|按期|统一|全部|依法)?(?:承担|负担|付清|支付|赔付|缴费|缴纳|缴付|垫付|分担|上缴|代付|补交|给付|结清)')
TRANSFER=re.compile('转交|交到|交还|递给|塞给|给了|借给|送给|赠给|交给|交付|委托|分给|转给|推给|还给|带给|嘱咐|托付|递到|递向|让给|捎给|递过|推到|还到|请托|恳请|央求|请求|赠予|递进|塞进|披在|披上|送到|按到|落在|托给|交由|让给|套在|放到')
SUBJECT=re.compile(r'(?:^|[，。！？；])(?:眼看|当时|最后|再|后来|随即|然而|刚才|同时|只见|那时|此时|如今|其实|于是)*([一-龥]{2,6}?)(?:一把|先后|径直|悄悄|亲手|匆忙|慌忙|又|先|就|便|才|连忙|刚|也|直接|却|则)?(?:把|将|给|替|向|交给|递给|要给|借给|送给|递上|对着|对|拿起|提起|抱着|端着|披着|恳请|央求|请|替|负责|受托|穿着|托人)')
COSTACT=re.compile('付款|承担|负担|支付|垫付|赔付|缴纳|代付|缴付|付清|上缴|收取|交纳')
ACTORS={'借款人':'借款方','保险公司':'承保人','商业银行':'银行','买方':'买家','卖方':'卖家','卖主':'卖家','购货方':'买家','收货人':'收货方','业主方':'业主','出租方':'出租人','承租方':'承租人','租户':'承租人','用工单位':'雇主','职工':'雇员','员工':'雇员','厂商':'厂方','承运方':'承运人','发货人':'发货方','货主方':'货主'}
def actor(a):
    for name in sorted(ACTORS,key=len,reverse=True):a=a.replace(name,ACTORS[name])
    return a
def handle(x):
    return re.sub('^(?:随后|只见|原来|一早|那时|又见|这才)','',actor(x))
def perspective(a,b):
    old,now=belief(a),belief(b)
    n,q,v,k,m=old;nn,qq,vv,kk,mm=now
    if ((n and not k and kk and not(nn or qq or vv))
        or (k and not n and nn and not kk and not q)
        or (q and not k and kk and not(qq or nn or vv))):
        return '人物认知','核对人物何时明白这件事，保留当时的误认、猜想或知情状态。'
    if (v and not m and mm and not vv and not nn)or (m and not v and vv and not mm and not nn):
        return '消息来源','核对消息是当场见闻，还是由别人告知。'
    if q and not k and not qq and not nn and not vv and not re.search('看上去|该是|仿佛|似乎|看起来|未必|不确定|说不清|当是|想象|当作|听起来|总觉得|心想|怕是|我想|觉得',b):
        if re.search('曾|早就|早已|正要|正在|已经|根本|就此|原来|当天|的确|肯定|竟然|实际|当真|确实|正是|确系|就在|分明|是因为|终于|正拿|正躲|毫无|果真|到底是|早把|定是|确凿|果然',b):
            return '猜想与事实','核对视角。材料只记录了人物对这件事的猜测。'
    return None
def roles(g,x,y):
    """Use semantic role and explicit grammatical support. Names alone do not constitute a mismatch."""
    x,y=actor(x),actor(y)
    if g=='E':
        u,v=PAY.findall(x),PAY.findall(y)
        if len(u)==len(v)==1 and not (set(u[0])&set(v[0])) and not re.search('不由|并非由|免于|先由.{0,8}再由',x+y):
            yield '费用主体','对照材料中由谁缴费或垫付，核实改稿里的承担方和付款人。'
        if LIMIT.search(x) and ALL.search(y) and not NEG.search(y) and not ALL.search(x):
            yield '适用范围','对照估计实际覆盖的人群、期间和处理条件，核对是否扩大了结论范围。'
        if re.search('不能|无法|未能|并非|并未|难以|不支持|未发现|没有证据|尚无|未见|不代表|不足以|不表明|相关性|相关关系|同期变动|并不意味着|并无',x) and not NEG.search(y) and re.search('(?:直接|显著|有效|确实|清晰|明显|充分|有力).{0,6}(?:拉动|促进|带来|导致|推高|抬升|引发|推动|证实|证明|造成|产生成效|提高|改善|增强|归因)|因果效应|可以归因|因果关系成立|可推广至|全部.{0,10}(?:均值|平均)',y) and not re.search('似乎|可能|相关性|相关关系|同期|伴随|可解释为|或许|一种解释|存在联系|有关联|似与|不排除',y):
            yield '依据强度','对照改稿中的判断与原有结论，保留原来的识别条件。'
        if re.search(r'并不.{0,3}(?:违约|垫付|承担|缴费)|不予|不负|无须|并无|无需|未曾|没有|并未',x) and re.search('违约|垫付|承担|缴费|代付',y) and not re.search('不|无须|从未|没有|未曾|未|无需|并无|无责|免于',y):
            yield '责任归属','确认被排除的责任行为有没有被写成真实发生的事实。'
    else:
        t=perspective(x,y)
        if t:yield t
    if len(x)<178 and len(y)<178 and not re.search('据说|据传|据称|被|受托于|所赠|归还给',y):
        a=[handle(q)for q in SUBJECT.findall(x)]
        b=[handle(q)for q in SUBJECT.findall(y)]
        same_fee=bool(set(COSTACT.findall(x))&set(COSTACT.findall(y)))and len(spans_for_roles(x))==len(spans_for_roles(y))==1
        if a and b and a[0]!=b[0]and not set(a[0])&set(b[0]) and (TRANSFER.search(x)and TRANSFER.search(y)or same_fee):
            if (a[0] in y and b[0] in x) or (len(a[0])>=2 and len(b[0])>=2 and a[0][0] in y and b[0][0] in x and a[0][0] not in '老小一大当那新原上'):
                yield '行动主体','对照同一动作中的发起者和接收者，检查语序变化有没有交换角色。'

def spans_for_roles(s):
    return [q for q in re.split('[。！？；，]',s)if COSTACT.search(q)]

# Align two ordered propositions, using only local sentences. A point is raised
# only when BOTH align better with the opposite role. It is never a hard block.
CAUSE=re.compile('导致|促使|引发|带来|推动|造成|倒逼|致使|推高|拉低|拉动|促进|加剧|抑制|促成|催生|进而使|使得|引起|带动|诱发|从而|使其|反过来使')
REVERSE=re.compile('源于|缘于|源自|是因为|是由|得益于|取决于|原因在于|归因于|来自|受益于')
ORDER=re.compile('，(?:随后|紧接着|这才|然后|随即|才又|再由|再将|再把|接着|等到|后来|之后|过后|而后|接下来|[一-龥]{1,7}才(?:又|将|带|把|去)?)|(?:之后|完毕|以后|过后|后)，')
LATER=re.compile('之前|以前|前，')
def event_pair(s,g):
    if not 12<=len(s)<=160 or re.search('无法|并非|未能|没有|未必|可能|不一定|难以|也许|是否|除非|若|即使|只要|如果|受访者|据说|或许|不要|不可|原?以为|才(?:得知|明白|知道|意识到|看出|认出)|(?:系|由).{1,20}(?:造成|导致|所致)|而非',s):return
    tokens=[(CAUSE,'因果',0),(REVERSE,'因果',1),(LATER,'先后',1),(ORDER,'先后',0)] if g=='E' else [(LATER,'先后',1),(ORDER,'先后',0)]
    for rx,t,swap in tokens:
        hit=list(rx.finditer(s))
        if len(hit)!=1:continue
        m=hit[0];left=s[:m.start()].strip(' ，。，');right=s[m.end():].strip(' ，。')
        if min(len(left),len(right))<5:continue
        if max(len(left),len(right))>72:continue
        if re.search('并非|未发生|无关|不因|未引起|还没|曾经|先于|此前|前一天|再也没有',left+right):continue
        return t,([right,left]if swap else [left,right])
def order_changes(g,pairs):
    possible=[]
    for i,(a,b) in enumerate(pairs):
        if a==b:continue
        source=event_pair(a,g);candidate=event_pair(b,g)
        if not (source and candidate):continue
        if g=='N' and source[0]!=candidate[0]:continue
        possible.append((i, '因果方向' if '因果'in (source[0],candidate[0])else '事件先后',source[1]+candidate[1]))
    if not possible:return {}
    v=search_vectors([q for i,kind,items in possible for q in items])
    out={}
    for i,kind,(a,b,c,d) in possible:
        forward=sim(v,a,c),sim(v,b,d);backward=sim(v,a,d),sim(v,b,c)
        good=sum(forward);bad=sum(backward)
        if min(backward)>=.51 and bad>good+.17 and all(q>p+.025 for q,p in zip(backward,forward)):
            out[i]=(kind,'顺序对读。'+('核对材料中的起因和结果。' if kind=='因果方向'else '核对叙述先后与实际发生的顺序。'))
    return out
