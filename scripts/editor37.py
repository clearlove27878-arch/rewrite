"""Guide selection, deletions and after-draft reading, in one direction of authority."""
from collections import defaultdict
import itertools,re,json
from reader37 import score,windows,lexicon
from trim37 import propose,digest,technical_hits,PARAM,NEG
from meaning37 import check,check_roles
from scene37 import signals as read_scene
from context35 import units
from 交稿检查 import paragraphs,split
ACTION=re.compile(r'把|拨|搁|关|开了|走到|转身|抬手|抬头|弯腰|俯身|摸|找|伸手|蹲|提|拖|取出|拿|挪|叠|塞|攥|翻|拉|推|按|刮|掸|捡|抹|捋|掀|拍了|抬起|抽出|递|摊|拧|系好|摇|瞥|垂下|擦|装|沿着|退了|看了|侧身|转过|掏|卷|别好|放到|收拾|推开|合上|放下|低头|放回|绕到|走回|捏|凑近|微微')
TURN=re.compile('认[出得]|却|才知道|才看[到见]|才发现|一直以为|这才|从来|以往|突然|头一[回次]|第一[次回]|开口|发现|原来|仍旧|头一回|那年|喊了|改口|惦记|等到|直到|迟疑|想起|从前|决定|下定|改了主意|答应|明白|瞒着|想起|又问|有一回|才明白|错了|没想到|要走|成了|回去|后来|早知道')
EXPL=re.compile(r'一切尽在|这一刻.{1,12}(?:明白|懂得|读懂|终于|才懂)|属于.{0,8}的默契|这就是.{1,10}(?:亲情|成长|告别|爱|乡愁)|所有.{0,7}(?:化成|得到安放)|原来.{0,12}(?:真正|最深|从来|一直藏)|无声的(?:告别|关爱|牵挂)|无需[再多]?言|心照不宣|这大概便是|这一切都?.{0,5}(?:说明|证明)|胜过千言万语')
def pairs_echo(ps):
    # A phrase a person repeats can change meaning in the new scene.
    token=re.compile(r'[一-龥]{4,}')
    index=defaultdict(set)
    for i,s in enumerate(ps):
        for t in token.findall(s):
            for k in range(len(t)-4):index[t[k:k+5]].add(i)
    out=defaultdict(list)
    for word,ids in index.items():
        if len(ids)>1 and not re.search('的那个|的时候|我也不知道|于是他|那么一|过了一会',word):
            for idx in ids:
                if not any(word in t for t in out[idx+1]):out[idx+1].append(word)
    return out
