"""Look for the point of a scene before suggesting a rhythm change. No automatic cuts."""
import re
# A previous commitment matters only if the current paragraph appears to reverse it.
COMMIT=re.compile('一直|向来|始终|无论如何|从来|决不|绝不|绝不会|死也|不肯|不愿|拒绝|恨透|不能让|怎么也不|都不肯|只肯|一口咬定|打定主意|说什么也|斩钉截铁|坚持|拦着|发誓|生怕|最怕|不许|舍不得|答应过|不敢|怕得|从不|从没|反对|厌恶|作罢|再三|认定|谁也别|连.{0,9}都|只要.{0,8}就|铁了心|宁肯|宁愿|非要|硬要|抵死|守了|最宝贝|心爱|最珍惜|当宝|执意|再也不|谁也不')
CHOSEN=re.compile('早(?:已|就).{0,16}(?:拿定|决定|打定|商量|答应|下定|理清|想好|想通)|终于.{0,7}(?:想通|决定|想好|同意|下定)|(?:原本|一直).{0,5}打算|已经答应|那时就已|再三考虑|权衡.{0,12}(?:后|过)|下了决心|这些话早|反复练过|早做好|做好了准备|有意|故意|只等|就等|装作|假装|佯装|为了拖延|强装|瞒着|试探|只好装|说谎|撒谎|演给|佯称|嘴上.{0,12}心里')
CHOICE=re.compile('答应|承认|主动|接过|交代|交给|交出|认了|签(?:了|上|好|字|下)|写下|落了|落下|出示|摁了|按下|放弃|改口|下定|心一横|转念|主意|反悔|同意|决定|原谅|松口|送给|还给|交完|把.{0,18}(?:送|交|塞|让|递|撕|毁|掰|推给|烧)|以后.{0,16}(?:归|给|还|不用)|退了|拒绝|报名|不走|开了门|扔掉|丢进|点了头|点点头|答了声|什么都说|说出了|说了实话|放下了|扔进|算了|好吧|笑着说|跟着.{0,8}走了|转身就走|从此|再也没有|两清|不去了|再不|捐了|原来|恍然|明白|才知道|当场|说走就走|当即|接下|一起去|一块儿去|留下来|递了过去|决定|头也不回')
MOMENT=re.compile('认出|看清|听清|听见.{2,16}(?:说|叫|喊|声)|看见|发现.{1,18}(?:原来|那个|那道|已经)|想起|摸到|看了.{0,8}又看|抖了|一怔|颤了|手.{0,8}一(?:抖|顿|松)|忽然.{0,8}听|那句|犹豫|想了很久|念到|读到|直到|怪不得|难怪|好一会|停了.{0,5}又|退了.{0,5}才|愣了|皱起|鼻子一酸|试了.{1,9}次|缩回|反复|欲言又止|话到嘴边|喉咙|半晌.{0,8}才')
RUSH=re.compile('来不及|赶紧|急着|得赶|赶去|紧急|正要|急忙|出事|抢救|迟到|马上|迫在|催促|连忙|挂念|还有.{0,7}(?:分钟|一刻钟)|冲出|只剩.{0,7}(?:分钟|一刻钟)|赶不上|急得|说好.{1,12}等|等着|催他|立刻|立即|正等|还在等|随时|再不.{0,9}就')
ROUTINE=re.compile('其余照旧|经过|路上|照例|例行|琐碎|日常|顺路|平常|一如往常|一切如常|无事|并无|并没|平静|往常一样|和平时|和平常|没什么|值班|每天|照常|习惯|过渡|穿过|去往|动身|出发')
LOAD=re.compile('接着|再把|又把|又去|又在|又从|又将|随后|才把|然后|一一|顺便|顺手|然后又|接下来|挨个|先把|依次|拐到|才去|紧接着|把.{0,15}放|收进|放回|摆正|这才|这时才|才从|还要|便又|最后|一遍|到.{1,6}去|一个个|再去|才到|，才|，再|，又|，将|，把|，还')
DRAMATIC=re.compile('怀疑|找.{0,8}证据|抢救|藏着|必须记住|探头|搏斗|交手|厮杀|刀锋|刺向|谁也没说|心虚|照着.{1,12}样子|不能让.{0,9}看见|不敢出声|守着|怕惊醒|不许出声|屏住|不出声|别出声|屏息|故意|唯恐|不让|害怕|等.{0,5}走远|跟踪|嫌疑|独自潜入|查找|搜查|躲在|摸进|命悬|临走|来不及.{1,9}道别|拖延|舍不得|生死|多年未见|头一次|最后一次|悬着|摸索|线索|秘密|试探|练了|反常|列车开动|失而复得|战场|对峙|分手|隔了.{1,4}年|交锋|分离|拆穿')
SUM=re.compile('原来.{0,20}(?:一直|才是|所有|真正|所谓|就是|他早|一生|一切|其实|并非|从来)|(?:忽然|终于|那一刻|这才|此刻|其实).{0,9}(?:明白|懂得|意识到|知道|看懂)|说明他|也就意味着|到头来|这才是|这便是|人(?:们)?总是|所谓的?|那才是|只有.{2,16}才算|这个世界|代价|心里(?:其实|都|早)|她知道.{0,6}那(?:便|就|也)是|他知道.{0,6}这(?:便|就|也)是|无非就是|归根到底|意味(?:着|深长)|早就成了|终究|这份.{1,4}(?:爱|情|心)|有一种|才算是|注定|其实他们|这世上|道理|永远|可见|这正是|一辈子|最好的|从此明白|这大概就是|才明白|才知道|往后余生')
def signals(prev,p,sec,inc,missing,exp,edge,verbs,theme,last):
    a=prev[-245:]+' '+(sec.get('goal') or '')
    role=sec['role'] if sec['explicit']else ''
    forced=bool(role in ('转折','展开','铺垫','停顿','对白','收束'))
    res={'前因':False,'当下选择':False,'转念依据':False,'连续动作':0,'情境保护':False,'建议':''}
    if role in ('停顿','对白','收束'):return res
    actions=len(LOAD.findall(p))
    earlier=bool(COMMIT.search(a))
    passed=bool(CHOSEN.search(a)or MOMENT.search(a[-50:]) and CHOSEN.search(p))
    attitude=bool(CHOICE.search(p))
    first=CHOICE.search(p)
    cue=bool(MOMENT.search(p[:first.end()] if first else p))
    quoted=p.count('“')+p.count('「')
    pressure=bool(DRAMATIC.search(a+p)and not re.search('并无|未遇|没有.{0,10}(?:风险|意外|波折|发现)|毫无',a))
    speech=bool(quoted and (passed or re.search('故意|硬着|试探|分明|撒谎|辩解|撞破|嘴硬|骗人|隐瞒|遮掩|不承认|死不承认|反话|赌气|违心',a)))
    res.update(前因=earlier,当下选择=attitude,转念依据=cue or passed,连续动作=actions,情境保护=speech or pressure)
    if speech or len(p)<17:return res
    # Contradiction in motive warrants a question to the editor, never an invented explanation.
    if (not passed and earlier and attitude and not cue and not theme and not forced
        and (not pressure or missing>=.45) and not re.search('(?:不肯|偏不|没有|不再|不愿|拒不|就是不|坚决不|从未|仍不).{0,4}(?:同意|递|给|说|松口|承认|签|答应|改变|放弃)',p)):
        res['建议']='转折缺一步'
    elif (last or exp>.83) and not forced and (SUM.search(p) and (exp>=.50 or len(SUM.findall(p))>=2) or exp>=.91 and not pressure and not quoted):
        res['建议']='结尾解释'
    elif not forced and not pressure and not theme and not passed and (not quoted or quoted>=3) and len(p)>=44:
        chain=actions>=2 or verbs>=4 or quoted>=4 or (p.count('，')>=4 and len(p)>60)
        context=bool(RUSH.search(a) or ROUTINE.search(a) or role=='过场')
        if chain and context and not cue and (inc>=.25 or role=='过场'):
            res['建议']='过场占幅'
        elif chain and context and actions>=3 and not edge and not cue and len(p)>66:
            res['建议']='过场占幅'
        elif chain and inc>=.93 and not cue and not attitude and not earlier and not edge:
            res['建议']='过场占幅'
    if not res['建议']and not forced and not passed and not pressure and not cue and missing>=.57 and (attitude or earlier)and len(p)>=24:
        res['建议']='转折缺一步'
    return res
