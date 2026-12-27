"""Evidence-first deletion. All ranges point to the unaltered reader text; no generated words."""
import hashlib,re,json
from pathlib import Path
from reader37 import lexicon,score,windows
from context37 import TERM_FAMILIES
from logic37 import redundant
from scope37 import CAUTION, retrieve, infer, unechoed
import purpose37
def digest(text):return hashlib.sha256(text.encode('utf-8')).hexdigest()
def split_spans(text):
    section=0;offset=0;fence=False;quote=False
    for raw in text.splitlines(keepends=True):
        p=raw.strip();start=offset+len(raw)-len(raw.lstrip());offset+=len(raw)
        if not p or re.fullmatch(r'\[\[[A-Z0-9]+\]\]',p):continue
        section+=1
        if p.startswith(('~~~','\x60\x60\x60')):fence=not fence;continue
        if fence or p.startswith(('#','>','|','[','图表来源','参考文献','注：','资料来源：')):continue
        if p.count('“')!=p.count('”')or p.count('「')!=p.count('」'):
            quote=not quote;continue
        if quote or any(c in p for c in ('\x60','$$','<table','|')):continue
        # Skip sentences that intersect a quote. They may report someone else's warning.
        depth=0;a=0
        for k,c in enumerate(p):
            if c in '“「《【（[':depth+=1
            if c in '”」》】）]':depth=max(0,depth-1)
            if c in '。！？' and depth==0:
                if c=='。'and k>a:yield section,start+a,start+k+1,p[a:k+1]
                a=k+1
HEAD=re.compile(r'^(?:(?:在此|这里|还|另|也|最后|尤其|特别|有一点|我们|笔者|本文|另有一点|另外|首先|对此|需要时){0,3}(?:有必要|需要|值得|须|应当|应|还需|需|必须|有一点需要)(?:再|特别|专门|郑重|专门再|特别再|进一步|额外|格外|加以|着重|再次){0,3}(?:说明|提醒|注意|提请注意|强调|指出|申明|交代|澄清|留意)(?:读者)?(?:的(?:一点)?是|一点的是|一点)?|为(?:免|避免|防止)(?:理解上产生|引起|产生)?(?:歧义|误读|误解|不必要的误解)(?:，(?:我们)?(?:还需|需要|有必要)?(?:强调|指出|说明)(?:的是)?)?)[，：,]\s*')
NEG=re.compile(r'不能|不足以|不代表|不宜|并未|并非|不意味着|不支持|谈不上|尚难|尚无|不应|无法|难以|只(?:是|能|可|属|宜|能算)|至多|谨慎|审慎|过度|尚待|有待|初步|不可|不等于|为时过早|不过是|慎重|局限|保留态度|直接推断|不确定|提醒|不保证|需要注意|值得注意|推论|未必')
HARD=re.compile(r'[0-9①-⑳%a-zA-Z±≥≤≈=∑]|[零一二三四五六七八九十百千万两]{1,6}(?:天|年|月|周|倍|家|元|户|次|所|名|笔|期|个|岁)|仅限|不含|限于|不包括|限在|只适用|从未|未计|剔除|将.{0,9}设为|保留在|只覆盖|截至|取值|区间|报告期|分母|分子|调整后|口径|度量|测算时|定义|计入|样本选择|没有观察|并未观察|反向|遗漏|标准误|识别假设|排除性|样本较小|支付|承担|垫付|偿付|偿还|由.{1,15}负担|偏误|低估|高估|不显著|不拒绝|无法拒绝|未通过|组间检验|非随机|匹配|纳入|分组依据|检验力|共线性|在.{1,12}条件下|除非|若|之所以|源于|取决于|原因|由此产生|由于|因为|缘于|否则|从而|后果|可能使|可能导致|会造成|受制于|受到|在于|来自|仍包含|不能排除|难以排除|无法排除|并不意味着.{0,14}(?:为零|不存在|相等|无效|没有效应)')
CITE=re.compile(r'[「」“”‘’《》【】\[\]『』"：；;（）()]|曾指出|受访|问卷|引文|原话|访谈|条款|原文|应答者|下列|附录|见表|见图')
NEXT=re.compile(r'^\s*(?:这(?:一|种|个|项|些)(?:局限|限制|问题|约束|顾虑|提示|前提|不足|假设|解释|警告|界定|判断|担忧|提醒|推断|难点|疑问|担心|风险)|据此|正因如此|为此|由此|基于此|有鉴于此|针对|为消除|为克服|考虑到这一|对此|为缓解|上述(?:限制|局限|问题|争议|疑虑|风险|假设|原因|不足))')
VOID=re.compile(r'(?:谨慎|审慎|慎重|克制|谨防|小心|审视|保留态度|有待.{0,12}(?:验证|研究|检验|证实|确认|观察|探讨|考察)|仍需.{0,10}(?:检验|研究|验证|观察|证实)|保持.{0,6}分寸|过度(?:解读|阐释|引申|延伸|解说)|过[分于](?:肯定|绝对|解读|推断|延伸|引申|夸大|武断)|夸大|赋予过多|不宜.{0,6}(?:推论|延伸|引申|绝对化)|不可.{0,5}一概而论|不应.{0,8}绝对化|为时过早|还需.{0,10}(?:验证|研究|检验)|尚待.{0,5}检验|下定论|做出定论|作出定论|遽下结论|肯定的(?:判断|结论|解释|回答)|更(?:强|一般|为确定|为严格|为广泛|为肯定|明确|为明确).{0,5}(?:结论|解释|推断|判断|证据|推论|说法)|不能.{0,10}定论|过强.{0,4}(?:推断|结论|引申|推论|判断|解释)|确凿.{0,4}(?:判断|结论|证据)|初步(?:的)?(?:线索|判断|发现|认识|迹象|支持|证据|结论)|提示性(?:的)?(?:线索|证据|发现|结果|意义)|只宜视作|作为参考|方向性.{0,3}参考|仅供参考|以偏概全|盲目乐观|留有余地|不确定性较大)')
SCOPE=re.compile(r'异质性|因果|因果效应|作用渠道|传导路径|机制|外推|推广至|推广到|适用于|样本外|净收益|净回报|净利润|全额|整笔|分组|更强|更大|两组|组间|强弱|同比|实际收入|真实收入|实际购买力|生产率|全体|全部|增加了|促进|改善|实际效果|消除|政策效果|该政策|对照组')
PREMISE=[
 ('分组检验',r'异质性|不同组|组间存在|两组.{0,5}差|组际|(?:更强|更大|更为有效|更明显|谁更|越强|越大|更有效|更受益)',r'组间.{0,20}(?:不显著|未达|未通过|不能拒绝|没有显著|未发现)|(?:两组|分组|组别|组际|系数|差异).{0,16}(?:差异不显著|差别不显著|并不显著|无显著差异|不存在显著|未达到显著)|(?:不|未能|不能|无法)拒绝.{0,20}(?:相同|相等|无差异|系数一致)|(?:交互项|差异|系数差|差值).{0,30}(?:不显著|跨越零|包含零)|分组.{0,12}(?:未检验|未作|未比较)'),
 ('因果方向',r'因果|直接归因|归结为',r'(?:尚未|未能|没有|不宜|无法|不能|不作|并无|不具备|并未|不足以).{0,14}(?:识别|确定|推断|作出|解释|判定|证明|揭示|推论|建立|推知|确立|支持|归因|判断).{0,12}因果|(?:只能|仅仅|只|仅)(?:识别|反映|描述|表明|解释|观察到|说明|测得|揭示|给出|捕捉|报告).{0,16}(?:相关|关联)|因果方向(?:尚|仍)?不明'),
 ('作用渠道',r'机制|传导|作用渠道',r'(?:未|没有|不能|尚未|无法|不涉及|并非).{0,9}(?:检验|识别|揭示|确认|验证|考察|分析|测试|研究|证明).{0,8}(?:机制|中介|渠道|传导路径)'),
 ('样本范围',r'外推|推而广之|推广到|推广至|适用于所有',r'(?:不能|不宜|难以|无法|不可|没有|不应|未尝试).{0,5}(?:外推|推而广之|推广到|推广至)|(?:只适用|仅适用|仅限)于'),
 ('盈亏判断',r'盈利|利润|收益改善|毛利|盈利能力',r'(?:毛利|盈利|利润|收益).{0,28}(?:不显著|难以拒绝|无法拒绝|未达|没有显著|未通过|精度较低|包含零|跨越零)|(?:无法|不能|难以)拒绝零效应'),
 ('效果未定',r'(?:显著|方向|效果|提高|下降|增加|减少)',r'(?:(?:系数|变动|结果|估计|效应).{0,15}(?:不显著|未达到|未通过|无法拒绝|不能拒绝|跨越零))')]