def pace(ps,plan):
    echo=pairs_echo(ps);queue=[];loc=[]
    for i,p in enumerate(ps,1):
        sec=plan['sections'][str(i)]
        a=(sec['goal']or plan['intent'])[:65]
        prev=ps[i-2]if i>1 else''
        for t in windows(p):
            loc.append(i);queue.append((a+' '+prev[-103:],t));prev+=t
    probs=score('story',queue);buckets=defaultdict(list)
    for j,pr in enumerate(probs):buckets[loc[j]].append(dict(片段=queue[j][1],四类=pr))
    out=[]
    for i,p in enumerate(ps,1):
        sec=plan['sections'][str(i)];purpose=sec['role']
        preds=buckets[i]
        if not preds:continue
        inc,missing,exp=(max(x['四类'][k] for x in preds)for k in (1,2,3))
        sv=split(p);verbs=len(ACTION.findall(p));edge=bool(TURN.search(p));theme=echo.get(i,[])[:4]
        hard=purpose in ('停顿','对白','收束')and sec['explicit']or(len(p)<32 and (p.startswith(('“','「','…'))or i==len(ps)))
        both=purpose in ('展开','转折','铺垫')and sec['explicit']
        stage=(i-1)/max(1,len(ps)-1)
        suggestions=[]
        def add(weight,title,msg):suggestions.append([weight,title,msg])
        scene=read_scene(''.join(ps[max(0,i-3):i-1]),p,sec,inc,missing,exp,edge,verbs,theme,i==len(ps))
        if scene['情境保护'] and not scene['建议'] and not sec['explicit']:hard=True
        if not hard:
            slow=verbs>=PARAM['action_load'] and not edge and not theme and len(p)>60
            if not both and ((inc>=PARAM['novel_focus'] and verbs>=3 and not edge) or slow and (inc>PARAM['transition_min'] or (stage<.4 and len(sv)>=3))):
                add(11,'过场占幅','开头只需让读者认出人和地点。'+'在“'+p[:17]+'…”这段留一件后文用得上的事，合并其余动作，把篇幅还给人物作决定的一刻。' if stage<.4 else '保留会改变下文的一步，略去纯程序。')
            if (missing>=PARAM['novel_detail'] and (edge or len(p)>28)) or re.search('(?:突然|忽然|一下子|立即|当即|终于|顿时|转眼).{0,8}(?:改了主意|全明白了|知道了|做出决定|答应下来|下定决心|改变了主意)',p) and not re.search('听见|看见|听到|看清|摸到|念到|认出',p):
                add(13,'转折缺一步','定位人物转念之前刚听见或看到的事。若上段没交代，让读者看见一种反应或一次选择，再写结果。')
            explicit_close=re.search(r'(?:这(?:就|便|大概|或许)?是|原来这就叫|这便叫|这就是所谓的)(?:所谓的|他们的|一种|平凡的|真正的)?(?:爱|父爱|母爱|亲情|牵挂|想念|离别|成长|告别|乡愁|思念|幸福|温暖|遗憾|救赎|陪伴|心意)[。…！]$',p)
            if EXPL.search(p)or explicit_close or exp>=PARAM['novel_explain'] and not edge and len(p)>23:
                add(10,'结尾解释','读到最后一个动作或一句话试试。若删掉后面的解释仍能感到人物的变化，就停在那里。不要抹掉人物自己的声音。')
            if i==len(ps) and theme and re.search('仿佛|像怕|似乎是想|像是要|显得有些',p) and verbs>=3:
                add(10,'呼应与留白','结尾的重复在回应前文。保留那句话和对方的回应，只检查旁白是否已替读者解释完。')
        if not hard and scene['建议'] and not any(t==scene['建议'] for _,t,_ in suggestions):
            proposal=scene['建议']
            msg={'过场占幅':'人物正在等下一件事发生。只省略不改变后续的例行动作，给关键场面留足篇幅。',
                '转折缺一步':'前文的人物态度与眼前的选择之间可能缺了一步。先找原稿已有的契机。动机若已清楚，就留住这一处跳接。',
                '结尾解释':'把末句与上一动作连着读。人物已表达的意思不必由旁白代讲，人物自己的话仍保留。'}[proposal]
            add(14,proposal,msg)
        if both and not suggestions and len(p)>50 and verbs>=3:
            suggestions.append([0,'保留关键过程','动作有先后或回扣，保持原来展开的幅度。'])
        out.append(dict(段=i,用途=purpose,前后呼应=theme,动作提示数=verbs,发现转折=edge,留白保护=hard,有意展开=both,情境=scene,窗口=preds,建议=suggestions))
    return out
