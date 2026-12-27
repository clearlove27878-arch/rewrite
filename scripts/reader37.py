"""One local encoder stem, three purpose-specific upper layers. No remote model calls."""
from pathlib import Path
from functools import lru_cache
from context37 import Context, encode
from encoder37 import Gate, torch
from tokenizers import Tokenizer
import gzip, json, os
ASSETS=Path(__file__).resolve().parents[1]/'assets'
@lru_cache(maxsize=1)
def lexicon():
    return Context(json.loads(gzip.decompress((ASSETS/'glossary.gz').read_bytes())))
@lru_cache(maxsize=1)
def tokenizer():
    return Tokenizer.from_file(str(ASSETS/'tokenizer.json'))
@lru_cache(maxsize=1)
def stem():
    # A single resident copy for all three heads in this process.
    n=1 if os.environ.get('R35_ECO')=='1' else min(4,max(1,torch.get_num_threads()))
    torch.set_num_threads(n)
    return torch.load(ASSETS/'shared37.pt',map_location='cpu',weights_only=True)
@lru_cache(maxsize=3)
def reader(name):
    if name not in ('econ','story','relation'):raise ValueError(name)
    ext=torch.load(ASSETS/(name+'37.pt'),map_location='cpu',weights_only=True)
    if set(stem()).intersection(ext):raise ValueError('公共层冲突')
    with torch.device('meta'):
        m=Gate()
    m.load_state_dict({**stem(),**ext},strict=True,assign=True)
    # CPU fp32 avoids slow half-precision kernels. Share converted immutable modules.
    m.float()
    if name not in _blocks:
        if _blocks:
            base=next(iter(_blocks.values()))
            for k in ('word','pos','seg','ln'):
                setattr(m,k,getattr(base,k))
            m.layers[0]=base.layers[0]
        _blocks[name]=m
    return m.eval()
_blocks={}
@torch.inference_mode()
def score(name,pairs,without_terms=False):
    if not pairs:return []
    tok=tokenizer()
    m=reader(name)
    lex=lexicon()
    items=[]
    for i,(a,b) in enumerate(pairs):
        ids=encode(tok,a[-360:],b)
        ft=lex.vector(a[-262:],b) if name=='econ' else [0.]*16
        if without_terms:ft[:7]=[0.]*7
        items.append((i,torch.tensor(ids),ft))
    items.sort(key=lambda x:len(x[1]))
    result=[None]*len(items)
    for i in range(0,len(items),18):
        batch=items[i:i+18]
        x=torch.nn.utils.rnn.pad_sequence([t[1]for t in batch],batch_first=True)
        f=torch.tensor([t[2]for t in batch],dtype=torch.float32)
        p=m(x,f)[0].softmax(1)
        if not bool(torch.isfinite(p).all()):raise ValueError('权重输出异常，未执行删改')
        for (idx,*_),probs in zip(batch,p.tolist()):result[idx]=[round(v,6)for v in probs]
    return result
def windows(s,width=138):
    # Include the whole text, even when a single sentence exceeds the token budget.
    if not s:return []
    out=[];a=0
    while a<len(s):
        cut=min(len(s),a+width)
        if cut<len(s):
            i=max(s.rfind(k,a+width//2,cut)for k in '。，；！？、')
            if i!=-1:cut=i+1
        out.append(s[a:cut]);a=cut
    return out
