"""Distinguish cautions with no measurable content from limitations with a job.
The retrieval examples are orientation cues, not source sentences or preference votes.
"""
from functools import lru_cache
import re
import torch
from reuse37 import search_vectors,sim
from scope37 import unechoed,CAUTION
from context37 import TERM_FAMILIES
HEDGES=[
 '对于上述结论，仍应保持谨慎。','读者在理解本文的估计时不宜作过度引申。','这一研究发现应当慎重看待，不能作绝对化的解释。','这一结果仅供参考，还需要继续验证。','下定论尚早，现有研究仍然有待进一步检验。','对这些结果的解读需留有一定余地。','关于这方面的判断还有待更多证据支持。','在理解这项结果时还须把握分寸。','对这个发现不宜给予太多意义。','这些发现只能作为初步参考，仍须由后续研究加以验证。','目前不宜对这些发现作出过强的推断。','面对上述研究结论，应当持审慎态度。','因此，对于上述结果仍然不应作出过于肯定的判断。','在这一问题上贸然得出结论并不可取。','这方面的结论还要在以后的研究中得到证实。']
KEEP=[
 '由于观测期很短，我们不能推断长期变化。','考虑到测量误差，实际降幅可能更大。','样本不包含退出市场的企业，外推需要谨慎。','如果忽略企业规模差异，结果会有偏误。','这里给出的是市场份额的变化，无法由此推算利润。','这一识别条件的成立需要进一步检验。','还需检验是否存在组间差异。','在没有其他假设时不能把统计联系解释为因果关系。','没有通过显著性检验并不等同于没有影响。','对这个解释的支持来自进一步的分组检验。','我们对这一研究的设定仍然持保留意见。','作者建议慎重调整政策的适用对象。','在进一步分析之前要先处理内生性问题。','样本量有限，难以判断系数的大小。','后续研究可以利用新资料观察不同人群的行为。','现有估计不支持上面的结论。','这种变化是否源于人口结构差异还要检验。','检验的原假设没有被拒绝。','该组的结果相对稳健，但外部效度有限。']
CUE=re.compile(r'谨慎|审慎|慎重|克制|保留|分寸|切忌|保守态度|定论|过度|夸大|过分|轻率|言之过早|为时过早|解读|仅供|为参考|待.{0,14}(?:论证|检验|确认|验证|证实|研究|观察|证据|探讨)|(?:须|需要|有赖|留待|尚需|宜|仍需|还需).{0,15}(?:印证|检验|验证|证实|确认|论证|考察|探讨|对待|把握|看待|研究|理解)|下.{0,3}断语|更强的推论|还有待|作出.{0,6}判断')
FACT=re.compile(r'[A-Za-z\d%＝=−＋\-《》‘’“”「」；：()（）]|年前|期间|月份|年内|以下|以上的|本文采用|来源|已有文献|已有研究|前人|学者|访问|访谈|被访|调查|文中指出|该文|本节将|将进一步|下文|有必要区分|结合|具体|方面的作用|不同|区别|并不支持|不能接受|未被支持|质疑|没有证据|反驳|无效|不可靠|不成立|不具备|现有证据不|不适用|不代表|并非|只能说明|仅反映|反映的|过于谨慎|不必|无须|无需|不应保持|未必需要|需要考虑|忽略|可能是|真正|需要区分|不确定性|仍存在|差异|波动|显著|稳健|无关|强度|有效|结论相反|偏低|幅度|方向|经济|实践|行为|投入|债务|人员|企业|单位|定价|厂商|部门|机制|工资|风险|目标|指标|价格|资本|人均|区间|原假设|因果|净|期限|回报|收入|成本|支出|市场|模型|统计|内生|误差|偏差|偏误|相关性|对比|外推|假定|假设|参数|估计量|政策|条件|界定|问题在于|仅在|只在|受限|限制|局限|仅针对|界限|情形|情境|以外|群体|前提|事件|阶段性|因素|因素|地区| sample |个体|样本|数据|研究设计|渠道|约束|时间|空间|观察期|长期|后续变量|异质性|不完整|同时发生|来源|缺失|可能导致|意味着|未发现|存在|引起|抑制|促进|上升|下降|由于|原因|因为|以免|从而|若|否则|仅对|只对|某些|具体|重新|受制于|不包含|未覆盖|低估|高估|解释力|边际|扩大到|排除|部分地区')
COVER=re.compile(r'无法|不宜|并未|不意味着|与其|不能|不代表|并非|只(?:有|涉及|涵盖|包括|限|能|适用|覆盖|是|反映)|由于|不适用|尚不能|仅|未能|不得|因而|尚难|难以|不等同|缺乏|并不|限于|不具备|不包含|切忌|局部|只能|不可|不应|不涉及|不足以|实际|不在|未纳入|不宜|低估|忽视|观测不到|无法排除|未考虑|尚未')
BOUND=re.compile('限制|仅|只|未|无|不宜|不能|不足|不适用|没有|与其|并非|而非|难以|缺少|不代表|不含|局限|忽略|低估|高估|不在|因而|缺乏|有限|局部|不等于|不等同|不得|不构成|不包括')
SENSITIVE=re.compile(r'[A-Za-z\d％%≈=＝“”‘’《》（）()：；]|(?:一|二|三|四|五|六|七|八|九|十|两|半|几十|百)(?:个|月|年|期|周|天|倍|成|户|吨|次|笔|日|岁|元)|首先|其次|前者|后者|已知|学者|作者|进一步(?:考虑|观察|研究|检验|分析)|由此推测|违背|否则|若|如果|条件是|其中|应当|法定|分别|可能使|要避免|取决于|测算时|定义为|不显著|不一定|不等于零|不意味着没有|并未表明|仅在.{0,13}显著|特别是|降低了|升高了|约定|承担|由.{0,7}支付|反向|例外|少数|不应忽略|不同于|新增|另一方面|除此之外')
@lru_cache(1)
def reference_bank():
    v=search_vectors(HEDGES+KEEP)
    return (torch.stack([v[s]for s in HEDGES]),torch.stack([v[s]for s in KEEP]))
