"""Local BGE phrase retrieval. All scores are a pointer to material, never an entailment test."""
from pathlib import Path
import re,torch
from torch.nn import functional as F
from functools import lru_cache
from tokenizers import Tokenizer
DIR=Path(__file__).resolve().parents[1]/'assets'
@lru_cache(1)
def weights():
    tok=Tokenizer.from_file(str(DIR/'search37.json'))
    data=torch.load(DIR/'search37.pt',map_location='cpu',weights_only=True)
    return tok,{k:t.float()for k,t in data.items()}
@torch.inference_mode()
def search_vectors(texts):
    if not texts:return {}
    tok,w=weights()
    stack=[]
    for x in dict.fromkeys(texts):
        ids=tok.encode(x).ids
        if len(ids)>512:ids=ids[:255]+ids[-257:]
        stack.append((x,torch.tensor(ids)))
    stack.sort(key=lambda t:len(t[1]))
    out={}
    for j in range(0,len(stack),24):
        batch=stack[j:j+24]
        ids=torch.nn.utils.rnn.pad_sequence([v for s,v in batch],batch_first=True)
        mat=w['embeddings.word_embeddings.weight'][ids]+w['embeddings.position_embeddings.weight'][:ids.shape[1]]+w['embeddings.token_type_embeddings.weight'][0]
        norm=lambda x,m:F.layer_norm(x,(512,),w[m+'.weight'],w[m+'.bias'],1e-12)
        lin=lambda x,m:F.linear(x,w[m+'.weight'],w[m+'.bias'])
        mat=norm(mat,'embeddings.LayerNorm')
        mask=(ids!=0)[:,None,None,:]
        for k in range(4):
            name='encoder.layer.'+str(k)+'.'
            def project(key):
                return lin(mat,name+'attention.self.'+key).view(*ids.shape,8,64).transpose(1,2)
            z=F.scaled_dot_product_attention(project('query'),project('key'),project('value'),attn_mask=mask)
            mat=norm(mat+lin(z.transpose(1,2).reshape(*ids.shape,512),name+'attention.output.dense'),name+'attention.output.LayerNorm')
            mat=norm(mat+lin(F.gelu(lin(mat,name+'intermediate.dense')),name+'output.dense'),name+'output.LayerNorm')
        vectors=F.normalize(mat[:,0,:],p=2,dim=-1)
        for (s,_),v in zip(batch,vectors):
            out[s]=v.clone()
    return out
def sim(v,a,b):return float(v[a]@v[b])if a and b else 0.
def tails(a):
    q=re.split('[。？！\n]',a.rstrip('。！？\n'))[-1].strip()
    out=[q]
    for x in re.finditer(r'[，；](?=但是|但|且|同时|由于|不过|考虑到|因|受|该|而|未|表明|在|并未|然而|说明|从而|尽管|这|上述|也|故|即|其中|因此|既|只|仅|尚)',q):
        if len(q)-x.end()>=12:out.append(q[x.end():])
    return [x for x in out if x][-5:] or [a]
def pairsims(pairs):
    ts=[tails(a)for a,b in pairs]
    v=search_vectors([x for (a,b),g in zip(pairs,ts)for x in [a,b,*g]])
    out=[]
    for (a,b),ls in zip(pairs,ts):
        best,e=max([(sim(v,s,b),s)for s in ls])
        out.append((sim(v,a,b),best,e))
    return out