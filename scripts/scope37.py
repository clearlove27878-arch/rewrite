"""Pair a limit with its antecedent. A match is evidence for review, not a licence to remove a fact."""
import re
from reuse37 import pairsims
from context37 import TERM_FAMILIES

# Each axis has an antecedent (what has already been said) and an implication.
# Axes for which a second sentence may supply a new identification assumption
# are explicitly read-only. More than one active axis also requires reading.
_AXES=[
 ('适用人群',r'仅(?:覆盖|限|考察|考查|来自|针对|统计|适用于|包括|包含|选取|涉及|记录|选用|观察)|只(?:纳入|覆盖|考察|包括|涉及|针对|适用|调查|涵盖)|不在.{0,8}范围|未(?:纳入|涵盖)|推广到|外推|照搬|不适用',r'推广|推及|扩大到|放大为|外推|套用|适用|照搬|推而广之|仅限|普遍|全部地区|全体|代表性|一概而论'),
 ('观察期限',r'只(?:能|反映)|窗口|未(?:能|涵盖|包含|纳入)|短期|即时|长期.{0,12}(?:存疑|未知|难|未|不明)|能否延续|观察期|追踪期|后续.{0,7}未知',r'长期|持久|持续|长期性|延续|未来|长远|中长期|一直存在'),
 ('因果方向',r'仅.{0,12}(?:相关|关联)|只.{0,10}(?:相关|关联)|(?:不能|未能|尚难|无法|难以|不作|尚未).{0,16}(?:归因|因果)|相关性.{0,8}(?:分析|描述)',r'因果|造成|推动|导致|引致|使得|归因|带动|引起|所致|引发|促成|促进了'),
 ('解释渠道',r'无法|难以|混杂|未区分|不能区分|无法分离|未能区分|未能分解|无从|尚不清楚|无法拆分|没有识别|未检验|可能.{1,18}也可能|分不开|交织|共同影响|共同作用|并存|尚未区分',r'渠道|机制|分离|分辨|区分|剥离|拆解|分解|单独识别|各自|各项|相对贡献|各占|各有多|归结为|究竟|哪一种|何种|哪一项|贡献|单一(?:化|因素)'),
 ('统计差异',r'(?:差异|差值|差别|差额|系数差|组间|交互|之差)[^。]{0,30}(?:未达|未通过|不显著|并不显著|包括零|包含零|跨越零|未发现|未识别|没有通过)|(?:不能|无法|未能|难以)拒绝.{0,16}(?:差异|相等|相同|无差别)',r'组间|差别|差异|有别|异质性|因.{0,12}而异|一组|更明显|更有效|更强|更大|不同群体'),
 ('观察单位',r'汇总|没有.{0,18}(?:追踪|跟踪|明细|个人|个体|微观|记录)|(?:无法|不能|未能|难以).{0,13}(?:跟踪|识别|区分|判断|追踪|辨认)|未匹配|只记录|只包含',r'个体|个人|单个|每位|逐个|同一|逐笔|每家|单户|微观|个别|同一个'),
 ('收付口径',r'(?:没有|不|未|无法|只能|只|仅).{0,15}(?:计入|扣除|回款|到账|净收益|净额|净收入|全额|尾款|首笔|收款)|毛收益|余款|款项的(?:到|收)',r'净额|净收益|净利润|净得|净收入|尾款|全部货款|收齐|全额|整笔|付清'),
 ('识别条件',r'对照|样本选择|事前|溢出|波及|平行趋势|预期|选择性|误差|偏误|低估|高估|自选择',r'假设|前提|识别条件|偏误|对照|处理组|溢出|反向因果|选择性|混杂|事前|衰减|测量误差|观察误差|对照组|扭曲|排除限制'),
 ('福利核算',r'福利|外部性|医疗需求|效用|消费者剩余|社会成本',r'福利|效用|社会成本|外部性|消费者剩余')]