# A request to be careful and a restatement of a scope condition need
# different tests. Treat the first as a speech act, the second as a pair
# of claims. A high similarity score alone never authorises deletion.
_VOICE=[
 '这个问题远比想象中复杂，判断时还得多想一想。','我们在看这些结果时要多留个心眼。','不管怎么讲，还是不能一口咬定。','说到底，什么事都不能一眼看死。','仍须以辩证的眼光对待这些认识。','读者对此自然应当抱有一份警惕。','不免有人会问，这么说会不会过于绝对。','这种说法大概还有斟酌的地方。','毕竟万事皆有例外。','这一认识尚需实践的不断检验。','据此不能草率地给出笼统的答案。','事情总有它复杂的一面，还得看实际情形。','认识本身也应随实践的发展不断向前推进。','本文的结论也谈不上完美，将来的研究还有很长的路要走。','解释这样的现象，应有开阔的视野和长远的眼光。','这一话题的探讨必将为进一步研究带来启示。','这个问题值得人们反复思量。','这无疑有着相当重要的理论价值和现实意义。','还需更多的工作才能看得更全面。','其间种种复杂情形，远非三言两语可以概括。','应当客观、冷静地认识这一现象。','作判断时还要避免想得过于简单。','分析这个问题，眼下还有许多需要推敲之处。','还须放到更加广阔的背景下审视。','这里只能说是抛砖引玉，期待今后继续探究。']
_SUBSTANCE=[
 '对这个解释仍有分歧。','我们不认同作者的理论判断。','已有的事实足以否定这一解释。','这样的看法没有理论依据。','结果表明这一先验判断成立。','检验没有拒绝原有的命题。','这一推测同经验事实相冲突。','实际影响很可能比估计的还要大。','这与原有认识恰好相反。','这一认识会使参与人调整预期。','研究者对样本差异的认识趋于一致。','公开这些信息有助于避免决策失误。','持保守看法的受访者作出相反选择。','既有研究较少讨论这一问题。','下文将对这一问题进行考察。','对这种担忧，下面给出三项检验。','用同一口径再作一次检验便可验证这一点。','这一解释还需满足下述条件。','现实中确实存在这样的例外。','作者的谨慎态度可以降低风险。','这一认识的转变是后文讨论的起点。','这种变化可能完全出自偶然。','出现这一结果的原因还有待查明。','本文的判断建立在这些条件之上。']