KEY_DETAIL=re.compile(r'异质性效应|因果效应|因果关系|组间差异|相关关系|中介效应|统计显著|经济意义|点估计')
PARAM=json.loads((Path(__file__).resolve().parents[1]/'assets/policy37.json').read_text('utf8'))
def number_set(s):
    return set(re.findall(r'[\-+−]?\d+(?:\.\d+)?(?:%|％|个百分点|天|万元|元|个月|个|年|家|组|次|小时|公斤|户|万|周|人)?',s))
def technical_hits(s,lex):
    return sorted(t for t in lex.hits(s) if lex.terms[t] in TERM_FAMILIES or re.search(r'口径|成本|经营|资产|交易|定价|收益| Elasticity|弹性|外部性|效率|现金流|就业|投资|企业|利率|收入|资本|劳动|风险|贷款|价格|增长|杠杆|产出|样本|工具变量|平行趋势|政策|人口|行业|设定|变量|系数|总量|就业|工资|参与率|固定效应',t))
def cover(s,a):
    for name,key,ev in PREMISE:
        if re.search(key,s):
            m=re.search(ev,a)
            if m:return name,m.group()
            if name not in ('效果未定','盈亏判断'):break
    return '',''
def permitted(part,a,after,prob=0.,neutral=0.,lex=None):
    """Returns an evidence type and a local source. A classifier may propose; it never overrides a first-use fact."""
    if not a or not part or NEXT.match(after) or len(part)>102 or CITE.search(part) or HARD.search(part):return None
    if re.fullmatch('(?:在一定程度上，|总体而言，|据此，|从这一点看，)?(?:这|这(?:一|些)结果|上述(?:发现|证据|结果))(?:似乎|或许|可能|大致)?(?:在一定程度上)?(?:仅|只|至多)?(?:为|给)(?:这一|上述|该|前述)(?:判断|假设|解释|看法|结论)(?:提供了?|带来了?)(?:某种|一定的|一些|一点)?(?:初步|有限|间接|微弱)的?(?:支持|佐证|证据)。?',part)and re.search('方向一致|符合|一致|支持|印证|相符|得到验证|相同',a):
        return '前文已给出判断及依据，空泛复述没有新增条件',a[-86:]
    if part.endswith(('？','！')):return None
    t=part.strip(' \n，。')
    # An exact repeated transition sentence can be safely removed only next to its copy.
    if len(t)>8 and a.rstrip('。').endswith(t) and (NEG.search(t)or VOID.search(t)):return '紧邻原句重复',t
    clip=redundant(part,a)
    if clip and (lex is None or all(w in a or KEY_DETAIL.fullmatch(w) or w in ('异质性','异质性分析')for w in technical_hits(t,lex))):return clip
    if re.fullmatch('(?:因此|故|据此|这)?(?:我们)?(?:仍|也|尚)?(?:不宜|无意|不能|难以|无法|并不打算)(?:仅据此|据此)?将(?:上述|这些|本研究|这一|前述|该)(?:的)?(?:结论|发现|结果|规律)(?:直接|简单)?(?:推广至|外推至|推广到|外推到)(?:全部|所有|其他)([一-龥]{2,6})',t):
        if re.search('不宜|不应|没有|不能|难以|无法',a)and re.search('推广|外推',a)and t[-2:] in a and not re.search('海外|境外|外国|特定|民营|国有|小微|大城市|中部|少数|年轻|老年',t):
            return '本段已说明同一对象的适用范围',a[-105:]
    if re.fullmatch(r'至于能否(?:作出|得到|形成|得出)(?:更强|更一般|更确定)的(?:结论|判断|推论)，(?:仍|还)?(?:有赖于|需要|取决于)(?:今后|未来)?进一步(?:的)?(?:研究|论证|探讨|验证)',t):
        return '未指明新增材料或检验对象的展望',a[-86:]
    if re.search('两组.{0,18}(?:没有通过|未通过|不显著|并不显著|无显著差异)',a) and re.fullmatch('这(?:也|仍)?(?:并)?不意味着(?:我们)?(?:就)?可以(?:就此|贸然|直接|轻易|毫无保留地|毫无疑问地)?(?:断言|认定|认为|确定|确认)(?:存在|有)(?:这种|此种|这一)(?:差别|差异)',t):
        return '前文已有组间检验的判断',a[-100:]
    if re.fullmatch('(?:且|仍|也|因而|因此|故|从而|但|据此|这)?(?:目前|还|也|就|仍|尚|暂){0,3}(?:无法|不能|不足以|难以|未能|难以据此|不能据此)(?:直接|据此|进一步|明确)?(?:认定|确认|肯定|断定|判断|得出|说明)(?:其|存在|有)?(?:显著的|显著|明显的)?([一-龥]{2,7}?)(?:得以|获得|有|已有|会|能够|得到|出现|有所)?(?:显著|稳定|明显)?(?:增加|提高|上升|提升|减少|改善|下降)',t):
        # An explicit null test in the same context is required. Low precision alone is insufficient.
        match=re.search(r'(毛利|净利润|利润|收益|盈利|工资|收入|产出|销量|违约率|成本|效率|就业|报损|工时|库存|周转率)',t)
        if match and re.search(re.escape(match[1])+r'[^。！？]{0,62}(?:不显著|不具备统计显著性|未达.{0,6}显著|无法拒绝零效应|不能拒绝零效应|难以拒绝零效应|未通过.{0,8}检验)',a) and not re.search('长期|总体|人均|社会|净额|具体|可持续|平均|相对|部分|净利润|效益|显著更',t):
            return '同一指标的统计判断已表达',a[-100:]
    # Never erase a new observation followed by a generic caveat. A separable suffix
    # was already considered on its own, with a separate check of the left clause.
    if re.search(r'改变|发生|形成|升至|降至|翻番|扩大|降低|上升|下降|增长|减少|提高|回落|维持|增加|缩小|改善|增强|反弹|进而|除非|意味着|表明|发现|导致|与之相反|行业间|更加|更快|更慢|遭受|并非均|集中于|集中在|覆盖|有关联|转为|转移|转向|仍有|持续|维持|趋同|转嫁|解释为|传导至',t):return None
    if '，' in t and not re.match(r'^(?:但是|然而|不过|因此|故|对此|从而|同时|当然|于是|所以|可见|由此可见|总之|总而言之|据此|总体而言|但|因而|综上|此外|相应地|至于能否.{2,30}|(?:这|此|以上|目前|该|上述|这些|其|由此).{0,14}(?:线索|参考|判断|结论|证据|结果|提示|发现|定论|认识|推断|解释|解读))，',t):return None
    kind,proof=cover(t,a)
    if kind=='盈亏判断' and '精度较低' in proof and not re.search('不显著|未达|拒绝|包含零|跨越零',a):return None
    if re.search('这(?:一)?(?:差别|差异)|这种差别',t)and re.search('两组|组间',a):
        aux=re.search(r'(?:两组|组间).{0,16}(?:未通过检验|不显著|并不显著|没有通过检验)',a)
        if aux:kind,proof='分组检验',aux[0]
    if re.search('(?:异质性|组间|两组|因果|中介|机制|推广|外推|检验|显著|效果|作用|结论).{0,18}(?:仍需|应当|需要|值得|有必要).{0,8}(?:单独|分别|进行|检验|识别|处理|纳入|考虑)',t):return None
    # A novel named object, amount or unit always takes precedence.
    if lex is not None:
        new=set(technical_hits(t,lex))-set(technical_hits(a,lex))
        if kind:new={z for z in new if not KEY_DETAIL.fullmatch(z) and not (kind=='分组检验'and z in ('异质性','异质性分析'))}
        if new:return None
    if re.search(r'不(?:意味着|等于|代表).{1,16}(?:无|没有|零|不变|不存在|不重要|已经|均|必然|一定)|纯粹|同时还|消失|短期|长期|样本期|不同年份|遗漏|的原因|混杂|渠道之一|极端|例外|基于.{1,8}假设|条件是|不能据此忽略|偏差|可能影响|的可能性|反事实|至少|最多|下界|上界|非线性|不能简单相加|名义|实际购买力|处理效应|需要区分|只针对|受限于|缺少|资金|对照|前提|测量误差|系数绝对值|经济效应|低收入|高收入|长期效果|持续性|逆向|变量|后续.{0,12}采用',t):return None
    if not (VOID.search(t) or NEG.search(t) or re.search('过早|过强|过度|夸大|初步|有待',t)):return None
    if kind and not re.search('变化方向与|可能源自|原因|仅限|特定地区|另一|非线性|中介变量|先于|真实作用|全样本|所有地区|政策工具',t):
        # Inference words only. A new branch of the argument is a different action.
        infer=bool(re.search('不能|未能|不宜|难以|尚难|尚不足|无法|不应|不可|尚无|没有.{0,4}证据|不足以|不代表|未必|仅能|只能|并不|未足|不能据此|只属',t))
        if infer and (prob>=PARAM['repeat_min'] and prob-neutral>=PARAM['context_gain'] or VOID.search(t) and re.search(r'断言|确凿|定论|绝对|过强|提示性|谨慎|为时过早|下结论|线索|仅供参考',t) or kind=='分组检验' and re.search('毫无保留|确定无疑|毫无疑问|武断地',t)):
            return '已交代'+kind,proof
    if SCOPE.search(t) or re.search('不(?:表明|说明|意味着|等于|代表)|没有|未必|一旦|如果|虽然|考虑到|将会|只在|同样|不可忽略|表明.{1,6}变化|重新|未观察|作用于|差异|属于|缺乏|研究设计|构成|影响因素|特征|经营|单位|价格|下降|提高|减少|增加|不利|相反|未来可|本文将',t):return None
    if re.search(r'请勿|须从|限定于|在.{1,8}之外|针对|进行.{1,6}(?:分析|估计|考察|讨论)|不能把.{1,10}当作|范围内.{1,8}有效',t):return None
    if re.search(r'^(?:这|以上|上述|该|其|目前)(?:.{0,8})(?:仅是一种|只是一种|不过是|至多是一种)(?:提示|线索|初步判断)，(?:不|尚|难).{0,9}(?:结论|定论|判断)$',t):
        return '重复提示读者自行判断',a[-86:]
    if re.fullmatch(r'至于能否(?:作出|得到|形成|得出)(?:更强|更一般|更确定)的(?:结论|判断|推论)，(?:仍|还)?(?:有赖于|需要|取决于)(?:今后|未来)?进一步(?:的)?(?:研究|论证|探讨|验证)',t):
        return '未指明研究对象或方法的展望',a[-86:]
    if VOID.search(t):
        if prob>=PARAM['empty_min'] or re.fullmatch(r'(?:因此|由此可见|当然|总之|总而言之|据此|总体而言|不过|因而|对此|但是|但|同时|故)?，?(?:对于|对|上述|这些|这种|该|本|这一|以上|本项|此|我们|前述|当前|有关|这里|研究|实证|估计|分析|结果|发现|推断|解释|含义|结论|数据|证据|判断|的|解读|时|仍|需|须|还|应|要|当|有待|保持|特别|予以|加以|有|必|以|在|一定|必要|相应|理解|注意|态度|结果的解释|，)*(?:谨慎|审慎|慎重|克制)(?:对待|解释|解读|看待|理解|判断|态度|把握|的态度)?',t):
            return '没有新增事实的提醒',a[-86:]
    return None


