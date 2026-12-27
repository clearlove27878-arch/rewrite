"""Convert a private diagnosis into a short positive writing task."""
import re
from collections import Counter
ACTION={
 '总量与个体':'将有待追踪的个人行为就地写成一种可能的解释，观察到的总体变化正常下结论。',
 '合计口径':'把方向相反的分项相抵，用净变化回答本段的问题。算清后收句。',
 '价格口径':'按给定价格规则，解释成交构成变化怎样影响平均成交价。',
 '指标和经济含义':'用本段实际测量的指标作主语。把估计和检验合在一句，接着解释一项收入或成本如何变化。',
 '观察层次':'先给一个与观察单位一致的解释。若涉及具体个人，在解释中用一次“可能”即可。资料范围只在此处交代一次。',
 '组间结论':'把两组变化和差异检验结果写成一个完整判断，检验结果落句。',
 '组间判读':'先说在比较哪两组，再报告原有的组间检验，显著性按原材料写。',
 '段尾焦点':'保留最能解释当期结果的行为和证据，讲清这一步便收住。',
 '限定重复':'把同一判断合成一句，按原检验直接落笔。删掉复述同一限制的句子。',
 '量级和比较':'取材料中已有的比较基数，解释变动量对当事人意味着什么。',
 '承接结论':'让结论说清哪个主体的什么结果发生了什么变化。',
 '引题':'用陈述句点明本段的比较，紧接证据。',
 '表文分工':'常规统计留表，正文只解释对本段判断有用的设定和结果。',
 '经济解释':'用一个已出现的经营或决策过程解释结果。',
 '统计密集':'将同向结果合在一起，以一个有意义的量级推进解释。',
 '限定复读':'将这句与前一句逐项核对。对象、范围和结论都相同时只写一次。保留新增的数值、条件和后果。',
 '过场占幅':'只留一件能够牵到后文的动作，让下一段尽早发生。人物口气照旧。',
 '转折缺一步':'把转念前看见或听到的那一步写具体，让人物自己作出反应。',
 '呼应与留白':'留住两次呼应及对方的反应，旁白写到动作便止。',
 '结尾解释':'试着停在角色的动作或说话上，保留人物自己的心声，去掉旁白总结。',
 '详略复读':'保留改变下文的动作，让次要举动一笔带过。',
 '长句堆叠':'顺着人物的观察换气，先后相连的动作仍然连着写。',
 '段落负担':'按事件主次安排篇幅，关键一步让读者看清。',
 '连续切断':'同一观察自然连贯地写完，保留转念处的停顿。'
}
def edge(s,tail=False,n=105):
    parts=re.findall('[^。！？\\n]+[。！？]*',s)
    if not parts:return ''
    seq=parts[::-1]if tail else parts
    want=seq[0]
    for t in seq[1:]:
        if len(want)+len(t)>n:break
        want=t+want if tail else want+t
    if len(want)>185:return ('…'+want[-154:])if tail else(want[:154]+'…')
    return want
def instructions(g,active,parts,sec):
    results=[];seen=set()
    names={l for _,l,_ in active}
    if '总量与个体'in names:names-={'观察层次','合计口径','限定复读','限定重复','统计密集'}
    if g=='E' and '组间结论'in names:
        names-={'组间判读','量级和比较','限定复读','限定重复','统计密集'}
    if g=='E' and '观察层次'in names:names-={'合计口径','限定复读','限定重复','统计密集'}
    if g=='E' and '合计口径'in names:names-={'经济解释','统计密集','量级和比较'}
    if g=='N' and '过场占幅'in names:names-={'连续切断','长句堆叠','段落负担','详略复读'}
    for v,l,hint in active:
        if l not in names or l in seen or l in ('独立对读','语义复读','依据复核'):continue
        seen.add(l)
        if l in ACTION:results.append(ACTION[l])
        elif v>=12:results.append('只核实原材料中的'+l+'，改正对应位置，正文直接陈述核准的事实。')
        else:results.append('把原有论据和判断接顺。'if g=='E'else'让这一段自然接上下一个动作。')
    return list(dict.fromkeys(results))[:2]
def header(g):
    start='逐段返修。只交有编号的各段正文，每段一行，以【数字】开头，不加题目和解释。上文、下文和材料只供对照。合适的段落原样返回。'
    if g=='E':
        return [start,'按中文经济学期刊行文。用最少的句子把结果和经济解释说完整。关键数字、不显著结果和改变判断的条件留在原处。解释过的限定到此为止。写法提示只供操作，勿写入正文。']
    return [start,'沿用原叙述视角和说话方式。关键处让动作和反应走完，其他地方从简。保留有意的停顿。']


def supplement(g,packet,proposed,report):
    """One last patch, limited to an originally assigned paragraph with a concrete remaining issue."""
    from logic37 import NULL
    from editor37 import cleaned_units
    stage=report['回稿专项']
    temp={k:v for k,v in packet.items()if k!='场景范围'}
    clean=cleaned_units(proposed,temp,stage['直接删节']['改动'])
    reasons={}
    for x in stage['分段']:
        i=x['段'];k=str(i)
        if i not in packet['目标']or i in packet['保护段']or not clean[i-1]:continue
        row=clean[i-1]
        jobs=[]
        if g=='E':
            if x.get('跨段口径'):
                jobs.append('保留已测的总体变化。将涉及个人决定的推断改成一句可能的解释，删除对此解释的重复辩解。')
            # A single statistical test can be enough. Keep the test, preserve its numbers and outcome.
            for sentence in re.split('。',row):
                if re.search(NULL,sentence) and re.search('尚不|不足以|仅宜|线索|只宜|不宜|未足以|不能据此|有待|谈不上',sentence):
                    jobs.append('给同一项检验留一次判断，合并反复说明结果不确定的几句话。保留点估计、标准误和原有方向。')
                    break
            if len(re.findall('无法|不能|不足以|不排除|只属|仅反映',row))>=3:
                jobs.append('把关于同一件事的限定集中到一处。凡有独立数据依据的结论照常写出。')
            if any(name=='段尾焦点'for w,name,_ in x['建议']):
                jobs.append('收在本段已解释清楚的结果，省掉段末顺带引出的其他研究议题。')
        elif not x['留白保护']:
            if any(l=='结尾解释'for w,l,_ in x['建议']):jobs.append('保留人物的动作和原话。若末尾的旁白只是在给情感命名，收到动作上。')
        for issue in report['原稿比对']['需核对']+stage['事实比对'].get('需核对',[]):
            if issue['段']==i and issue['阻断']:
                jobs.insert(0,'只按原材料校正'+issue['类别']+'。比较对象和方向按原始条件。')
        if jobs:reasons[i]=list(dict.fromkeys(jobs))[:2]
    selected=sorted(reasons)[:2]
    parts=['仅作一次局部补修。每段一行，只交下列【数字】段号与完整正文。未指定的句子原样保留，资料与写法提示均不写进正文。']
    if packet['语境']['intent']:parts.append('任务　'+packet['语境']['intent'])
    for i in selected:
        entry=['【%d】'%i+clean[i-1],'写法　'+''.join(reasons[i])]
        if str(i) in packet.get('材料',{}):entry.append('按此核实　'+packet['材料'][str(i)])
        if i>1:entry.append('上文　'+edge(clean[i-2],True))
        if i<len(clean):entry.append('下文　'+edge(clean[i]))
        parts.append('\n'.join(entry))
    return dict(段号=selected,内容='\n'.join(parts) if selected else'')
