import torch as t
from torch import nn
class Net35(nn.Module):
 """Temporal convolutions for sentence neighbourhoods, one attention query per editorial decision."""
 def __init__(self,d=111,w=80):
  super().__init__()
  self.encoder=nn.Sequential(nn.Linear(d,w),nn.LayerNorm(w),nn.GELU(),nn.Dropout(.10))
  self.layers=nn.ModuleList([nn.Conv1d(w,2*w,3,padding=h,dilation=h)for h in (1,2)])
  self.ln=nn.ModuleList([nn.LayerNorm(w)for _ in self.layers])
  self.mix=nn.Dropout(.13)
  self.queries=nn.Linear(w,5,bias=False)
  self.shared=nn.Sequential(nn.Linear(w*3,w),nn.GELU(),nn.Dropout(.12),nn.Linear(w,1))
  self.mod=nn.Parameter(t.randn(5,3*w,32)*.043)
  self.end=nn.Parameter(t.randn(5,32)*.11)
  self.bias=nn.Parameter(t.zeros(5))
 def forward(self,x,attention=True):
  mask=x[:,:,0:1]>0
  h=self.encoder(x)*mask
  for layer,norm in zip(self.layers,self.ln):
   a,b=layer(h.transpose(1,2)).transpose(1,2).chunk(2,-1)
   h=norm(h+self.mix(t.tanh(a)*b.sigmoid()))*mask
  q=self.queries(h) if attention else t.zeros_like(h[:,:,:5])
  att=q.masked_fill(~mask,-1e4).softmax(1)
  f=t.cat([t.bmm(att.transpose(1,2),h),(h.sum(1)/mask.sum(1).clamp_min(1))[:,None,:].expand(-1,5,-1),h.masked_fill(~mask,-1e4).amax(1)[:,None,:].expand(-1,5,-1)],-1)
  coarse=self.shared(f).squeeze(-1)
  out=(t.nn.functional.gelu(t.einsum('bkd,kdh->bkh',self.mix(f),self.mod))*self.end).sum(-1)+self.bias
  return coarse+out
