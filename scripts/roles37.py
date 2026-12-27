"""Check role bindings using aligned events. Return observations only, no rewrite authority."""
import re
def pieces(s):
    return {s[i:i+2]for i in range(len(s)-1) if s[i:i+2].isalnum()}
def shared(a,b,n=2):return len(pieces(a)&pieces(b))>=n
def parts(a):return [x.strip()for x in re.split('[。；\n！？]',a)if x.strip()]
def anchor(u):
    return re.sub(r'^(?:(?:当时|随后|从此|在|但是|然后|又|终于|已经|其实|如果|后来|当年|门外|最初|目前|同时|接着|直到|方才|起初|经过|先|原先|此前|对|该|此时|经|由于|等到|经过|再|后来才|那个|原本|原来|我才|被|刚刚|才|后来知道|上文|其中|使得|进入|基于|这个|提高了|使|一旦|便|就|了|只要|只有|以|因为|当|本次|尚未|还没|才得知|若))+','',u).strip('“” ‘。，：')
def normalize(x):
    return re.sub(r'[\s，。；：、“”‘’]', '',x)
def direction(x,y,other):
    # Find evidence for two distinct arguments occurring around the same predicate.
    left=pieces(anchor(x));right=pieces(anchor(y))
    if not left or not right:return False
    a=pieces(other[0]);b=pieces(other[1])
    return bool((left-right)&(b-a) and (right-left)&(a-b))
def events(s,mode):
    out=[]
    if mode=='flow':
        for x in parts(s):
            for m in re.finditer(r'([一-龥a-zA-Z]{1,10}?)(?:向|给|送给|推给|交给|告诉|递给|借给|转给|嘱咐|叮嘱|带给|寄给|交到|还给|委托|提醒|托付给|交由)([一-龥a-zA-Z]{2,12})',x):
                a,b=m.groups()
                if any(w in m[0]for w in ('方向','指向','趋向','给定','影响','转向','流向')):continue
                out.append((a,b))
    if mode=='cause':
        for x in parts(s):
            m=re.search(r'(.{2,40}?)(?:带来|引起|引发|导致|使得?|推动|拉动|促成|加剧|造成|促进|抑制|诱发|带动|会让)(.{2,40})',x)
            if m and not re.search('并未|不能|未必|不一定|尚未|还没|无法|并非|难以|未能|会不会|是否|假如|并不能|仅有',x):
                out.append(m.groups())
            m=re.search(r'(.{2,40}?)(?:源于|是由于|归因于|取决于|来自|受制于|缘于)(.{2,40})',x)
            if m and not re.search('并非|并不|不能|尚未|没有|未必|难以',x):out.append(m.groups()[::-1])
    if mode=='time':
        for x in parts(s):
            m=re.search(r'(?:先|在|等|直到)?([^，]{2,35}?)(?:之后|以后|完毕|过后|后，|，才|，再|，接着|，随后|，然后|，紧接着|，而后)(.{2,40})',x)
            if m and not re.search('如果|只怕|也许|本想|本来|原以为',x):out.append(m.groups())
            m=re.search(r'([^，]{2,30}?)(?:之前|以前|之前就|前，)(.{2,40})',x)
            if m:out.append(m.groups()[::-1])
    return out