AXES=[(k,re.compile(v),re.compile(w))for k,v,w in _AXES]
CAUTION=re.compile(r'尚无|不宜|不能|无从|不足|尚难|不等|暂无|难以|不应|并非|无法|未能|并不|并未|不代表|不意味着|未必|不具备|未涵盖|尚待|不能排除|仅限|仅适用|只适用|不能将|未包含|未涉及|仍需|仍须|只有|过度|不可|不包括|不适用|未纳入|只反映|仅反映|只限|并无|不构成|无力|尚未|没有|不提供|止步于|无关|有限|仅针对|只针对|仅能|只能|只涵盖|无由|仅说明|不表明|所限|未计|不能简单')
LIMIT=re.compile(r'差异|无法|不能|难以|并非|尚无|尚未|尚难|未|仅|只|不|无从|缺少|缺乏|没有|限制|相对|涉及|有限|受限于|同时|混杂|交织|即使|敏感|包含零|仍需|仍有|也可能|局部|短期|约束|考察范围')
PROTECTED=re.compile(r'[0-9A-Za-z%％#①-⑳≠≥≤+=±《》“”‘’【】「」\[\]（）()：；]|[零一二三四五六七八九十两百千万]+(?:年|月|季|周|天|日|倍|成|户|家|元|次|笔|项指标|个|期|组样本)|之所以|如果|若|除非|由于|源于|因为|因此会|进而|造成了|后果|通过.{1,9}方法|故而|从而|取决于|否则|为此|此外还|原因|解释变量|另一个|另外一|举例|例如|具体而言|定义|约定|计量单位|计量方式|传导至|测量误差|高估|低估|遗漏|偏误|衰减|混入|支付|承担|偿付|垫付|折算|真实值|误差项|验证了|结果表明|发现|显著(?:为|提高|增长|下降|增加|改善)|不显著|通过.{0,5}检验|没有影响|没有作用|不存在|相反|等于零|为零|上界|下界|临界值|反例|应当控制|进一步(?:采用|使用|剔除|检验|考察)|今后可|我们将|除了|除.{1,15}外|认为|提到|指出|文献|学者|证实|访谈|有助于|却|只有在|反映在|需要用|由此产生|政策建议|需要进一步|直接观测|必然|不可忽视|不容忽视|不能忽略|危害|前提是|应予|所需|可能(?:引发|造成|使|增加|减少|低估|导致)|就会|并不排除|不能排除|未能排除')
# Contrast classes are checked by family. A nearest-neighbour search will nearly
# always rank "high" and "low" or "short" and "long" as close neighbours.
DIMENSIONS=[
 '短期 即时 当期 近期|长期 长远 持久 中长期 持续 延续',
 '国内 境内|国外 境外 海外','本市 本地 省内 本省 当地|省外 异地 外地',
 '高技能|低技能','高收入|低收入','大型 大企业|小型 小微 中小','东部 沿海|西部 内陆|中部',
 '男性 男职工 男女|女性 女职工 男女','城市 城镇 城乡 市区|乡镇 农村 乡村 城乡',
 '行业 部门|企业 厂商 公司|地区 跨区 区域|个体 个人 职工 用户 顾客 居民 劳动者 个人层面|家庭 住户',
 '国有 国企|民营 私营 民企','新增 新进入 增量|原有 在册 存量 存续',
 '净收益 净得 净额 净利润 净收入|毛收益 毛利','首笔 第一笔|尾款 余款 其余款项|全额 全款 全部货款',
 '支出 费用 开支|收入 营收 工资|利润 盈利|产出 产值|生产率|销量 销售量|价格 售价|成本|投资|数量|利率|融资|消费|补贴 补助|出口|进口|就业|用工|需求|供给',
 '现价 名义|不变价 实际购买力','按月 月度|年度 按年|按季 季度','税前|税后','全样本|子样本','中位数|均值 平均',
 '数量|质量|金额|占比 比例|概率','政策前 实施前|实施后 政策后','上涨 提高 上升 上调|下跌 下降 降低 下调']
