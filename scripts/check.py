"""Offline end-to-end smoke tests on synthetic examples. No user material is read."""
from pathlib import Path
import sys,json
import review
v=review.verify()
sys.path.insert(0,str(Path(__file__).resolve().parent/'core'))
review.quiet35.single()
from 协作35 import prepare35
from extras import extra_checks
from signals import engine
from reader37 import lexicon
from editor37 import route
from context35 import attach
from trim37 import propose,restore
from meaning37 import check
from reuse37 import pairsims
def main():
    items=[]
    def test(ok,label):
        if not ok:raise RuntimeError('自检未通过　'+label)
        items.append(label)
    test(bool(prepare35('E','基准回归系数为−0.032，大于−0.013。')['退回']),'带符号数值')
    test('需求弹性' in lexicon().hits('供给调整与需求弹性决定了价格变化。'),'术语')
    raw='试点村的客流提高了。上述结果仍需谨慎解读。'
    t,r=propose(raw)
    test(t=='试点村的客流提高了。'and restore(t,r)==raw,'删节和原文回填')
    end='本地区票价下调后通勤次数增加。'
    test(propose(end+'对于这一发现，我们不应赋予过多含义。')[0]==end,'删后语句完整')
    try:restore(t+'改',r)
    except ValueError:items.append('正文变动后拒绝回填')
    else:raise RuntimeError('未拒绝错位回填')
    test(propose(raw,locks=[1])[0]==raw and propose(raw,phrases={1:['谨慎解读']})[0]==raw,'原段和原话保护')
    pair='现有估计不足以区分两项措施各自的作用。'
    yes='本次改革同时调整申报和核查流程，两项措施的影响无法单独识别。'
    no='改革改变了企业补贴申报与核查的流程。'
    test(propose(yes+pair)[0]==yes and propose(no+pair)[0]==no+pair,'同一句在不同前文中的取舍')
    keep='农户的销售收入提高了。这并不意味着农户的利润提高，因为运输费用上涨了。'
    test(propose(keep)[0]==keep,'保留新增条件')
    role='抽查显示，不同门店的退货率有差异。'
    viewpoints=['店员认为这一结果仍需谨慎解释。','持谨慎态度的受访者多花了一刻钟。','即使双方都保持谨慎，均衡也会发生变化。','更为谨慎的一组平均多等了二十分钟。']
    guarded='\n'.join(role+p for p in viewpoints)
    test(propose(guarded)[0]==guarded,'区分作者提醒、他人立场和行为事实')
    caution='上月新签合同的等候时间延长了。对此仍应谨慎解读。'
    test(propose(caution)[0]=='上月新签合同的等候时间延长了。','只去除无新增条件的提示')
    opening='线上申请的平均办理时长缩短了。'
    specific='这一现象值得结合分支机构的排班情况进一步研究。'
    test(propose(opening+'这一现象值得进一步研究。')[0]==opening and propose(opening+specific)[0]==opening+specific,'区分泛论和新增研究对象')
    both='过去两组的减幅有别，但组间差异并不显著。尽管两组变化方向一致，但采用其他抽样方法仍需谨慎判断。'
    conflict=propose(both)[0]
    test(('尽管'in conflict)==('，但采用'in conflict),'成对的转折一并处理')
    contrast='现有资料无法揭示长期效应。现有资料无法揭示短期效应。'
    test(propose(contrast)[0]==contrast,'期限切换')
    test(pairsims([('原材料','原材料')])[0][0]>.9999,'语义检索')
    x=check('E',['承运人向货主支付货款。'],['货主向承运人支付货款。'])
    test(any(z['阻断']for z in x['需核对']),'主体方向')
    novel='他把报纸放回架上，朝窗口望了两回，长椅那头的座位仍空着。\n“她今天还来吗？”'
    n=prepare35('N',novel,protect=[2])
    attach('N',novel,n,{'mode':'N','sections':{'2':{'role':'对白'}}},4)
    test(route('N',novel,n,4)==novel and 2 not in n['目标'] and n['专项']['分段'][0]['窗口'],'小说保留原声')
    w=check('N',['我只是听人说她上了船。'],['我亲眼看见她上了船。'])
    test(any(not z['阻断']for z in w['需核对']),'人物见闻')
    from notes40 import inspect
    from reader37 import reader
    ref=reader('relation').layers[1].qkv
    paragraphs=['试验前两组条件保持一致。上月各组的平均成本接近。','本月企业成本有所下降。样本中小厂降幅较大，但组间差异未通过显著性检验。']
    context=inspect(paragraphs,{'2':'表中报告了小厂的成本降幅。各组均使用上月口径。'},[])
    test(len(context['段间'])==1 and len(context['依据'])==1 and len(context['分句'])==1,'语义复核三个分支')
    test(context['分句'][0]['保护'] and not inspect(paragraphs,{},[2])['分句'],'语义复核保留统计限定和保护段')
    test(reader('relation').layers[1].qkv is ref,'语义复核共享底层不改原读者')
    e=extra_checks(['本段,请核对符号。'],'E')
    print(json.dumps({'名称':v['display_name'],'调用':'$'+v['name'],'版本':v['version'],'校验文件':len(v['hashes']),'通过':items,'文本对照':engine,'标点':e['状态'],'标点示例命中':bool(e['段落'])},ensure_ascii=False))
if __name__=='__main__':main()
