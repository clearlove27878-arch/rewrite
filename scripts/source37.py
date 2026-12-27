"""Independent source check. The earlier reader adds a trace, never a deletion instruction."""
from functools import lru_cache
from encoder37 import Gate,torch,nn
from reader37 import tokenizer,ASSETS
import json,re
RULE=json.loads((ASSETS/'policy37.json').read_text('utf-8'))
class SourceReader(Gate):
    def __init__(self):
        super().__init__()
        self.decision=nn.Sequential(nn.Linear(768,192),nn.GELU(),nn.Dropout(.12),nn.Linear(192,3))
        self.role=nn.Linear(768,7)
        self.ev=nn.Linear(768,1)
    def forward(self,x):
        h,_,_=self.features(x)
        z=h[:,0]
        return self.decision(z),self.role(z),self.ev(h).squeeze(-1)
@lru_cache(1)
def source_reader():
    with torch.device('meta'):m=SourceReader()
    w={}
    for j in (0,1):
        s=torch.load(ASSETS/('source37_'+str(j)+'.pt'),weights_only=True,map_location='cpu')
        if set(s)&set(w):raise ValueError('旧来源复核层冲突')
        w.update(s)
    m.load_state_dict(w,strict=True,assign=True)
    return m.float().eval()
@torch.inference_mode()
def replay(pairs):
    if not pairs:return []
    tok=tokenizer();m=source_reader()
    seq=[]
    for i,(a,b)in enumerate(pairs):
        t=tok.encode(a,b)
        if len(t.ids)>512:raise ValueError('原文对照块过长')
        seq.append((i,t,torch.tensor(t.ids,dtype=torch.long)))
    seq.sort(key=lambda x:len(x[-1]))
    pred=[None]*len(seq)
    for i in range(0,len(seq),12):
        batch=seq[i:i+12]
        x=torch.nn.utils.rnn.pad_sequence([r[-1]for r in batch],batch_first=True)
        logits,cat,ev=m(x)
        if not torch.isfinite(logits).all():raise ValueError('来源复核异常')
        for (idx,t,_),z,y,e in zip(batch,logits,cat,ev):
            b=pairs[idx][1]
            peak=max(((float(e[k]),l)for k,((l,r),seg) in enumerate(zip(t.offsets,t.type_ids))
                      if seg==1 and r>l and b[l:r].strip('。 “”，、')),default=(0,0))[1]
            start=max(b.rfind(k,0,peak)for k in '。？！')+1
            match=re.search('[。！？]',b[peak:]);end=peak+match.end()if match else len(b)
            margin=float(z[2]-z[1])
            pred[idx]=dict(类型=RULE['types'][int(y.argmax())],差值=round(margin,6),
                提示=margin>RULE['prior_threshold'],位置=b[start:end],材料不足=int(z.argmax())==0)
    return pred
