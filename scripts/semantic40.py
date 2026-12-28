"""Frozen R40-B economics reader. Scoring is separate from edit permissions."""
import copy
from functools import lru_cache
from torch import nn
from reader37 import reader, tokenizer, torch, ASSETS
import re

class Delta(nn.Module):
    def __init__(self, base):
        super().__init__()
        self.base = base
        self.left = nn.Linear(base.in_features, 16, bias=False)
        self.right = nn.Linear(16, base.out_features, bias=False)

    def forward(self, x):
        return self.base(x) + self.right(self.left(x))*2

def mlp(d,n,k=1):
    return nn.Sequential(nn.LayerNorm(d), nn.Linear(d,n), nn.GELU(),
                         nn.Dropout(.14), nn.Linear(n,k))

def head():
    return nn.Sequential(nn.LayerNorm(3072),nn.Dropout(.1),nn.Linear(3072,128),
                         nn.GELU(),nn.Dropout(.15),nn.Linear(128,1))

class Economics(nn.Module):
    def __init__(self):
        super().__init__()
        # Share the immutable stem. Never install adapters in another reader.
        reference = reader('relation')
        self.enc = copy.copy(reference)
        self.enc._modules = reference._modules.copy()
        layers = [reference.layers[0]]
        for block in reference.layers[1:]:
            layer = copy.copy(block)
            layer._modules = block._modules.copy()
            for key in ('qkv','att','f2'):
                setattr(layer,key,Delta(getattr(block,key)))
            layers.append(layer)
        self.enc.layers = nn.ModuleList(layers)
        self.base, self.cloze = head(), head()
        self.k, self.q = nn.Linear(768,64), nn.Linear(768,64)
        self.add = mlp(3072,80)
        # Auxiliary heads are retained for strict checkpoint verification.
        self.which, self.target = mlp(1536,80,2), mlp(1536,80,2)
        self.edit = mlp(4608,96)
        self.local = nn.Sequential(nn.Linear(5,16),nn.Tanh(),nn.Linear(16,1))
        weights = torch.load(ASSETS/'economics40.pt',map_location='cpu',weights_only=True)
        expected = {k for k in self.state_dict() if not k.startswith('enc.')
                    or '.left.' in k or '.right.' in k}
        if set(weights) != expected:
            raise ValueError('语义复核权重键与推理结构不一致')
        self.load_state_dict(weights,strict=False)

    def forward(self,batch,mode):
        x,s,hit = batch
        h,_,_ = self.enc.features(x)
        def pool(mask):
            return (h*mask[:,:,None]).sum(1)/mask.sum(1,True).clamp(min=1)
        if mode=='edit':
            a,b,c = [pool(s==j) for j in (1,2,5)]
            def rate(j):
                return ((s==j)&(hit>0)).sum(1).float()/(s==j).sum(1).clamp(min=1)
            z=torch.cat([a,b,c,a*c,(a-c).abs(),b*c],1)
            overlap=torch.stack([rate(1),rate(2),rate(5),nn.functional.cosine_similarity(a,c),
                                 nn.functional.cosine_similarity(b,c)],1)
            return (self.edit(z)+self.local(overlap)).flatten()
        a,b=pool((s>0)&(s<5)),pool(s==5)
        if mode=='cloze':
            return self.cloze(torch.cat([h[:,0],b,a*b,(a-b).abs()],1)).flatten()
        if mode!='relation':
            raise ValueError(mode)
        def mean(mask):
            return torch.bmm(mask.float()/mask.sum(2,True).clamp(min=1),h)
        mask=torch.arange(1,6)[None,:,None].eq(s[:,None,:])
        pooled=mean(mask)
        ev,b=pooled[:,:4],pooled[:,4]
        a=mean(((s>0)&(s<5))[:,None,:])[:,0]
        z=torch.cat([h[:,0],b,a*b,(a-b).abs()],1)
        weights=((self.k(ev)*self.q(b)[:,None,:]).sum(-1)/8).masked_fill(~mask[:,:4].any(2),-1e4)
        context=(weights.softmax(1)[:,:,None]*ev).sum(1)
        v=torch.cat([context,b,context*b,(context-b).abs()],1)
        return .4*self.base(z).flatten()+self.add(v).flatten()

@lru_cache(maxsize=1)
def load():
    return Economics().eval()

def packet(q,c):
    segs=[s.strip() for s in q.splitlines() if s.strip()]
    if len(segs)==1:
        segs=[a for a in re.split(r'(?<=[。！？])',q) if a]
    if len(segs)>4:
        segs=segs[:3]+[''.join(segs[3:])]
    if not segs or not c:
        raise ValueError('缺少上下文或候选分句')
    parts=[tokenizer().encode(s,add_special_tokens=False).ids for s in segs+[c]]
    x,which,local=[101],[0],[0]
    def pairs(seq):
        return set(zip(seq,seq[1:]))
    cand=pairs(parts[-1])
    context=set().union(*(pairs(seq) for seq in parts[:-1]))
    for i,seq in enumerate(parts):
        if i:
            x.append(102 if i==len(segs) else 1)
            which.append(0)
            local.append(0)
        x+=seq
        which+=[i+1 if i<len(segs) else 5]*len(seq)
        match=[0]*len(seq)
        lookup=cand if i<len(segs) else context
        for j,b in enumerate(zip(seq,seq[1:])):
            if b in lookup:
                match[j]=match[j+1]=1
        local+=match
    if len(x)>479:
        raise ValueError('候选过长，请按段复核')
    return x+[102],which+[0],local+[0]

def editrow(a,b,c):
    def norm(v):
        return re.sub(r'\s+','',v).strip(' ，。；。')
    return packet(norm(a)[-108:]+'。\n'+norm(b)[-88:]+'。',norm(c)[:84]+'。')

@torch.inference_mode()
def scores(mode,rows):
    result=[]
    for i in range(0,len(rows),12):
        group=rows[i:i+12]
        n=(max(len(r[0]) for r in group)+7)//8*8
        x=torch.tensor([[s+[0]*(n-len(s)) for s in r] for r in group],dtype=torch.long)
        z=load()(x.unbind(1),mode)
        if not torch.isfinite(z).all():
            raise ValueError('语义复核评分异常，未给出建议')
        result.extend(z.tolist())
    return result