# A sentence without a new referent, reason or operation can still carry a
# non-trivial negative (e.g. "不能得到这个结论"). Require a rhetorical cue and
# complete lexical coverage, then check that the neighbouring text stands alone.
_ASIDE=set("""在 对 就 于 关于 对于 因此 由此 据此 可见 因而 不过 但是 然而 当然 也就是说 与此同时 同时 总之 故 总体 总体而言 总的来看 综上所述
除此之外 需要说明的是 需要注意的是 值得注意的是 特别 这里 当下 的 与 和 着 来 作 予以 加以 和对 是 将 把 作出 做出 赋予 视为 当作 看作 看待
我们 本文 本研究 读者 现阶段 目前 现有 从中 既有 以上 上述 前述 相关 此 对此 该 这一 这一点 这 本项 该项 这一项 这些 这样的 这种 此类 此项 其 这些都 这些结果 这一结果 这样
解释 解读 理解 看待 看待时 阐释 推断 分析 估计 推论 结论 研究 结果 含义 认识 发现 判断 实证 证据 支持 线索 数据 表述 检验 验证 论证 检验与论证 探讨 考察 确认 佐证 考量 证实 讨论 考证 观察 定论 说法
时 时仍 时应 时还 时需 中 上 给 以 之 仍 还 须 尚 也 更 再 就 应 需 要 仍需 还需 仍须 尚须 尚需 必须 需要 有必要 继续 进一步 反复 另行 不妨 后续 今后 未来 应当 只能 只宜 只应 仅 仅供 作为 有待 尚待
保持 秉持 抱有 持有 留有 有所 保留 予以 对待 态度 分寸 留意 对其 一定 必要 足够 适当 相当 过大 程度 十分 一种 意义 一定程度上 格外 更加 特别 尤其 相对 极其 足够 谨慎 审慎 慎重 克制
不能 不宜 不应 不可 足以 不足以 难以 尚难 暂 暂时 直接 得出 过度 过于 过分 过多 过强 武断 绝对 强 肯定 确定 确切 明确 确凿 轻易 贸然 过早 匆忙 下 任何 区别 过高 夸大 初步 更强 广泛 一般 仅作 参考 谨防 延伸 引申 仅仅 未免 为时过早""".split())
_ASIDE_RE=re.compile('|'.join(map(re.escape,sorted(_ASIDE,key=lambda w:(-len(w),w)))))
_ASIDE_INTENT=re.compile(r'谨慎|慎重|审慎|克制|有所保留|过度|赋予过多|过于|过强|过分|夸大|不妨.{0,12}初步|(?:有待|尚待|仍需|还需|仍须|需(?:要)?进一步|仍有待|尚需|还要).{0,17}(?:验证|论证|检验|观察|证实|确认|探讨|考察|研究)|为时过早|仅供参考')
def empty_aside(t,before,after):
    if not before or not before.rstrip().endswith('。')or NEXT.match(after):return False
    if not 7<=len(t)<=56 or not _ASIDE_INTENT.search(t) or re.search(r'[^一-龥，。]',t):return False
    if re.search('不必|无需|无须|不需要|没有必要|过于(?:谨慎|慎重|审慎)|不应(?:过于)?(?:保留|谨慎)|拒绝|不成立|相反|不支持|并不|不能直接得出这一结论|尚不能得出上述结论|须区别|区别对待|这种态度',t):return False
    if len(re.split('[。！？\n]',before.rstrip()[:-1])[-1])<6:return False
    return not _ASIDE_RE.sub('',t.strip('。')).replace('，','')