_VOICE_CUE=re.compile(
    r'谨慎|审慎|慎重|多变|复杂|辩证|一概|绝对|一概而论|片面|轻易|商榷|武断|过早|草率|'
    r'斟酌|定论|贸然|断言|笼统|分寸|保留态度|留有|推敲|妄下|简单化|太满|说死|两面|'
    r'客观.{0,5}(?:看待|认识|对待)|(?:来日|今后|日后|后续|未来|实践).{0,13}(?:探|研|验证|检验|检视)|'
    r'值得.{0,16}(?:思考|关注|深思|研究|探讨)|(?:还|仍|应|需|宜|必须|有待).{0,12}(?:全面|综合|把握|正确看待|不断|深入|检视|验证|完善|考量)|'
    r'不同角度|具体.{0,6}具体|下断语|把话说|更加.{0,6}(?:眼光|视角)|有益.{0,5}(?:参考|启示)|理论意义|现实意义|抛砖引玉|说不准')
_DETAIL=re.compile(
    r'[A-Za-z0-9%＝=−＋\-《》‘’“”「」；：()（）【】！？、]|'
    r'乃至|进而|导致|有助于|带来|造成|决定|多大|谁|取决于|关系|作用|反例|不符|矛盾|不一致|不支持|没有依据|相反|反对|批评|'
    r'冲突|否认|拒绝|成立|未通过|驳斥|倾向|偏好|选择|担忧|概率|有分歧|尚不清楚|到底|究竟|具体的|'
    r'无法说明|能否|是否|仍需满足|下文|后文|后面|下列|如前|提出|考察了|验证了|有别于|比较|相对于|'
    r'因此将|我们将|据此将|本文将|首先|其次|一方面|另一方面|一是|二是|参见|据此认为|认为|文献|有人|学者|'
    r'我[们国]的|受访|访谈|运营|利益|权利|预期收益|偏差|误差|低估|高估|不同于|无须|不必|无需|不宜过于谨慎|不必过于|'
    r'对策|负责|推进|推广|措施|行业|保险|纳入|预算|补贴|折扣|占比|会计|反映了|揭示了|可能使|可能来自|引起|受到|决定于|'
    r'理由|原因|假如|如果|除非|即使|基于|因而|由于|若|因为|鉴于|考虑到|受限于|局限于|仅对|受制于|'
    r'不足以支持|并不支持|很难支持|不赞同|未见|不接受|未必成立|否定|消除|排除|争议|不靠谱|不充分|不可靠|不适当|并没有|难以成立')
_BOUND_HINT=re.compile(
    r'未能|未将|未把|未含|未计|漏掉|遗漏|没有把|没有将|没有考虑|没有纳入|未作|未达|未覆盖|受限|所限|只算|没算|'
    r'只含|只算|只计|仅含|仅计|只看|单看|未扣|仅靠|仅凭|未及|不等于|不意味着|不足以|只说明|只体现|仅体现|'
    r'难以|不宜|不构成|不代表|无法|仅限|局限|仅能|只反映|不能|仅反映|未必|难说|不含|没进|偏高|偏低|并非|而非|高估|低估|掩盖|外推|适用性')
_PREDICATE=re.compile(r'仅|只|难|不能|不宜|未|没|不代表|不足|局限|缺少|缺乏|短期|还需|过高|过低|偏高|偏低|低估|高估|掩盖|忽视|忽略|反映|限于|不含|无从|无法|折扣|未知|排除|无法|不应|并非|而非|不是|不涵盖|不能|区别|不等|不包括|不涉及')
_FOLLOW=re.compile(r'^(?:这里的|这种(?:说法|态度|谨慎|担心|顾虑|顾及)|这一(?:提醒|顾虑|警告|考虑|看法)|之所以|理由是|具体而言|原因是|原因在于|例如|比如|具体来说|其一|首先|为说明|为检验|据此进一步|下列|为此|有以下|这种复杂)')
def seek(t):
    return len(t)<=95 and (_VOICE_CUE.search(t) or _BOUND_HINT.search(t))
