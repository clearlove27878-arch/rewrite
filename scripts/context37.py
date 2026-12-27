"""Shared, deterministic inputs for training and review. Use a separate evidence span."""
from functools import lru_cache
import re
TERM_FAMILIES={
'核算口径':'资金占用成本 融资费 融资成本 资金成本 融资费用 净收益 毛收益 净得 净额 首笔 全额 全款 余额 尾款 首付款 总额 全部货款 整笔 支出 现金流 订单金额 到账时间 实际支付 应收账款 应计 折现率 利息支出 实际利率 机会成本 平均融资利率 净回报 名义价格 实际价格',
'统计判断':'置信区间 原假设 组间差异 显著性 显著性水平 估计精度 统计显著 统计意义 样本量 零值 样本范围 未通过 显著为负 显著为正 缺失值 检验效力 无法拒绝 差异检验 联合检验 观测值 估计值 点估计 标准误 聚类标准误 标准差 百分点 增长率 对数 项系数',
'识别边界':'反向因果 遗漏变量 内生性 结论外推 识别假设 识别条件 平行趋势 排除性限制 排除限制 工具变量 选择偏差 选择效应 样本选择 对照组 处理组 因果效应 相关关系 因果关系 安慰剂检验 中介效应 回归不连续设计',
'经济机制':'需求弹性 价格弹性 现货供给 期限错配 市场出清 边际成本 流动性约束 资金周转 融资约束 违约风险 收入效应 替代效应 信用配给 融资摩擦 调整成本 存货周转 经济意义 交易成本 委托代理 季节性 易腐性 议价能力'}
def vocab(glossary):
 out={w:v[0] for w,v in glossary.items() if len(w)>=2 and v[0] not in ('段落衔接','结论')}
 out.update({w:group for group,v in TERM_FAMILIES.items() for w in v.split()})
 return out
@lru_cache(8)
def _rex(terms):
 return re.compile('|'.join(map(re.escape,sorted(terms,key=lambda x:(-len(x),x)))) or r'(?!)')
class Context:
 def __init__(self,glossary):
  self.terms=vocab(glossary)
  self.rx=_rex(tuple(self.terms))
 def hits(self,s):
  return set(self.rx.findall(s))
 def vector(self,a,b):
  # First occurrences and coverage of both language and technical terms.
  x,y=self.hits(a),self.hits(b)
  r={self.terms[w] for w in y-x}
  latin=lambda s:set(re.findall(r'[-+−]?\d+(?:\.\d+)?%?|[A-Za-z]{3,}',s))
  grams=lambda s,n:{s[i:i+n]for i in range(len(s)-n+1) if s[i:i+n].isalnum()}
  def match(n):
   g=grams(b,n);return len(grams(a,n)&g)/max(len(g),1)
  return [min(1,len(y)*.25),min(1,len(y-x)/3),len(x&y)/max(1,len(y)),*[float(c in r)for c in TERM_FAMILIES],float(bool(latin(b)-latin(a))),match(2),match(3),match(5),min(len(b)/160,1),min(len(a)/200,1),float('。' in a),float('“' in b or '《' in b),min(len(re.findall('不能|未|不|没有|并非|难以|无',b))*.4,1)]
def encode(tok,a,b):
 # Preserve both ends of an overlength candidate; never infer permission to delete from a truncated input.
 ids=tok.encode(b,add_special_tokens=False).ids
 if len(ids)>166:ids=ids[:84]+ids[-82:]
 before=tok.encode(a,add_special_tokens=False).ids
 return [101]+before[-min(182,349-len(ids)):]+[102]+ids+[102]