def economics(ps,plan):
    from logic37 import inference_watch
    result=[];lex=lexicon()
    for i,p in enumerate(ps,1):
        flags=[];terms=technical_hits(p,lex)
        def add(w,name,hint):flags.append([w,name,hint])
        near=''.join(ps[max(i-4,0):i]);previous=''.join(ps[:i])
        if re.search(r'(?:定价|收费标准|单价|价格|折价.{0,6}幅度|折扣.{0,6}幅度|折扣率|售价).{0,9}(?:不变|未变|不作改变|维持原|并未|保持)',previous)and re.search(r'降价|提价|(?:单价|价格|售价|定价|折扣率|收费标准|折价幅度)(?:的|有所|出现|进一步|明显|本身|有所)?(?:下降|下调|降低|上升|变化|提高)',p):
            add(16,'价格口径','先核对固定的定价规则。若变化来自不同时段或不同品种的成交占比，用成交结构解释平均收益，别写成商家主动改价。')
        if re.search(r'没有|缺少|未观察|未记录|无法.{0,6}(?:匹配|识别|区分)|观察不到|缺乏',p) and re.search('个体|同一|个人|消费者|顾客|账户|家庭|受访|雇员|职工',p)and re.search('占|转移|转向|改为|推迟|提前|替代|延后|增加|转而',p):
            add(13,'观察层次','给出总体变化和可算出的净变动。把个人选择写成一种解释，避免把两个总量的差额分派给具体的人。数据范围交代一次。')
        if re.search(r'毛利|营业收入|营收|账面收益|净利润|报损|损耗|利息支出',p) and re.search('盈利|收益|利润|毛利|回报|收入|净得',p) and ('标准误' in p or '显著' in p or '费用' in p or '成本' in p):
            add(12,'指标和经济含义','先说清观测到的经营变化，再解释它怎样影响收入或成本。区分销量、毛利与扣除其他成本后的净收益，保留有依据的方向和统计判断。')
        if re.search('报告|回归|检验|估计|系数|均值|相对|显著|增加|减少',p) and len(re.findall(r'(?<!\d)[−-]?\d+(?:\.\d+)?',p))>=3:
            if not re.search('相当于|意味着|每增|每降|以.{0,20}为参照|反映|说明|表明|相比|减少了.{0,10}%|低于|高于|降幅|增幅|合计|净增|抵消|提高了',p):
                add(10,'量级和比较','读者要知道变化相当于多大。优先用一个有依据的参照量说明经济含义，另保留会改变判断的结果。')
        if re.search('两组|组间|子样本|交互项|不同组|异质性|(?:根据|依据|按照|按).{0,16}分组',p) and re.search(r'显著|差异|统计|系数|小于|大于|高于|低于',p):
            add(9,'组间判读','区分两组的点估计、各自显著性与组间检验。若检验已有结果，直接写出判断，随后解释其经济含义。')
        if re.search('不同组|两组|组间|交互项|异质性',p) and re.search('不显著|差异检验|未通过|跨越零',p) and re.search('待检验的线索|仅为线索|提示性|不能据此|尚不足以|现有结果不足|不足以说明',p):
            add(14,'组间结论','给出两组变化和一次差异检验的结论。写明检验结果后即可收住，保留不显著这一事实。')
        if re.search('一是|一方面|首先|可能|解释|机制',p) and re.search('长期|福利|未来|后续|仍需|有待',p) and re.search('缺少|缺乏|没有.{0,12}记录|尚未观察|无法区分',p):
            add(12,'段尾焦点','若本段回答的是眼前的经济变化，把篇幅给实际观察和解释。只交代会改变解释的资料范围，省去顺势提出的远期议题。')
        if re.search('相抵|抵消|加总|之和|相减|合计|两者相加',p) and re.search('增加|减少|销量|减损|损失',p):
            add(10,'合计口径','给出分项相抵后的数额和它对原问题的含义。合计相符能说明数量关系，核对是否把差额写成了已追踪到的流向。')
        if len(re.findall('不能|未能|不足以|不宜|尚难|尚无|无法|只宜|仍需|难以|只属|只是一种|尚不|不得|并不',p))>=2:
            add(11,'限定重复','逐句问它新增了什么。对相同推断只留信息最完整的一次，把余下篇幅用于解释结果。')
        if re.search('为何|何以|为什么|能否|是否',p) and p.count('？')>=1:
            add(7,'引题','用陈述句点明本段比较什么，紧接检验或证据。')
        if re.search(r'拟合优度|R(?:方|²|\^2)',p) and not re.search('模型选择|对比|解释力|拟合改善|非线性|二次项|样本外|预测|拟合能力',p):
            add(8,'表文分工','拟合优度通常在表中报告。若它决定了模型选择，才在正文解释比较结果。')
        if re.search('据此[，,]?[一-龥]{0,30}(?:系数|估计|数值)[为是约]{1,3}[−-]?[.0-9]',p):
            add(9,'承接结论','“据此”后落在主体和经济变化上。数字作为依据，不替代结论。')
        result.append(dict(段=i,术语=terms,新增术语=sorted(set(terms)-lex.hits(near[:-len(p)])),建议=flags))
    for i,sentence,limit in inference_watch(ps):
        item=result[i-1]
        item['跨段口径']={'原句':sentence,'材料':limit}
        item['建议'].append([20,'总量与个体','对照“'+limit[:66]+'”。查明“'+sentence[:52]+'”中的个体行为是否实测。'])
    return result
def guide(mode,s,packet,limit,material=None,disable_terms=False):
    plan=packet['语境'];ps=units(s,packet);locks=set(packet['保护段'])
    keep=list(packet['奖励依据']['锚点']);allowed=plan['targets']
    phrases={i:keep+[x for gp in plan['sections'][str(i)]['points']for x in gp]for i in range(1,len(ps)+1)}
    if mode=='E':
        candidate,trace=propose(s,locks,phrases,allowed,disable_terms)
        by=economics(ps,plan)
    else:
        candidate=s;trace=dict(原稿摘要=digest(s),候选摘要=digest(s),改动=[],判读=[],仅供审阅=[])
        by=pace(ps,plan)
    evidence=material or {}
    if not isinstance(evidence,dict)or any(k not in plan['sections'] or type(v)is not str or not v.strip()for k,v in evidence.items()):raise ValueError('对照材料请按段号给出文字，段号须与正文或场景一致。')
    matched=check(mode,[evidence.get(str(i),'')for i in range(1,len(ps)+1)],ps)if evidence else {}
    notes=defaultdict(list)
    for t in matched.get('需核对',[]):notes[t['段']].append([19 if t['阻断']else 0 if t['类别'] in ('独立对读','语义复读')else 13,t['类别'],t['意见']])
    for t in trace['改动']:notes[t['段']].append([10,'已作直接删节',t['理由']])
    for t in trace['仅供审阅']:notes[t['段']].append([7,t.get('任务','依据复核'),t['提示']])
    for e in by:notes[e['段']]+=e['建议']
    return candidate,dict(模式=mode,本地层=['叙事用途' if mode=='N'else '结论门控','材料比对'if evidence else'无外部材料'],直接删节=trace,分段=by,事实比对=matched,建议={str(i):v for i,v in notes.items() if v})