def hazard(whole,t):
    if re.fullmatch(r'(?:对于|对|就|至于|关于|在解读|在解释|在理解|考虑到|鉴于|根据|基于|由于|从)(?:这|此|那|上述|这一|以上|前述|我们|当前|本文|目前|现有|实证|估计|研究|发现|分析|判断|结论|结果|的|解释|解读|而言|时|看|项|一|些|类|种|阶段|数据|证据|材料){1,9}',t):return True
    if re.fullmatch('(?:这一|该|这项|这些|上述|此|以上|前述|我们的|现有|相关|这些实证)(?:研究|估计|分析|检验|实证|论证|数据|主要|初步|观察|核心|结果|发现|结论|判断|证据|的|事实|解释){1,5}',t):return True
    if len(t)<4 or re.search(r'(?:尽管|虽然|不仅|不但|既然|无论|一方面|其一|一是|首先|如果|即使|一则|前者|一来|第一，)',whole) and not re.search(r'(?:但是|然而|仍然|却|但|另一方面|其二|二是|其次|则|后者|二来|第二，)',whole):return True
    return False
def body_parts(t):
    # All candidate suffixes are assessed independently. A comma alone never licenses a cut.
    if not t.endswith('。') or CITE.search(t):return []
    found=[]
    for c in re.finditer(r'[，,](?=(?:但|故|因此|也|这|其|尚|仍|还|不|只|并|最多|至多|难|据|由|现|未|解释|解读|对于|我们|且|至于|不得|对上|对此|以上|从而|所以|因而|除|需要|在这|有待|暂|仅|无|反|值得|应))',t):
        s=t[c.end():]
        if c.start()>=6 and 6<=len(s)<=82 and (VOID.search(s) or NEG.search(s)):found.append((c.start(),s))
    return found[-6:]