# This veto is shared by all cut paths. "Caution" may be the behaviour
# being explained, words attributed to a third party, or a survey answer.
_ATTRIBUTION=re.compile(
    r'声称|表示|回答|说明过|向.{0,8}反映|答复|回忆|问及|坦言|写道|说道|提醒说|担心|顾虑|看来|他认为|她认为|他们认为|'
    r'(?<!我们)认为|报道|报称|被调查|反馈称|访问中|声言|坚持说|援引|问卷|态度题|受访|访谈|措辞|引用|证词|受雇|'
    r'有人提出|意见是|有研究|有学者|有作者|部分学者|既有研究|以往研究|前人|现有文献|其他文献|原话|在他看来|在她看来|'
    r'(?:若|如果|即使|哪怕|只要|即便|假设|除非|尽管|随着|当时|各方|经理|工人|司机|居民|投资人|消费者|家庭|劳动者|决策者|当事人|各方|经营者|农户|公司|组织|部门|参与人|申请人|管理层|申请者|双方).{0,30}(?:谨慎|慎重|小心|保守|警惕|审慎|乐观|悲观)|'
    r'(?:谨慎|审慎|慎重|保守|乐观|悲观|小心).{0,20}(?:主体|司机|单位|参与|均衡|对象|企业|决策|情绪|收入|平均|每人|概率|选择|行为|有利于|有助于|评价为|影响|改变|工作|预测|反应|态度使|一组|另组|偏好|管理|持有|误差|份额|预期值|倾向|发放|减持|偿还|项目|受访|态度的|指数|规则|原则|接受|投标)|'
    r'每[年月季日周户人家吨笔次个]|(?:[一二三四五六七八九十百千万亿两半零〇]+|几十|数十|上百|数百|成百)(?:点[一二三四五六七八九十零]+)?(?:百分|个百分点|个?小时|分钟|秒钟|成|倍|万元|元|万户|家|人次|笔|吨|公斤|公里|千米|周|个月|季度|年|日|个样本|批次|组样本)|'
    r'百分之|千分之|万分之|[一二三四五六七八九十]分之|不等于零|概率为|为零|系数为|置信区间为|作答|同意率|谨慎性|谨慎动机|倾向于|保持谨慎时|保持谨慎的|被剔除')
def protected(t):
    return bool(_ATTRIBUTION.search(t))
_QCN=re.compile(r'(?<![0-9０-９])(?:[一二三四五六七八九十百千万亿两半零〇]+)(?:点[一二三四五六七八九十零]+)?(?:个百分点|个?小时|分钟|秒钟|成|倍|万元|元|万户|家|人次|笔|吨|公斤|公里|千米|周|个月|季度|年|日|个样本|批次|组样本)')
def veto(part,t,left):
    if protected(part):
        # Quantities in mixed clauses can echo an explicitly established
        # premise. This exception is limited to the repeated quantities.
        bare=re.sub(r'[0-9０-９]+(?:万元|亿元|万人|万辆|千元)', '',part)
        if not part.strip('；，。') or len(part)>=len(t)-1:return True
        if any(q.group() not in left for q in _QCN.finditer(bare)):return True
        if protected(_QCN.sub('',bare)):return True
    if protected(t) and len(part)>=len(t)-1:return True
    return False
# A deictic reference plus a purely evaluative predicate. Do not accept a
# complement naming what to check, who holds a view, or how to test it.
_META=re.compile(
    r'(?:(?:总体来看|综上|因此|当然|然而|总之|另外|同时|不过|可见|所以|总体而言|显然|由此可见)[，,]?)?'
    r'(?:对于|关于|对|就|从|围绕|在理解|在看待|在解释|在讨论)?'
    r'(?:(?:前述|这类|这种|这个|这些|这一|上述|以上|此类|该项|本项|本|这|该|此)(?:的|项|个|次|些|类|一)?'
    r'(?:研究|估计|实证|观察|分析|主要|基本|经验)?(?:结果|现象|发现|变化|问题|事实|认识|结论|判断|情况|估计|看法|进展|研究|论述|说法|一点|趋势|数据|含义)|此)'
    r'(?:的(?:理解|认识|讨论|阐释|解释|判断))?(?:时|之际|而言|来说|本身|上看)?[，,]?'
    r'(?:我们|读者|也|仍然|仍旧|还|更|就|无疑|确实|显然|同样|自然|当然|似乎|恐怕|多少|则|亦|仍|尚|也是|或许|本身|都){0,5}'
    r'(?:'
    r'(?:值得|有必要|有待|应当|需要|不妨|应|需|须|宜|尚待|要|必须|可以|可|还需|亟须|有必要再|值得我们)(?:加以|予以|进行|作|做|予|继续|再|作一番|展开)?'
    r'(?:(?:从|以)(?:不同|多个|多种|更多|多重|各个|全新|全面|新的)(?:层面|视角|方面|角度|观点|维度))?'
    r'(?:进一步|更加|仔细|理性|辩证|多方|全面|综合|深入|全方位|认真|充分|周全|全面地|仔细地|客观|冷静|审慎|谨慎|郑重|慎重|妥善|科学|恰当|反复|正确|细致|审视和|持续|的|地|加以|看待和){0,4}'
    r'(?:研究|思考|讨论|分析|探讨|斟酌|对待|认识|理解|审视|解读|阐释|看待|考虑|推敲|考量|关注|探究|探寻|把握|考察|辨析|权衡|反思)'
    r'|(?:具有|还有|带有|有着|留有|有|存在|留给我们|颇有)(?:一定的?|较大?|不少|广阔的|相当大的|很大的|许多|进一步|重要的?|更深的|很有|很强的|深入|发展的|较多的?|宝贵的)?'
    r'(?:思考|讨论|研究|分析|探讨|参考|借鉴|商榷|商讨|斟酌|反思|琢磨|关注|探索|启示|检讨|解读|阐释)?的?(?:空间|意义|价值|余地|必要|必要性|启发|启示|参考价值|可能)'
    r')。')
