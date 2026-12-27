import torch as t
from torch import nn
from torch.nn import functional as F
class Expert(nn.Module):
 def __init__(self,cols):
  super().__init__();self.register_buffer('index',t.tensor(sorted(set(cols)),dtype=t.long))
  self.local=nn.Sequential(nn.Conv1d(len(self.index),24,3,padding=1),nn.GELU(),nn.Conv1d(24,16,3,padding=1),nn.GELU())
  self.mlp=nn.Sequential(nn.Linear(32,24),nn.LayerNorm(24),nn.GELU(),nn.Dropout(.16),nn.Linear(24,1))
 def forward(self,x,mask):
  h=self.local(x.index_select(2,self.index).transpose(1,2)).transpose(1,2)
  return self.mlp(t.cat([(h*mask).sum(1)/mask.sum(1).clamp_min(1),h.masked_fill(~mask,-1e4).amax(1)],-1)).squeeze(1)
class Net34(nn.Module):
 def __init__(self,d):
  super().__init__();self.map=nn.Sequential(nn.Linear(d,48),nn.LayerNorm(48),nn.GELU(),nn.Dropout(.1))
  self.k3=nn.Conv1d(48,32,3,padding=1);self.k5=nn.Conv1d(48,32,5,padding=2)
  self.attn=nn.Sequential(nn.Linear(64,20),nn.Tanh(),nn.Linear(20,1))
  self.head=nn.Sequential(nn.Linear(64*3,72),nn.LayerNorm(72),nn.GELU(),nn.Dropout(.18),nn.Linear(72,5))
  # count, hedge, parenthetical information, cadence, and paragraph boundaries
  indices=[list(range(1,26))+[32,33,34,35]+list(range(47,57)),
   list(range(1,9))+list(range(20,32))+list(range(45,73)),
   list(range(1,12))+list(range(32,40))+list(range(47,57)),
   list(range(1,9))+list(range(37,57)),list(range(1,9))+list(range(39,57))]
  self.experts=nn.ModuleList([Expert(i)for i in indices])
 def forward(self,x,enabled=(0,1,2,3,4),attn=True):
  mask=x[:,:,:1]>.5
  u=(self.map(x)*mask).transpose(1,2)
  h=F.gelu(t.cat((self.k3(u),self.k5(u)),1)).transpose(1,2)
  av=(h*mask).sum(1)/mask.sum(1).clamp_min(1)
  mx=h.masked_fill(~mask,-1e4).amax(1)
  weighted=(self.attn(h).masked_fill(~mask,-1e4).softmax(1)*h).sum(1)if attn else av
  base=self.head(t.cat([av,mx,weighted],1))
  # No expert outside the genre / validation policy is executed at inference.
  exp=t.stack([f(x,mask)if j in enabled else base[:,j] for j,f in enumerate(self.experts)],1)
  return base,exp
def route(base,exp,policy):
 return t.stack([base[:,j]+(exp[:,j]-base[:,j])*p['mix'] for j,p in enumerate(policy)],1)