def cleaned_units(s,packet,edits):
    if not edits:return units(s,packet)
    from trim37 import split_spans
    grouped=defaultdict(list)
    for item in edits:grouped[item['段']].append(item)
    off=0;out=[]
    for line in s.splitlines(keepends=True):
        if line.strip() and not re.fullmatch(r'\[\[[A-Z0-9]+\]\]',line.strip()):
            text=line
            for edit in reversed(grouped.get(len(out)+1,())):
                a=edit['起']-off;b=edit['止']-off
                if text[a:b]!=edit['删']:raise ValueError('删节与原段不符')
                text=text[:a]+edit['替']+text[b:]
            out.append(text.strip())
        off+=len(line)
    return out

def route(mode,s,b,limit,material=None):
    """Preserve original coordinates. Factual and narrative review take priority over surface style."""
    from brief37 import edge,header,instructions
    result,diag=guide(mode,s,b,limit,material)
    edits=diag['直接删节']['改动']
    ps=cleaned_units(s,b,edits)
    base=b['动作'];plan=b['语境'];notes=diag['建议']
    tips={};ranks={};protect=set(b['保护段'])
    parts={v['段']:v for v in diag['分段']}
    actions={};brief={}
    for i,p in enumerate(ps,1):
        k=str(i);feature=parts.get(i,{});sec=plan['sections'][k]
        changed=[e for e in edits if e['段']==i]
        source=notes.get(k,[]);seen=set();choices=[]
        keep=feature.get('留白保护')or feature.get('有意展开')
        for v,label,hint in sorted(source+base.get(k,[]),key=lambda v:-v[0]):
            if not hint or (label,hint)in seen:continue
            seen.add((label,hint))
            if mode=='E' and changed and label in ('限定复读','限定重复','防御性复读','长句堆叠','段落负担','总括否定','括号'):continue
            if mode=='N'and keep and re.search('短句|长句|多行|段落负担|详略复读|独句|密度|节奏|句长|铺陈',label):continue
            if label=='经济解释' and any(z[1]in ('价格口径','统计判读','指标和经济含义','合计口径','观察层次','组间结论') for z in source):continue
            if label=='段落目的':continue
            choices.append([v,label,hint])
        if choices:actions[k]=choices
        if i in protect or not p or (plan['targets']is not None and i not in plan['targets']):continue
        purpose=sec['goal'] if sec['explicit']else''
        active=[r for r in choices if r[0]>0 and r[1] not in ('已作直接删节','依据复核','术语保护')]
        if not active and plan['targets']is None:continue
        if not active and not purpose and not changed:continue
        if not choices:actions[k]=[[8,'段落目的',purpose or '保留原有判断，只复读必要的衔接。']]
        msg=['【%d】'%i+sec['role']+'　'+p]
        if purpose:msg.append('这一段要写清　'+purpose)
        if sec['points']:msg.append('保留　'+'、'.join('或'.join(z)for z in sec['points']))
        if sec['question']:msg.append('读后应当能回答　'+sec['question'])
        if feature.get('术语'):msg.append('核对含义　'+'、'.join(feature['术语'][:10]))
        if feature.get('前后呼应'):msg.append('前文或后文有呼应　'+'、'.join(feature['前后呼应'][:3]))
        if sec['role']=='展开':msg.append('让读者看清动作和察觉的先后，给反应留时间。')
        if feature.get('留白保护'):msg.append('保留说话的节奏和停顿。')
        if changed:msg.append('本段已删去重复的提醒，原有检验或条件仍在。沿用删节后的起点。')
        if material and k in material:msg.append('核对材料　'+material[k])
        tasks=instructions(mode,active,feature,sec)
        if tasks:msg.append('写法　'+''.join(tasks))
        if i>1:msg.append('上文　'+edge(ps[i-2],True))
        if i<len(ps):msg.append('下文　'+edge(ps[i]))
        brief[i]='\n'.join(msg)
        ranks[i]=(max([r[0]for r in active]or[2]),i in b['目标'],-i)
    ix=sorted(ranks,key=ranks.get,reverse=True)
    prompt=header(mode)
    if plan['intent']:prompt+=['全文目的　'+plan['intent']]
    if b['奖励依据']['锚点']:prompt+=['原样保留　'+'、'.join(b['奖励依据']['锚点'])]
    chosen=[]
    for i in ix:
        if len(chosen)>=limit:break
        if not chosen or plan['targets']is not None or len('\n'.join(prompt+[brief[j]for j in chosen+[i]]))<=3750:chosen.append(i)
    chosen.sort()
    b['动作']=actions;b['目标']=chosen;b['优先顺序']=ix
    b['其余警报']=[int(k)for k,z in actions.items()if int(k)not in chosen and any(v>0 and l!='已作直接删节' for v,l,_ in z)]
    b['给执笔者']='\n\n'.join(['\n'.join(prompt)]+[brief[i]for i in chosen]) if chosen else''
    b['专项']=diag;b['材料']=material or {}
    return result