def meta_only(left,t,after):
    if not _META.fullmatch(t) or _FOLLOW.search(after):return False
    a=previous(left)
    return left.endswith('。') and len(a)>=8 and not re.search('引用|表述为|提问|作者|学者|意见|原话|原文|引述|问卷|访谈|文献|[“”《》]|^图|^表|^注',a)
def independent(left,t,after):
    if not left.endswith('。') or not t.endswith('。') or _FOLLOW.search(after):return False
    if len(t)<8 or len(t)>64 or len(previous(left))<10:return False
    if not _VOICE_CUE.search(t):return False
    # Discourse openers do not name a population, intervention or operation.
    # Only strip these forms for classifying the sentence, never in the source.
    z=re.sub(r'^(?:总的来说|总体而言|总体上看|总体来看|总而言之|总的来看|总的说来|总体来说|总之|综上所述)，','',t)
    z=re.sub(r'实践(?=中(?:予以|加以|不断|反复|检验)|层面|探索|检验|的检验|来检验)|具体(?=情况|情形|问题|分析|地看)|实际(?=过程|工作|情况|情形)|经济(?=生活本|运行本|现象本)|推进(?=过程)|、(?=深化|完善|拓展|动态|客观|全面|冷静|辩证|审慎|谨慎|准确|理性)','',z)
    if _DETAIL.search(z) or FACT.search(z) or any(c.search(z)for tag,c in POLAR):return False
    return not re.search(r'值得注意的是|可能会|有待检验的是|在.+(?:之后|之前|前后)|要解决|不应忽视|不应排除|关注的是|上述问题|并非|不同的|绝对值|绝对额|态度过于',t)
@lru_cache(1)
def voices():
    q=search_vectors(_VOICE+HEDGES+KEEP+_SUBSTANCE)
    return tuple(torch.stack([q[t]for t in bank]) for bank in (_VOICE+HEDGES,KEEP+_SUBSTANCE))
def eligible(a,t):
    return (a.endswith('。') and 6<len(t)<90 and not re.search(r'[「」“”‘’《》【】\[\]『』"：；;（）()]',t)
            and (CUE.search(t)or COVER.search(t)or seek(t)) and len(a)>=7)
def previous(left):
    return re.split(r'[！？。\n]',left.rstrip()[:-1])[-1].strip()[-190:]
def cuts(s):
    g=[z.strip()for z in re.split('[，；：。]',s) if len(z.strip())>4]
    if not g:return [s.strip('。')]
    return g