CLASSES=[re.compile('|'.join(map(re.escape,variants.split())))for group in DIMENSIONS for variants in group.split('|')]
EXCUSE=re.compile(r'尚难|不宜|不能|没有|并未|不含|尚未|只|仅|未能|未(?:含|计|作|涵盖)|不代表|无法|不足|未按|缺少|难以|无从|未通过|未达|不能拒绝|未纳入|未涉及|未覆盖|未追踪|未区分|不显著|未观察')
DOC=re.compile(r'(?m)^(?:#+|[>【\[｜]|[一二三四五六七八九十]+、|注[：:]|附[表录]|参考文献|[0-9]+\s*[.、])')
def axes(a,b):
    return [k for k,pr,claim in AXES if claim.search(b) and pr.search(a)]
def unechoed(a,b,lex):
    switches=[z.group(0) for c in CLASSES if (z:=c.search(b))and not c.search(a)]
    if lex:
        x=lex.hits(a)
        for term in sorted(lex.hits(b)-x):
            if lex.terms[term]not in TERM_FAMILIES:continue
            if term=='点估计' and not re.search('(?<!断)点估计',b):continue
            if term in ('因果关系','因果效应','异质性','组间差异','相关关系','异质性分析','点估计','经济意义','尾款')and axes(a,b):continue
            if term not in a:switches.append(term)
    return sorted(set(switches))
def cues(left,t):
    if not left or not CAUTION.search(t) or len(t)>99 or len(t)<10 or t.count('，')>3:return None
    # Only the nearby prose is a source, never table headings or different sections.
    a=left.rstrip()
    if not a.endswith(('。','；')):return None
    last=re.split(r'[。！？；\n]',a[:-1])[-1].strip()
    if len(last)<8 or DOC.match(last)or re.search(r'引文|“|”|认为|举例|例句|有人说|学者|文献|根据下列|表中|并非如此|但有人认为',last):return None
    if LIMIT.search(last)and axes(last,t):return last[-245:]
    return None
def retrieve(todo):
    chosen=[(l,a,t)for i,l,r,t,left,after,ex in todo if (a:=cues(left,t))]
    result={}
    if chosen:
        for (l,a,b),(whole,tail,evidence)in zip(chosen,pairsims([(a,b)for l,a,b in chosen])):
            result[l]=(a,round(max(whole,tail),5),evidence)
    return result
def infer(a,b,sim,prob,lex):
    kinds=axes(a,b)
    changes=unechoed(a,b,lex)
    s={'类型':kinds,'相似度':sim,'依据':a[-115:],'新增口径':changes,'用途':'仅对读'}
    if not kinds or sim<.45:return s
    if changes or len(kinds)>1 or PROTECTED.search(b) or not EXCUSE.search(a):return s
    if any(v in kinds for v in ('福利核算','识别条件')):return s
    if re.search('需要|进一步|在.{1,20}下|证明了|需求弹性|原因|准入|实际发生|保守|首要|异质性分析|本文采用|不一致|可能是|特别是|倘若|难以排除|不能排除|此前|无论|必须|样本选择|唯一|不意味着.{0,8}(?:没有|不存在|不再)',b):return s
    # Require two independent cues. A semantically close sentence may change the subject.
    name=kinds[0]
    fine={
     '统计差异': r'(?:差异|差额|检验|组间|差值|交互|组别|系数差|之差).{0,20}(?:不显著|未通过|没有通过|未达|不具有|未拒绝|包含零|跨过零)',
     '适用人群':r'不宜.{0,9}(?:推广|外推)|不能.{0,8}(?:推广|照搬|外推|推及)|不在.{0,10}范围|未涵盖|仅适用|只适用|不适用|仅限于',
     '观察期限':r'(?:未|无法|不能|尚难|难以|不|尚无).{0,13}(?:延续|持续|长期|后续|持久|未来)|长期.{0,9}(?:未知|不明|存疑|难以)',
     '因果方向':r'(?:无从|不能|尚未|难以|无法|未能|不能据此|不作|不具备).{0,12}(?:因果|归因)|仅.{0,8}相关|只.{0,10}相关',
     '解释渠道':r'(?:不能|尚未|无法|难以|未能|无从).{0,13}(?:判断|判别|剥离|确定|区分|拆解|分离|辨识|识别|分解|分清|分辨|检验)',
     '观察单位':r'(?:不能|尚未|无法|难以|未能|无从).{0,15}(?:判断|匹配|区分|识别|跟踪|确定|追踪|观测|记录|知道)',
     '收付口径':r'(?:不能|无法|没有|不|未).{0,10}(?:净收益|净利润|净额|全额|到账|收齐|付清|收款)'}
    if not re.search(fine[name],a):return s
    if not re.search('(?:难以|尚难|不能|不足以|不宜|未能|不应|不可|无从|无法|不代表|不意味|不具备|无法据此|仅限于|只适用|仅适用|不等同|不构成)',b):return s
    # No new independent noun phrase inside a claimed restatement. An unseen population
    # such as a labour group, region or product is a reason to keep a qualification.
    if not payload_matches(a,b,name):return s
    if (sim>=.58 and (prob>=.55 or sim>=.66)) or (name in ('解释渠道','因果方向','统计差异') and sim>=.51 and prob>=.83):
        s['用途']='可删重复句'
    return s
