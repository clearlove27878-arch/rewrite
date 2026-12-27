"""Evaluate writer revisions against the same source. No LLM, network or weight updates."""
import json,sys,hashlib,argparse
from pathlib import Path
import review
def main(args=None):
 p=argparse.ArgumentParser(description='最多三次改稿，按同一原稿、同一任务要求复核。')
 p.add_argument('mode',choices=['E','N']);p.add_argument('src',type=Path);p.add_argument('dst',type=Path)
 p.add_argument('--plan',type=Path,required=True);p.add_argument('--drafts',type=Path,nargs='+',required=True)
 p.add_argument('--protect',type=int,nargs='*',default=[]);p.add_argument('--anchor',action='append',default=[])
 p.add_argument('--evidence',type=Path);p.set_defaults(green=False)
 a=p.parse_args(args)
 if len(a.drafts)>3 or a.dst.exists():p.error('请使用新目录，每批最多三稿')
 if not review.read_json(a.plan).get('sections'):p.error('先按原稿写好要点')
 dataset=[a.src,a.plan]+a.drafts+([a.evidence]if a.evidence else[])
 snap={q:review.sha(q)for q in dataset}
 records=[];seen=set();stop='';ready=None;best=None;lastmissing=set();pending=set();previous=None
 a.dst.mkdir(parents=True)
 for j,file in enumerate(a.drafts,1):
  for fp in dataset:
   if review.sha(fp)!=snap[fp]:raise ValueError('评阅过程中有输入发生变化')
  txt=review.load_text(file)[0];key=hashlib.sha256(''.join(txt.split()).encode('utf8')).hexdigest()
  if key in seen:stop='稿件重复，停止继续修改';break
  seen.add(key)
  d=a.dst/('第%d次'%j)
  b=argparse.Namespace(mode=a.mode,src=a.src,dst=d,plan=a.plan,evidence=a.evidence,anchor=a.anchor,protect=a.protect,green=a.green,limit=4,compare=file,packet=None,reply=None,history=[],title=a.src.stem+' · 第%d次复核'%j)
  review.run(b)
  report=review.read_json(d/'两稿核对.json')['返修稿动态复核']
  missing={(i,w)for i,v in report['语境复核']['分段'].items()for w in v['缺项']}
  issue=bool(report['语境复核']['待核']or report['阻断'])
  newloss=sorted(missing-lastmissing) if j>1 else []
  entry={'轮次':j,'稿件':file.name,'内容待核':report['语境复核']['待核'],'新增缺项':newloss,'阻断':report['阻断'],'建议':report['建议'],'需复读':report['需复读'],'原稿复核':str(d.name+'/复读要点.txt')}
  if pending:
   from 交稿检查 import paragraphs
   outside=[i for i,(x,y) in enumerate(zip(paragraphs(previous),paragraphs(txt),strict=True),1) if x!=y and i not in pending]
   if outside:entry['越出补修范围']=outside;issue=True
  pending={int(i) for i,k in newloss};previous=txt
  records.append(entry)
  if not issue and not newloss and not report['需复读']:best=j
  if not issue and report['建议']=='进入试读':ready=j
  lastmissing=missing
  if report['阻断']or entry.get('越出补修范围'):stop='退回当前稿，保留前次记录，检查冲突';break
  if newloss and j==len(a.drafts):stop='仅补修新缺项所在段，不扩大改写范围' if j<3 else '达到三稿上限，保留相关原段';break
  if j==3:stop='已到三次上限，按原文复读后交付或保留原文';break
 if not stop:
  last=records[-1]
  stop=('读原句与待核反馈，必要时只改有关段落' if last['需复读'] else '保留原稿或此前较好版本' if last['建议']=='倾向保留原稿' else '进入试读。核实内容后再选稿。')
 state=dict(版本=review.verify()['version'],原文=snap[a.src],计划=snap[a.plan],逐轮记录=records,最近可试读稿次=ready,最近无待核稿次=best,下一步=stop)
 (a.dst/'轮次.json').write_text(review.dump(state),'utf8')
 print(review.dump(state))
if __name__=='__main__':main()