def prepare(todo):
    batch=[];parts=[]
    for i,l,r,t,left,after,ex in todo:
        if not eligible(left,t):continue
        a=previous(left)
        if len(a)<6 or re.search(r'《|“|”|「|」|<|>|^#|^图|^表|^注[：:]|^参考文献|[|]|采访|问卷中的|解释为例',a):continue
        free=bool(CUE.search(t)and not FACT.search(t)and len(t)<=53)
        overlap=bool(COVER.search(t)and BOUND.search(a)and not SENSITIVE.search(t))
        idiom=independent(left,t,after)
        mirror=bool(_BOUND_HINT.search(t) and _PREDICATE.search(a) and not _FOLLOW.search(after) and len(a)>=14)
        if not (free or overlap or idiom or mirror):continue
        # The nearest supporting phrase is recorded for each substantive part.
        claims=cuts(t)
        ev=cuts(a)[-5:]
        context=list(dict.fromkeys([a,*ev]+['，'.join(ev[k:k+2])for k in range(len(ev)-1)]))
        batch.append((l,a,t,claims,context,free,overlap,idiom,mirror))
        parts.extend([a,t,*claims,*context])
    if not batch:return {}
    bank=reference_bank();v=search_vectors(parts)
    out={}
    for l,a,t,claims,context,free,overlap,idiom,mirror in batch:
        yes,no=(round(float((z@v[t]).max()),4)for z in bank)
        scores=[max((round(sim(v,s,q),4),s)for s in context)for q in claims]
        out[l]=dict(上句=a,可检空泛=free,可检复述=overlap,空泛相似=yes,具体相似=no,
                    整句相近=round(sim(v,a,t),4),逐项=[dict(当前=x,前文=ref,接近度=score)for x,(score,ref)in zip(claims,scores)])
        if idiom:
            # Keep the two neighbours of each class and report the winning
            # scores. No live call, external index or test item is involved.
            speech,fact=(torch.topk(z@v[t],k=2).values for z in voices())
            out[l]['语用']=dict(劝诫=round(float(speech[0]),4),实质=round(float(fact[0]),4),
                               差额=round(float(speech.mean()-fact.mean()),4))
        if mirror:
            out[l]['上句已有限定']=True
    return out

# A semantic match is permission to compare. An automatic cut needs agreement
# on the observation, the limit on the claim and the direction of the effect.
_POLAR=[
 ('正向','扩张|提高|增加|提升|上升|高估|正向|更大|更高|改善|促进|推高'),
 ('负向','紧缩|降低|减少|下降|下滑|低估|负向|更小|更低|恶化|抑制|压低'),
 ('局部','局部|仅限|门槛附近|临界值|阈值|断点|限定|受影响|样本内|样本期'),
 ('整体','总体|全样本|样本外|普遍|全部|所有|全国|全体|整体|全行业'),
 ('原因','由于|导致|因为|源于|促使|造成|取决于|引起|带动|通过|因果|归因'),
 ('外溢','外部性|溢出|外溢|波及|扩散|跨区'),
 ('显著','显著|统计意义|检验结果|统计判断'),
 ('识别','识别条件|识别假设|平行趋势|排除性限制|反事实|双重差分|安慰剂检验|工具变量'),
 ('遗漏','缺失|遗漏|缺少|缺乏|未观测|未纳入|未控制|未测量|未记录|忽略|未考虑|混杂|未剔除|未观察|隐性因素'),
 ('两者','区分|分离|各自|分别|拆分|剥离|分解|同时|混杂|双重'),
 ('资料','受访者|问卷|样本量|样本数|个体记录|微观资料|观测值|财政数据'),
 ('个别','部分|有些|少数|个别|之一|至少|至多|上限|下限|边界')]
POLAR=[(tag,re.compile(p))for tag,p in _POLAR]
_SHIFT=re.compile('前提|假设|尚未检验|尚未识别|尚未厘清|研究表明|研究发现|相反|应当|不应当|完全|均未|均有|绝非|过高|过低|可能是|另一|另有|等于零|没有影响|没有效果|没有作用|没有差异|无效|无关|不再|首次|必须|必要条件|充分条件|单调|必然|直接支付|受访者|参保|法定|只能证明|不可忽视|绝不能|实际发生|并非所有|全部样本|与此相反|同时也|恰恰|不同程度')
def equivalent(a,b,lex):
    if _SHIFT.search(b):return False
    if unechoed(a,b,lex):return False
    for tag,rx in POLAR:
        if rx.search(b)and not rx.search(a):return False
    # Near-identical negation or role reversals are frequent false matches.
    if re.search('不等于|并不意味|不能排除|并不能排除|否认|不意味着|不代表|并不支持|相反',b):return False
    if re.search('高估|低估',b)and re.search('无法判断|尚不清楚|有待|或许|可能|不一定',a):return False
    if re.search('归因|因果|主因|渠道|机制',b) and not re.search('因果|归因|并非|而非|无法区分|不能区分|共同作用|未能识别|只是相关|仅.{0,6}相关|混杂',a):return False
    if re.search('从|转向|反过来|强于|弱于|优于|大于|小于|相比|相较|高于|低于|取代|转为|与其|及其|由此导致|倒逼|替换',b):return False
    subjects='出口|进口|农业|工业|制造业|产出|生产率|成本|利润|收入|就业|工资|劳动|转移|地区|信贷|交易|资产|资本|环境|债务|家庭|城市|农村|城乡|县域|企业|个体|上市|债券|公司|学校|医疗|财政|住房|福利|规模|补贴|政府|市场|投资|期限|利率|资金|银行|政策|技术|创新|能源|消费|行业|土地|风险|劳动者|商品|价格|效率|上游|下游|男性|女性|幼儿|毕业|所有制|非上市|国有|民营'
    old=[z for z in re.findall(subjects,a)if z in b]
    observed=[z for z in re.findall(subjects,b)if z in a]
    if len(old)==len(observed)>=2 and old!=observed:return False
    if any(z not in a for z in re.findall(subjects,b)):return False
    return True