# Strip only a small vocabulary of inferential wording. Residual phrases have to be
# recoverable from the antecedent. Never discard a domain noun as "editorial".
_FUNCTIONS="""然而 因此 因而 所以 据此 由此 上述 这两 这些 这种 这个 这一 该项 现有 目前 当前 研究 本文 我们
单凭 直接 简单 单独 进一步 认为 无法 不能 无从 不宜 不应 不可 不足以 尚未 未能 尚难 难以 确认 认定 推断 断言 意味着
判断 计算 已经 说明 统计上 显著 识别 解释 解读 观察到 估计 证明 证据 发现 结果 结论 效应 作用 确定 概括
断定 得出 认为 数据 材料 资料 出现 产生 作为 推广到 推广至 推及 外推至 外推到 套用 全部 所有 直接推广
异质性 因果联系 因果关系 因果效应 区分 两者 二者 各自 分离 分别 贡献 剥离 变化 发生 变动 怎样 如何 何时 具体
差别 差异 两组 组间 有所 相应 影响 样本期内 样本中 个体 单个 各项 推论 反映 持久 最终 仅限于 只适用 仅适用
不等同于 视为 提供了 存在 关系 所致 而异 之间 立即 至多 直接 反映 产生 方向 表明 各有 明确 足以 使用 变为 仍然 适用于""".split()
_FUNCTIONS += '尚无法 尚不能 尚不足以 效果 政策效果 数额 金额'.split()
_FUNC=re.compile('|'.join(map(re.escape,sorted(set(_FUNCTIONS),key=lambda z:(-len(z),z)))))
def payload_matches(a,b,kind):
    t=b
    if kind=='收付口径' and re.search('其余款项|尾款|余款',a) and re.search('收款|收到|到账|到款|收讫',a):
        t=re.sub('尾款|付清|结清|收齐|何时',' ',t)
    if kind=='适用人群' and re.search('非|不在|排除|未',a):
        t=re.sub('本地|当地',' ',t) if re.search('本市|本地|本省|当地',a) else t
        t=re.sub('未(?=参|就|上|登|签|获|投)',' ',t) if re.search('非参|未参|未登|未就|未签|未获|未投|未上',a) else t
    if kind=='因果方向' and re.search('因果方向|相关关系|因果关系',a):
        t=re.sub('带动了?|造成了?|推动了?|引发了?|导致了?|提升|引起了?',' ',t)
    if kind=='统计差异' and re.search('组|分组',a):t=re.sub('而异|远近',' ',t)
    t=_FUNC.sub(' ',t)
    for x in re.split(r'[ ，、。把将就与和的而或中在其所因但仍也对为有这并给从据按上了到时于以之则地当可]',t):
        if x and x not in a:return False
    return True