def propose(text,locks=(),phrases=None,allowed=None,disable_terms=False):
    """Keep source immutability, paragraph boundaries, quoted evidence and substantive negatives."""
    phrases=phrases or {};lex=None if disable_terms else lexicon()
    edits=[];audit=[];notes=[];todo=[];batches=[]
    for i,l,r,t in split_spans(text):
        if i in locks or allowed is not None and i not in allowed:continue
        if not (NEG.search(t) or VOID.search(t) or HEAD.match(t) or CAUTION.search(t) or _ASIDE_INTENT.search(t) or purpose37.CUE.search(t) or purpose37.COVER.search(t) or purpose37.seek(t) or purpose37._META.fullmatch(t) or re.search('应防止|不要过|更强的|未宜|下定论|无意将|外推到|只宜视|提供了?.{0,5}(?:支持|佐证)',t)):continue
        if any(x in t for x in phrases.get(i,[])):continue
        if re.search(r'[“”‘’「」【】《》\[\]『』"]',t):continue
        left=text[max(0,l-6000):l].rstrip()
        left=re.split(r'\n(?:#{1,6}\s+\S+|[一二三四五六七八九十]+、[^\n]{1,36})\n',left)[-1]
        after=text[r:r+150].lstrip()
        local=left[-210:];ex=[(0,t)]+body_parts(t)
        for cut,s in ex:
            pre=(local+t[:cut])[-245:]
            if len(s)>166:
                # Long mixed statements are only processed by the structural splitter below.
                batches.append((pre,s[:128]))
            else:batches.append((pre,s))
        todo.append((i,l,r,t,left,after,ex))
    pred=score('econ',batches+[('',b)for a,b in batches],without_terms=disable_terms)
    refs=retrieve(todo)
    cross=purpose37.prepare(todo)
    cur=0
    for i,l,r,t,left,after,ex in todo:
        cnt=len(ex);pp=pred[cur:cur+cnt];base=pred[len(batches)+cur:len(batches)+cur+cnt];cur+=cnt
        local=left[-210:]
        q=dict(段=i,位置=[l,r],原句=t,语境概率=pp[0],去上文冗余分=base[0][1],记录='保留')
        audit.append(q);group_start=len(edits)
        def add(x,y,c,why,evidence,sub=0):
            # Deletion and punctuation only. Anchored texts are excluded before this function.
            if not 0<=x<y<=len(t) or c not in ('','。','，','；'):raise ValueError('删改范围不成立')
            if t[x:y]==c:return
            if q['记录']=='保留原有立场、行为或量级':return
            if purpose37.veto(t[x:y],t,left):
                # A conjunction and its other half must survive together.
                # A failed check cancels every operation in this sentence.
                del edits[group_start:]
                q['记录']='保留原有立场、行为或量级'
                return
            p=pp[sub];q['记录']='直接删改候选'
            edits.append(dict(段=i,起=l+x,止=l+y,删=t[x:y],替=c,理由=why,依据=evidence[-128:],冗余分=p[1],去上文冗余分=base[sub][1]))
        def flag(msg,frag=None):
            notes.append(dict(段=i,句=frag or t,提示=msg))
        # A result can support the next calculation directly. Never drop an
        # explicit reference to a preceding warning or an assumption.
        if NEXT.match(after) or re.search(r'^(\d+[.、]|（[一二三四五六七八九十]）)',t):
            if (after.startswith(('据此测算','据此估算','据此计算','据此推算','由此算得'))
                    and re.search(r'\d|上升|降低|提高|下降|增加|减少',local)
                    and l in cross and purpose37.soft_advice(cross[l],t,lex)):
                add(0,len(t),'','后面的测算直接承接前句的结果，删除未增加条件的提醒',cross[l]['上句'])
            continue
        if re.search(r'(?:以为|误以为|不应说|错误地|原文|引述|评价|误读为|不同意|曾写|问卷|举例说|对比下列|反例|例句|改为|即为|引用|声称|可见下式|原句|他说|如表|题项)[：，]?\s*$',left):continue
        neutralhead=re.match(r'^(?:对此|对(?:该|上述|这一)(?:结论|判断|结果)|以上结果|上述判断|这一结果)(?:仍|还|也|尤)?(?:须|需|应|应当|需要|必须)(?:特别|保持)?(?:审慎|谨慎|慎重)(?:解读|解释|对待|理解|看待)[：，]',t)
        if neutralhead and left and len(t)-neutralhead.end()>=10 and not CITE.search(t[neutralhead.end():]) and not re.match('(?:其原因|原因|例如|否则|其一|但|尤其|一方面|因此|即|以免|特别是|因为|具体而言|包括|在于|以防)',t[neutralhead.end():]):
            add(0,neutralhead.end(),'','后句已给出具体口径，保留其完整表述',t[neutralhead.end():]);continue
        if CITE.search(t) and not (HEAD.match(t)or '一方面' in t):continue
        if re.search('政策前|实施前|缺失|定义为|协议约定|合同约定|代理变量|处理变量',t)and not HEAD.match(t):
            if not VOID.search(t):continue
        head=HEAD.match(t)
        if purpose37.meta_only(left,t,after):
            add(0,len(t),'','句子只对前面的结论作一般性评价，未说明新的理由、条件或做法',purpose37.previous(left))
            continue
        if empty_aside(t,left,after):
            add(0,len(t),'','此句只提醒读者注意分寸。前句的判断及条件完整保留',left[-100:])
            continue
        if l in cross and not re.match(r'^(?:一是|二是|第一|其次|其一|其二|一方面|第二|其三|最后|其四)',t):
            ref=cross[l]
            q['逐项对读']=ref
            why=purpose37.evaluate(ref,t,pp[0][1],lex)
            if why:
                add(0,len(t),'',why,ref['上句']);continue
            follow=purpose37.recheck(ref,t,lex)
            if follow and not head:
                q['逐项对读']['判断']='保留正文，交由执笔者复核前后两处范围'
                notes.append(dict(段=i,句=t,提示=follow,任务='限定复读'))
            elif ref['可检复述'] and min(y['接近度']for y in ref['逐项'])>.56 and not head:
                if not purpose37.equivalent(ref['上句'],t,lex):
                    q['逐项对读']['判断']='本次比对未能支持整句删节'
                elif pp[0][1]>.28 or ref['整句相近']>.61:
                    flag('本句的限定和上文接近。核对两句分别限定了谁、什么时期和哪一项结果。首次提及的区别要留。')
        if l in refs and not CITE.search(t):
            prev,sim,_=refs[l]
            scope=infer(prev,t,sim,pp[0][1],lex)
            q['前文核对']=scope
            if scope['用途']=='可删重复句' and not re.match(r'^(?:一是|二是|第一|其次|其一|其二|一方面|第二|其三|最后|其四)',t):
                add(0,len(t),'','前一句已交代'+scope['类型'][0]+'，本句重复同一判断',prev)
                continue
            if scope['新增口径'] and not VOID.search(t) and not head:
                q['记录']='保留，观察对象或核算范围有变化'
                continue
            if sim>=.5 and scope['类型'] and not scope['新增口径']:
                flag('前文已涉及'+scope['类型'][0]+'。本句可能补充条件或推论，先保留。复读时核对是否确有新增信息。')
        # If a conditional calculation and fee bearer are present, keep them locally.
        # Suppress only general scaffolding. A new distinction about first vs full payment stays.
        pair=re.fullmatch(r'([^：；。]{3,56})：一方面，([^；。]+)；另一方面，([^；。]+)。',t)
        if pair and re.search('假设|举例|情景|演示|测算',pair[1]) and re.search('假设|举例|情形|例如|若|假定|假如|不妨|设有',local):
            core=pair[1][head.end():]if head else pair[1]
            if re.search('(?:净收益|净利润|净额|净回报)',core) and re.search('承担|计入|扣除|净得|抵扣|减去',pair[2]) and re.search('成本|毛利|利息|节省|节约',local) and not number_set(core):
                # The accounting distinction survives in the fee clause. Keep quantitative conditions unchanged.
                if not re.search('假设|示例|情景',core) or re.search('显著|分别|约定|仅限|年度|风险|调查',core):continue
                add(0,pair.start(2),'','算例此前已有条件，保留费用的承担方与核算差别',local)
                add(pair.end(2),pair.start(3),'。','将费用与到账口径分开陈述',pair[2])
                tail=re.search(r'，(?:但|这)?(?:并不|不能|不一定|并不能|未必)(?:保证|意味着|代表|等于)(.+)',pair[3])
                if tail and re.search('首[笔次批]|第一笔',pair[3][:tail.start()]) and re.search('整笔|全额|全款|全部|一次性',tail[1]) and re.search('首[笔次批].{1,34}(?:而非|非指|不同于|不等|未必|并不|不代表|不是|不要求).{0,14}(?:全额|整笔|一次|全款|全部)',left) and not number_set(tail[1])-number_set(local) and not re.search('期限|具体|约定|次月|支付方|结算日|利息|扣|费|条件|除非|要求',tail[1]):
                    add(pair.start(3)+tail.start(),len(t)-1,'','首笔与全额的区别已在前文明确，本句保留试验口径',re.search('首[笔次批].{1,34}(?:而非|非指|不同于|不等|未必|并不|不代表|不是|不要求).{0,14}(?:全额|整笔|一次|全款|全部)',left)[0])
                flag('正文保留假设、费用承担和实测口径。若再调，只校正毛额和净额的称呼，别把假设回款额写成实收额。')
                continue
        if not CITE.search(t):
            # A hanging concessive clause is resolved only when the meaningful assertion remains complete.
            contrast=re.fullmatch(r'(尽管|虽然|虽说)(.{9,100}?)，(?:但|但是|然而|可)(.{6,95})。',t)
            if contrast:
                statement,tail=contrast[2],contrast[3]
                prefix=re.match(r'(?:在)?(?:当前|现有|本项|本次|本研究|本样本|上述|本轮)[^，]{1,38}(?:条件|规模|跟踪期|观察期|窗口|样本|范围|期间|设定)(?:下|内|中)?，',tail)
                simple=tail[prefix.end():] if prefix else tail
                nick,ev=cover(simple,local)
                unitfacts=re.findall(r'(?:\d+|[一二三四五六七八九十]+)(?:个月|年|周|天|家|个|户|人)',tail)
                checked=all(any(u in sent and (not prefix or re.search('跟踪|观察|期限|聚类|样本|规模|中心|抽样|试验',sent))for sent in re.split('[。\n]',left))for u in unitfacts)
                if nick and checked and not number_set(tail)-number_set(left) and (not prefix or re.search('跟踪|观察|期限|聚类|样本|规模',left)) and VOID.search(simple) and not HARD.search(simple) and re.search('提示|线索|初步|审慎|定论|确凿|断言|慎重',simple) and re.search('一致|相符|符合同|符合|更高|更低|有所|扩大|明显|减少|增加|上升|下降|相近',statement) and not re.search('仅限|仅在|长短|低估|偏误|样本选择|只对|排除|后续|可能导致|前提',tail):
                    add(0,len(contrast[1]),'','保留原句中有经济含义的判断',statement)
                    add(contrast.end(2),len(t)-1,'','前文已有'+nick+'，去掉重复的劝诫',ev)
                    flag('保留点估计方向和正式检验的判断，无需再补一层“证据有限”。')
                    continue
            # Empty tails can be cut after a substantive clause. Never delete its antecedent.
            handled=False
            for ix,(cut,frag) in enumerate(ex[1:],1):
                lead=t[:cut]
                if hazard(lead,lead) or re.search('(?:，|、|：|[—的但仅或还])$',lead) or re.match(r'(?:之所以|为避免|所谓|因而存在|如果|假如|虽然|尽管|由于|为此|在.{0,15}(?:下|时|中)$)',lead):continue
                if re.fullmatch(r'(?:在|对于|考虑到|基于|在当前).{0,27}(?:时|上|下|内|而言|中|情形|情况下)',lead):continue
                if not re.search('显著|未通过|不拒绝|估计|差异|形成|增加|提高|下降|减少|有助于|变化|不存在|不同|增加|拒绝|低于|相同|成立|相近|较小|明显|有关|相关|反映|相符|一致|表明|差别|同时发生|高于|缩短|作用|影响|表现|回落|发现|可能性|相等|应当|促进|差额|检验|统计',lead):continue
                ev=permitted(frag,local+lead,after,pp[ix][1],base[ix][1],lex)
                if ev:
                    add(cut,len(t)-1,'',ev[0]+'，保留前面的证据',ev[1],ix);handled=True;break
            if handled:continue
            ev=permitted(t,local,after,pp[0][1],base[0][1],lex)
            if ev and not unechoed(local,t,lex) and not re.match(r'^(?:一是|二是|第一|其次|其一|其二|一方面|第二|其三|最后|其四)',t):
                add(0,len(t),'',ev[0],ev[1]);continue
        if head and len(t)-head.end()>=9 and not re.search('^(?:[，；但和与还将把为的才比会则有是或以而所使及]|以下|如下|这一点|以下几|有两|两点|三点|如何|是否|为什么|并非如此|注意)',t[head.end():]) and not re.search('^(?:为此|后续|以便|例如|参见|见下)|[①②③]|见表|见图|附录',t) and not re.search('[：；]',t):
            add(0,head.end(),'','提醒性引语没有增加条件，保留完整判断',t[head.end():]);continue
        if pp[0][1]>=PARAM['repeat_min'] and NEG.search(t):
            flag('模型提示可能重复。未找到足以直接删除的完整依据，保留原句，复读时只检查新增信息。')
        elif pp[0][2]>=PARAM['priority_mixed'] and (VOID.search(t) or HEAD.match(t)):
            flag('提醒和事实在同一句。先保留改变理解的条件，再判断是否可以减去重复解释。')
    edits.sort(key=lambda e:e['起']);cursor=0;body=[];off=0
    for e in edits:
        assert cursor<=e['起']<e['止'] and text[e['起']:e['止']]==e['删']
        body.extend((text[cursor:e['起']],e['替']));cursor=e['止']
        e['回填位置']=e['起']+off;off+=len(e['替'])-len(e['删'])
    body.append(text[cursor:]);new=''.join(body)
    # Atomic rollback when a digit, unit, anchor, retained quote or test outcome is lost.
    missing=number_set(text)-number_set(new)
    critical=('无法拒绝','不显著','不能拒绝','难以拒绝','随机分配','未通过检验','没有通过检验','没有显著','不等同于零','不等于零','样本仅','未计入')
    failed=bool(missing or any(w in text and w not in new for w in critical))
    if failed:
        for q in audit:
            if q['记录']=='直接删改候选':q['记录']='回滚，需核对原有数值和检验'
        notes.extend(dict(段=e['段'],句=e['删'],提示='保留原文。候选删节涉及原有数值、量纲或检验结果。')for e in edits)
        new=text;edits=[]
    changed={(e['段'],e['删'])for e in edits}
    notes=[n for n in notes if (n['段'],n['句']) not in changed]
    record=dict(原稿摘要=digest(text),候选摘要=digest(new),改动=edits,判读=audit,仅供审阅=notes,单位='抽取正文中的 Unicode 字符，起始为零，右端不计入')
    if restore(new,record)!=text:raise ValueError('还原核对失败')
    return new,record
def restore(text,record):
    if digest(text)!=record['候选摘要']:raise ValueError('候选文字已变，不能按旧位置回填')
    for e in reversed(record['改动']):
        a=e['回填位置'];b=a+len(e['替'])
        if text[a:b]!=e['替']:raise ValueError('回填位置不一致')
        text=text[:a]+e['删']+text[b:]
    if digest(text)!=record['原稿摘要']:raise ValueError('还原摘要不符')
    return text