_STAND=re.compile(r'只是|仅有|只有|并不|不应当|不允许|并无|不是|失效|不成立|没有.{0,8}(?:根据|因果|证明|证据|可比)|不具有|未证明|难以解释|只源于|理应|未发现|应该改|有助|普遍性|一般性|不能证明|不能说明|无法|足以|不应作|不可行|不相关|相互|均不|大于|小于|无从|不够|不具|值得怀疑|尚难认定')
def soft_advice(v,t,lex):
    w=v.get('语用')
    if not w or _STAND.search(t) or _DETAIL.search(t):return False
    if lex and any(lex.terms[x]in TERM_FAMILIES for x in lex.hits(t)):return False
    # Interpret comparisons between two reference banks, never raw similarity
    # to a single canned sentence. A named measurement is kept whatever its tone.
    return (w['劝诫']>=.66 and w['差额']>=.045 or w['劝诫']>=.76 and w['差额']>=.024)
def recheck(v,t,lex):
    if not v.get('上句已有限定') or v['整句相近']<.59:return
    a=v['上句'];items=v['逐项']
    if len(a)<len(t)*.8 or not items or len(t)>82:return
    if re.search(r'^(?:其一|一是|二是|首先|其次|最后|另一方面|值得注意的是|另一方面|为此|下文|但是还有|此外)',t):return
    if re.search(r'[0-9A-Za-z%％《》〈〉“”]|(?:第[一二三四五六七八九十])',t):return
    if min(x['接近度']for x in items)<.48:return
    if sum(x['接近度']for x in items)/len(items)<.56:return
    fresh=unechoed(a,t,lex)
    if len(fresh)>2:return
    if v['整句相近']>=.65 or len(items)>=2 and len(a)>len(t)*1.14:
        if fresh:
            return '本句与上文讨论同一限制。核实“'+'、'.join(fresh)+'”是否补充了新的条件。保留首次交代的条件和后果。'
        return '核对前后两句的对象、范围和推断。如果三者相同，合留一处。新增的条件、后果和不利结果必须保留。'
def evaluate(v,t,p,lex):
    if not v:return
    a=v['上句'];hedge=v['空泛相似'];adv=v['具体相似']
    if soft_advice(v,t,lex):
        return '前句已交代判断，本句只有笼统提醒或评价，没有增加条件或证据'
    if v['可检空泛']and not _SHIFT.search(t)and not any(c.search(t)for tag,c in POLAR):
        terms=lex.hits(t)if lex else ()
        if not any(lex.terms[x]in TERM_FAMILIES for x in terms):
            if (p>=.77 and hedge>=.70 and hedge-adv>=.04)or(p>=.36 and hedge>=.78 and hedge-adv>=.09):
                return '只重复提醒读者谨慎，未引入新的判断条件'
    if not v['可检复述'] or not equivalent(a,t,lex):return
    if not re.search('(?:仅限|限于|只是|仅对|只对|仅在|未|不能|不宜|不得|不可|不适用|难以|只限|局限于|并非|尚难|不足以|无法|低估|高估|不在|不具有|不稳妥|不代表|并不|只反映|仅反映|不意味着|仍须|谨慎|审慎)',t):return
    low=min(q['接近度'] for q in v['逐项']);hi=max(q['接近度']for q in v['逐项'])
    # Need multiple supports or, for a single claim, agreement by the reader.
    items=v['逐项']
    # Do not count the same vague reference as evidence for several distinct claims.
    several=len(items)>1 and len(set(q['前文'] for q in items))>1
    if (several and low>=.60 and sum(q['接近度']for q in items)/len(items)>=.71 and hi>=.74 and v['整句相近']>=.50) or (low>=.69 and p>=.7 and v['整句相近']>=.63):
        return '前文已逐项说明适用范围和限定理由，保留首次交代处'
