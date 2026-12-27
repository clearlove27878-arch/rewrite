"""成稿后独立审查原型。显式报告矛盾，不自动替换证据。开发过程中见过本轮实稿，不计入冻结盲测。"""
import re
from decimal import Decimal
from 交稿检查 import paragraphs,split
number=r'[＋+−－-]?\d+(?:\.\d+)?'
cond=re.compile(r'(?P<x>'+number+r')\s*[，,]?\s*(?P<s>显著|明显|略|远|仍|均|则|要|更)*(?P<op>低于|高于|大于|小于)\s*[^，。；\d−－+-]{0,14}(?P<y>'+number+r')')
def num(s):return Decimal(s.replace('−','-').replace('－','-').replace('＋','+'))
def review(text):
 ps=paragraphs(text);res=[]
 def hit(i,s,kind,reason,status):res.append(dict(段号=i,原句=s,问题=kind,核验=reason,处置=status))
 for i,p in enumerate(ps,1):
  for s in split(p):
   for m in cond.finditer(s):
    x,y=num(m['x']),num(m['y'])
    if any(w in s[max(0,m.start()-9):m.start()]for w in ('降幅','绝对值','增幅','变化幅度','幅度')):continue
    op=m['op'];ok=(x>y if op in ['高于','大于'] else x<y)
    if not ok:hit(i,s,'有符号数值次序',f'{x} {">" if x>y else ("<" if x<y else "=")} {y}，核对所指为系数还是幅度。','退回')
    if '显著'in m[0]and not re.search('组间检验|差异检验|系数差异|联合检验|交互项检验',p):
     hit(i,s,'差异显著性','核对是否有两项估计之差的检验。','核对原表')
   if re.search('安慰剂|随机分配|随机抽取|随机指定|虚拟处理',s)and re.search('均显著|仍显著|方向一致|仍然显著|同样显著|方向相同|保持负向',s):
    other=[j for j,z in enumerate(ps,1)if j!=i and re.search('模拟|随机|伪处理|置换|安慰剂',z)and re.search('(?:集中|分布|围绕|接近).{0,12}(?:零|0附近)|均不显著',z)]
    if other:hit(i,s,'安慰剂与基准混同',f'回看第{other[0]}段，区分模拟分布、基准估计的位置和同向显著的重复检验。','交叉核对')
   if re.search('(?<!不)(?:下降|减少|上升|增加)幅度为[−-]|[增降]幅为[−-]',s):
    hit(i,s,'带符号估计与幅度','核对幅度与带符号估计的区别。','复核')
 return res
