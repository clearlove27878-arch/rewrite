"""Small 3-layer encoder and span-conditioned classifier. Imports torch only."""
import torch
from torch import nn
from torch.nn import functional as F
class Layer(nn.Module):
 def __init__(self):
  super().__init__()
  self.qkv=nn.Linear(768,2304);self.att=nn.Linear(768,768)
  self.ln1=nn.LayerNorm(768,eps=1e-12);self.ln2=nn.LayerNorm(768,eps=1e-12)
  self.f1=nn.Linear(768,3072);self.f2=nn.Linear(3072,768);self.drop=nn.Dropout(.1)
 def forward(self,h,mask):
  b,n,d=h.shape
  q,k,v=self.qkv(h).view(b,n,3,12,64).permute(2,0,3,1,4).unbind()
  r=F.scaled_dot_product_attention(q,k,v,attn_mask=mask,dropout_p=.1 if self.training else 0)
  h=self.ln1(h+self.drop(self.att(r.transpose(1,2).reshape(b,n,d))))
  return self.ln2(h+self.drop(self.f2(F.gelu(self.f1(h)))))
class Gate(nn.Module):
 def __init__(self,n=4):
  super().__init__()
  self.word=nn.Embedding(21128,768,padding_idx=0);self.pos=nn.Embedding(512,768);self.seg=nn.Embedding(2,768)
  self.ln=nn.LayerNorm(768,eps=1e-12);self.drop=nn.Dropout(.1);self.layers=nn.ModuleList([Layer() for _ in range(3)])
  self.decision=nn.ModuleDict(dict(proj=nn.Sequential(nn.LayerNorm(3072),nn.Linear(3072,256),nn.GELU(),nn.Dropout(.16)),feat=nn.Sequential(nn.Linear(16,64),nn.GELU(),nn.Dropout(.12)),joint=nn.Linear(320,n),aux=nn.Linear(256,n)))
 def features(self,x,through=3):
  i=torch.arange(x.shape[1],device=x.device)[None,:]
  s=(x.eq(102).cumsum(-1)-x.eq(102).long()).clip(0,1)
  h=self.drop(self.ln(self.word(x)+self.pos(i)+self.seg(s)))
  mask=x[:,None,None,:]!=0
  for layer in self.layers[:through]:h=layer(h,mask)
  return h,s,mask
 def forward(self,x,f,ablate=False):
  h,s,mask=self.features(x)
  def mean(w):
   w=w & x.ne(102) & x.ne(101) & x.ne(0)
   return (h*w.unsqueeze(-1)).sum(1)/w.sum(1,True).clamp(min=1)
  v,u=mean(s.eq(0)),mean(s.eq(1))
  d=self.decision
  z=d['proj'](torch.cat((h[:,0],u,u-v,u*v),-1))
  if ablate:f=torch.zeros_like(f)
  if self.training:f=f*torch.rand((f.shape[0],1),device=f.device).gt(.15)
  logits=d['joint'](torch.cat((z,d['feat'](f)),dim=-1)).float()
  return logits,d['aux'](z).float()