def follow(mode,s,old,qs,b,trial):
    # Recheck the returned prose against the untouched source and, when supplied, independent evidence.
    changes=check(mode,old,qs)
    follow_packet={k:v for k,v in b.items()if k!='场景范围'}
    candidate,stage=guide(mode,s,follow_packet,len(qs),b.get('材料'))
    todo=changes['需核对']+stage['事实比对'].get('需核对',[])
    for part in stage['分段']:
        if part.get('跨段口径'):
            i=part['段']
            todo.append(dict(段=i,类别='总量与个体',意见='改稿根据总体变化推断具体个体行为，请对照原来观测的层次。',阻断=False))
    for v in todo:
        msg='第%d段 · '%v['段']+v['意见']
        dest=trial['阻断'] if v['阻断'] else trial['需复读']
        if msg not in dest:dest.append(msg)
    if stage['直接删节']['改动']:trial['需复读'].append('复读删节候选。核对正文已经写明相关条件。')
    if trial['阻断']or trial['需复读']:
        trial['建议']='退回' if trial['阻断'] else '复读'
        trial['可直接采纳的奖励']=None
    return candidate,dict(原稿比对=changes,回稿专项=stage)


def conservative_draft(mode,s,b,gross,info):
    """Produce an inspectable working draft; this is a reversible patch, not a quality vote."""
    from trim37 import split_spans
    from 复核流程 import apply
    report=info['专项回读'];trial=info['返修稿动态复核']
    blocked=defaultdict(list)
    def hold(i,hint):
        if hint not in blocked[i]:blocked[i].append(hint)
    for i,row in info['结果'].items():
        for msg in row.get('阻断',[]):hold(i,msg)
    for i,sec in trial.get('语境复核',{}).get('分段',{}).items():
        if sec['缺项']:hold(int(i),'原文要点缺失')
    for v in report['原稿比对'].get('需核对',[])+report['回稿专项']['事实比对'].get('需核对',[]):
        if v['阻断']:hold(v['段'],v['类别'])
    for row in report['回稿专项']['分段']:
        if row.get('跨段口径'):hold(row['段'],'将总体变化落实为已确认的个人行为')
    if trial['阻断']and not blocked:
        for i in b['目标']:hold(i,'整稿有未定位的冲突')
    before=units(s,b)
    for i in b['目标']:
        if any(a in before[i-1] and a not in gross[i-1]for a in b['奖励依据']['锚点']):hold(i,'原文锚点缺失')
    allowed={i:gross[i-1] for i in b['目标'] if i not in blocked and i not in b['保护段']and before[i-1]!=gross[i-1]}
    ps=paragraphs(s)
    if '场景范围'in b:
        out=[]
        for i,(l,r)in enumerate(b['场景范围'],1):
            out.extend([allowed[i]] if i in allowed else ps[l:r])
        draft='\n\n'.join(out)
    else:draft=apply(s,allowed)if allowed else s
    if mode=='E':
        diag=guide(mode,draft,b,len(ps),b.get('材料'))
        draft=diag[0];cuts=diag[1]['直接删节']
    else:cuts={'改动':[]}
    decision=dict(保留底稿={str(i):v for i,v in blocked.items()},采用返修供试读=sorted(allowed),工作稿删改=cuts,状态='工作稿只供对读，待核内容仍请与材料核实。')
    return draft,decision