def extra(g,a,b):
    messages=[]
    def warn(k,v):
        item=(k,v,False)
        if item not in messages:messages.append(item)
    for kind,label,msg in [('flow','人物与主体','核对同一动作的发起方和接收方。'),('time','先后','核对两件事的先后，留意叙述顺序与实际顺序的区别。'),('cause','因果方向','核对哪一项是前提，哪一项是结果。')]:
        x,y=events(a,kind),events(b,kind)
        if any(direction(i,j,q) and not any(direction(u,v,q[::-1])for u,v in x)for i,j in x for q in y):
            warn(label,msg)
    if g=='E':
        for k,p,q in [
         ('必要条件',r'(?:唯有|只有|必须|惟有).{1,42}才','对照材料中条件是必要、充分还是已有观察范围。'),
         ('行为解释',r'(?:这|由此|由此可见)(?:就|正|也|恰恰)?(?:反映|说明|表明|证明|体现|证实)了?.{0,18}(?:权衡|理性|意愿|动机|愿意|主动|被迫|偏好|选择)','对照材料是否记录了动机，区分解释与观测结果。')]:
            if re.search(p,b)and not re.search(p,a):warn(k,q)
        if re.search('同时|共变|相关|关联|同期|伴随|尚难判断|无法判断|没有随机|描述性|没有对照|正相关|负相关|未能识别|因果尚',a) and not re.search('导致|引发|使得|造成|使其|因果效应显著',a):
            if events(b,'cause')and not re.search('可能|或许|解释|之一|符合|有待|设想|能否|相关|预测|假设|理论上|难以|未必',b):warn('证据强度','材料只给出共同变化。核对改稿中新增的因果方向。')
        if re.search('并不显著|未通过|不显著|不能拒绝|无法拒绝|缺乏统计|未达到|无法确定',a)and re.search('完全相同|毫无影响|没有影响|没有任何|没有差异|同样有效|均无效|不存在差异|证明无效|没有作用|没有效果|未产生影响|不产生影响|效果相同',b) and not re.search('无法|不等于|不意味着|并未|未能|不能|尚难|尚无|未发现|并非|不代表',b):warn('零效应','差异检验和等效检验的判断不同。对照原检验。')
        if re.search('政策前|发生前|实施前|事前|干预前|基期|处理前|登记前|入组前',a)and re.search('政策后|发生后|实施后|事后|干预后|处理后|登记后|入组后',b)and re.search('分组|划分|分类|区分|按|根据',a+b)and shared(a,b,2):
            if not re.search('政策后|发生后|实施后|事后|干预后|处理后|登记后|入组后',a):warn('分组时点','核对分组所用变量的观测时间。')
    else:
        indirect=r'转述|据说|听说|听人说|听.{0,12}说|听来的|捎来口信|告诉|只听|并未亲眼|不在场|未曾见|猜想|推测|猜测|没看见|没有看到|没人看见|事后得知|转告|说起'
        direct=r'亲眼|眼见|目睹|亲自见到|亲历|看着.{0,18}(?:走|回来|离开|交|取|关上)|看见|看清'
        if re.search(indirect,a)and re.search(direct,b)and not re.search('没看|不曾|并未|没有|猜|仿佛|也许|大概|似乎|不在场|听说|听人说|未看见|未看到',b):
            if not re.search(direct,a)or re.search('没看见|并未亲眼|没有看到|没人看见',a):warn('知情来源','对照见闻来自亲眼所见、听人转述还是推测。')
        if re.search('推想|猜到|猜测|猜想|猜着|心想|料想|说不定|也许|大概|仿佛|不知|说不准|拿不准|想必|以为',a) and re.search('认定|肯定|确信|确定|知道|明白|断定|确实|果真|果然|亲眼|就是|当真',b)and not re.search('也许|大概|不知|仿佛|似乎|说不准|以为|未必|不确定|不知道|不敢|怀疑|猜|恐怕|想必',b):warn('确信程度','人物此刻掌握的线索足以让他确认这件事吗？')
    return messages

def ahead(refs,new):
    see=r'我(?:到这时|这|至此|终于|到此时|这时|那时|回来后)?才(?:知道|认出|看出|明白|确认|看清|断定|确定|听说)([^。！；？\n，]+)'
    know=r'我(?:当时|早就|已经|已|也|一下子|这时|终于|就|便|这才|才|那时)*(?:知道|认出|看出|明白|确认|看清|断定|确定)([^。！？；\n，]+)'
    future=[[(j,x) for x in re.findall(see,s)]for j,s in enumerate(refs,1)]
    for i,(a,b)in enumerate(zip(refs,new),1):
        if a==b or not b:continue
        for sent in parts(b):
            y=re.search(know,sent)
            if not y or re.search('如果|兴许|以为|猜|大概|也许|好像|仿佛|恐怕|还没|不知|直到',sent):continue
            if any(shared(x,y[1])for x in re.findall(know,a)):continue
            for group in future[i:]:
                if any(shared(y[1],x)for j,x in group):
                    yield dict(段=i,类别='提前知情',意见='后文第%d段才交代此事。核对这里的人物视角。'%group[0][0],阻断=False)
                    break
