"""rewrite · local review, reversible cuts, revision checks and standalone report."""
import sys,re,json,zipfile,hashlib,datetime,os,argparse
from pathlib import Path
from xml.etree import ElementTree as XML
from collections import Counter
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
import quiet35
quiet35.start()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify():
 manifest=json.loads((ROOT/'assets'/'release.json').read_text(encoding='utf8'))
 for name,h in manifest['hashes'].items():
  if sha(ROOT/name)!=h:raise ValueError('文件与正式版不一致，请核对 '+name)
 if not __debug__:raise ValueError('复核时请保留断言，勿使用 -O')
 return manifest
def load_text(p):
 p=Path(p)
 if p.suffix.lower()=='.docx':
  with zipfile.ZipFile(p) as f:
   member=f.getinfo('word/document.xml')
   if member.file_size>64000000:raise ValueError('请按章节拆分超大 Word 文档。')
   raw=f.read(member)
  if b'<!DOCTYPE' in raw or b'<!ENTITY' in raw:raise ValueError('文档 XML 包含异常声明')
  body=XML.fromstring(raw).find('{*}body')
  lines=[];skipped=Counter()
  if body is None:raise ValueError('文档缺少正文')
  ns=body.tag.split('}')[0]+'}'
  for e in body:
   typ=e.tag.split('}')[-1]
   if typ=='tbl':skipped['表格']+=1
   if typ!='p':continue
   if e.find('.//{*}drawing')is not None:skipped['插图或文本框']+=len(e.findall('.//{*}drawing'))
   if e.find('.//{*}oMath')is not None:skipped['公式']+=1
   def text(node):
    if node.tag in {ns+'del',ns+'moveFrom',ns+'drawing',ns+'pict',ns+'object',ns+'txbxContent'}:return ''
    if node.tag==ns+'t':return node.text or ''
    if node.tag in {ns+'tab',ns+'br',ns+'cr'}:return ' '
    return ''.join(text(x)for x in node)
   z=text(e).strip()
   if z and re.search(r'\w',z):lines.append(z)
   elif z:skipped['纯符号行']+=1
  t='\n'.join(lines)
  scope='仅读取 Word 正文段落。表格、图形、公式、脚注和页眉页脚请回原件核对。'
  if skipped:scope+='已跳过'+'、'.join(k+str(v)+'处'for k,v in skipped.items())+'。'
 elif p.suffix.lower() in {'.txt','.md'}:
  t=p.read_text('utf-8-sig').strip();scope='按非空行定位，单独一行的图表标记保留在原位。'
 else:raise ValueError('请选择 DOCX、UTF-8 TXT 或 Markdown 文件。')
 if not t or not re.search(r'\w',re.sub(r'\[\[[A-Z0-9]+\]\]','',t)):raise ValueError('没有可读正文。')
 return t,scope
def render(g,s,packet,info,title,other=None,record=None,scope='',paired=False):
 from signals import signals,reminders,diff,engine
 from 协作35 import paragraphs,split,nchar,source,pstats,profile
 ps=paragraphs(s)
 bounds=packet.get('场景范围',[(i,i+1)for i in range(len(ps))])
 groups=['\n'.join(ps[l:r])for l,r in bounds]
 if paired:groups=ps;bounds=[(i,i+1)for i in range(len(ps))]
 from extras import extra_checks
 base=extra_checks(groups,g)
 side={int(k):v for k,v in base['段落'].items()}
 scope+='  标点复核 · '+base['状态']+'。'
 import gzip
 words=json.loads(gzip.decompress((ROOT/'assets/glossary.gz').read_bytes())) if g=='E'else {}
 exp=re.compile('|'.join(map(re.escape,sorted(words,key=len,reverse=True)))) if words else None
 def glossary(t):
  if not exp:return []
  return [[k]+words[k] for k in dict.fromkeys(exp.findall(t)) if k!='进一步']
 special=packet['奖励依据']
 before=pstats(ps);tp=paragraphs(other)if other is not None else []
 if paired and len(tp)!=len(ps):raise ValueError('两版段数不同。请先人工确认场景对齐，或按指定段号提交返修。')
 danger={int(i) for i,_ in packet['退回']};notes={}
 for i,txt in packet['待复读']:
  indexes=i if isinstance(i,(tuple,list))else [i]
  for j in indexes:notes.setdefault(j,[]).append(['语境复读',txt])
 rows=[];record=record or {}
 revised=(tp if paired else [record.get(i,t)for i,t in enumerate(groups,1)]) if other is not None else []
 postside=extra_checks(revised,g) if revised else {}
 info['辅助检查']={'初稿':base,'回稿':postside}
 nums=[];positions=[]
 for i,(t,(l,r))in enumerate(zip(groups,bounds),1):
  hints=[[a[1],a[2]]for a in packet['动作'].get(str(i),[])]
  cuts=[e for e in packet.get('专项',{}).get('直接删节',{}).get('改动',[]) if e['段']==i]
  beforeHtml=afterHtml=''
  suggestions=notes.get(i,[])+side.get(i,[])
  suggestions.extend(info.get('审读40',{}).get('提示',{}).get(str(i),[]))
  for z in cuts:suggestions.append(['直接删节 · 原稿',z['删']+'　'+z['理由']])
  pending=info.get('专项回读',{})
  for z in pending.get('回稿专项',{}).get('直接删节',{}).get('改动',[]):
   if z['段']==i:suggestions.append(['直接删节 · 回稿',z['删']+'　'+z['理由']])
  for z in pending.get('原稿比对',{}).get('需核对',[]):
   if z['段']==i:suggestions.append([z['类别'],z['意见']])
  b=tp[i-1] if paired else record.get(i,t)
  if other is not None:
   for sent in split(b):nums.append(nchar(sent));positions.append(i)
  if other is not None and b!=t:
   for label,note in postside['段落'].get(str(i),[]):
    suggestions.append(['改稿 · '+label,note])
   beforeHtml,afterHtml=diff(t,b)
   suggestions+=reminders(g,t,b,special['锚点'])
  cr=info.get('返修稿动态复核',{}).get('语境复核',{}).get('分段',{}).get(str(i),{})
  context=packet.get('语境',{}).get('sections',{}).get(str(i),{})
  if context.get('explicit'):
   suggestions+=[['段落用途 · '+context['role'],context['goal']]] if context['goal'] else []
  suggestions+=[['内容复核',msg] for msg in cr.get('待核',[])]+[['语境',msg]for msg in cr.get('复读提示',[])]
  extra=info.get('结果',{}).get(i,{})
  post=info.get('改稿复查',info.get('全收时检查',{}))
  new_blocks=[z for k,z in post.get('退回',[])if k==i]
  if new_blocks:suggestions.append(['返修稿冲突','、'.join(new_blocks[0])])
  if b!=t:
   for _,typ,how in post.get('动作',{}).get(str(i),[]):
    if not any(k==typ for k,_ in hints):suggestions.append(['改稿 · '+typ,how])
  suggestions+=[['回稿待核',v]for v in extra.get('待核',[])]
  suggestions+=[['回稿退回',v]for v in extra.get('阻断',[])]
  blocked=i in danger or bool(extra.get('阻断')) or bool(new_blocks) or any(z['阻断']and z['段']==i for u in [packet.get('专项',{}).get('事实比对',{}),pending.get('原稿比对',{}),pending.get('回稿专项',{}).get('事实比对',{})]for z in u.get('需核对',[]))
  rows.append(dict(i=i,gloss=glossary(t),plain=b if b!=t else '',loc=str(l+1)if r==l+1 else str(l+1)+'–'+str(r),text=t,changed=bool(beforeHtml or afterHtml),left=beforeHtml,right=afterHtml,
   issues=hints,extra=suggestions,selected=(i in packet['目标']),protected=i in packet['保护段'],level=3 if blocked else 2 if hints else 1 if suggestions else 0,
   role=context.get('role',''),marked=context.get('explicit',False),sentences=split(t),edits=split(b),
   lens=[nchar(a)for a in split(t)]))
 def stats(v):return [v[k]for k in ['字数','句数','段数','十字内','连续最长','最长句']]
 data=dict(title=title,newLengths=nums,newMap=positions,genre=g,doc=source(s),pair=source(other or ""),weight=special['权重'],rows=rows,stats=stats(before),
   after=stats(pstats(tp))if other is not None else None,scope=scope,tool=engine,task=info.get('本轮返修要求',packet['给执笔者']),
   trial=info.get('返修稿动态复核',{}),kept=info.get('自动候选段',[]),paired=paired,grouped='场景范围'in packet)
 data['cuts']=[]
 data['working']=info.get('试读预览')
 if g=='E':
  for name,text,log in [('初稿',s,packet['专项']['直接删节']),('回稿',other,info.get('专项回读',{}).get('回稿专项',{}).get('直接删节',{}))]:
   if not text or not log.get('改动'):continue
   groups=[]
   for row in log['判读']:
    a,b=row['位置']
    changes=[e for e in log['改动'] if a<=e['起'] and e['止']<=b]
    if not changes:continue
    value=text[a:b]
    for e in reversed(changes):
     value=value[:e['起']-a]+e['替']+value[e['止']-a:]
    groups.append(dict(i=row['段'],a=a,b=b,old=text[a:b],new=value,spans=[[e['起']-a,e['止']-a]for e in changes],
                   why='。'.join(dict.fromkeys(e['理由']for e in changes)),
                   proof='　'.join(dict.fromkeys(e['依据']for e in changes))))
   data['cuts'].append(dict(name=name,src=text,groups=groups))
 payload=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026')
 vendor=ROOT/'assets/vendor/uplot'
 bundle='/*! '+(vendor/'LICENSE').read_text('utf8')+' */\n'+(vendor/'uPlot.iife.min.js').read_text('utf8')
 css=(vendor/'uPlot.min.css').read_text('utf8')
 return (ROOT/'assets/review.html').read_text('utf8').replace('/*VENDORCSS*/',css).replace('/*VENDORJS*/',bundle).replace('/*PAYLOAD*/',payload)
def read_json(p):return json.loads(p.read_text('utf-8-sig'))
def dump(v):return json.dumps(v,ensure_ascii=False,indent=1)
def run(a):
 m=verify()
 sys.path[:0]=[str(HERE/'core'),str(HERE)]
 from 协作35 import prepare35,receive35,paragraphs,source,extract,analyze,tags,revise
 quiet35.single()
 from reward35 import gain
 from context35 import attach,units,adjudicate
 from editor37 import route,follow
 s,scope=load_text(a.src)
 if any(not re.search(r'\w',p)for p in paragraphs(s)):raise ValueError('纯符号独立行无法可靠定位，请提供按段划分的文本。')
 if a.dst.exists():raise ValueError('输出目录已存在。请另选新目录，原文件保持不变。')
 if bool(a.reply)!=bool(a.packet)or (a.compare and a.reply):raise ValueError('定点回稿需同时给出检查记录与回稿，不与全文对照混用。')
 patch=getattr(a,'supplement',None)
 if patch and not a.reply:raise ValueError('补修要和首次记录、返修稿一起复核')
 if a.limit<1:raise ValueError('返修段数应大于零')
 other=None;record={};info={};files={}
 if a.reply:
  if a.plan or getattr(a,'evidence',None):raise ValueError('回稿沿用初次计划和对照材料，不接受事后改变标准')
  raw=read_json(a.packet)
  if raw.get('input')!=sha(a.src)or raw.get('release')!=sha(ROOT/'assets/release.json'):raise ValueError('初稿或程序版本已变，请重新审读。')
  b=raw['packet']
  if raw['digest']!=source(dump(b))or a.mode!=b['体裁']or source(s)!=b['原始摘要']:raise ValueError('记录或文体不符。')
  if a.mode=='E':
   from trim37 import restore
   log=b['专项']['直接删节']
   draft=s
   for e in reversed(log['改动']):
    if draft[e['起']:e['止']]!=e['删']:raise ValueError('旧删节的原文不符')
    draft=draft[:e['起']]+e['替']+draft[e['止']:]
   if restore(draft,log)!=s:raise ValueError('删节记录未能通过还原核对')
   files['删节候选.txt']=draft
   files['删改记录.json']=dump(log)
  if not b['目标']:raise ValueError('没有请求返修的段落。')
  rep=a.reply.read_text('utf-8-sig')
  marks=re.findall(r'(?m)^\s*【([0-9]+)】',rep)
  if len(marks)!=len(set(map(int,marks))) or any(str(int(k))!=k for k in marks):raise ValueError('段号重复或格式不符')
  record=extract(rep,b['目标'])
  if patch:
   from brief37 import supplement
   # Reconstruct eligibility from the locked original and actual first reply. A patch
   # cannot expand its own scope by supplying alternate metadata.
   previous,raw_draft,_=receive35(s,b,rep)
   orig=units(s,b)
   gross=[record.get(i,t)for i,t in enumerate(orig,1)]
   if '场景范围'in b:raw_draft='\n'.join(gross)
   _,stage=follow(a.mode,raw_draft,orig,gross,b,previous['返修稿动态复核'])
   allowed=supplement(a.mode,b,raw_draft,stage)['段号']
   if not allowed:raise ValueError('本稿没有可补修段')
   changed=extract(patch.read_text('utf-8-sig'),allowed)
   record.update(changed)
   rep='\n'.join('【%d】'%i+record[i]for i in b['目标'])
  info,other,candidate=receive35(s,b,rep)
  if patch:
   info['补修记录']=dict(段号=allowed,回稿摘要=sha(a.reply),补修摘要=sha(patch))
  orig=units(s,b)
  gross=[record.get(i,t)for i,t in enumerate(orig,1)]
  kept=[record[i]if i in info['自动候选段']else t for i,t in enumerate(orig,1)]
  for key,qs in [('返修稿',gross),('自动候选',kept)]:
   adjudicate(a.mode,orig,qs,b,info[key+'动态复核'])
   rawtext=other if key=='返修稿' else candidate
   if '场景范围'in b:rawtext='\n'.join(qs)
   if key=='自动候选'and not info['自动候选段']:continue
   cut,rr=follow(a.mode,rawtext,orig,qs,b,info[key+'动态复核'])
   if key=='返修稿':info['专项回读']=rr;revised=cut
   else:info['候选回读']=rr
  if info['自动候选段'] and info['自动候选动态复核']['建议']!='进入试读':
   info['暂缓采用段']=info['自动候选段'];info['自动候选段']=[];candidate=s;info['提示']='先读原稿与改动位置，保留原文。'
  if not patch and not info['返修稿动态复核']['阻断']:
   from brief37 import supplement
   raw_draft=other if '场景范围'not in b else '\n'.join(gross)
   req=supplement(a.mode,b,raw_draft,info['专项回读'])
   if req['段号']:
    files['补修要求.txt']=req['内容'];info['补修限定']=req['段号']
    info['返修稿动态复核']['建议']='复读'
    info['返修稿动态复核']['可直接采纳的奖励']=None
    if info['自动候选段']:
     info['暂缓采用段']=info['自动候选段'];info['自动候选段']=[];candidate=s
  from editor37 import conservative_draft
  work,trace=conservative_draft(a.mode,s,b,gross,info)
  info['分段试读']=trace
  files.update({'复核.json':dump(info),'待复读全文.txt':other,'候选正文.txt':candidate,'分段试读.txt':work})
 else:
  history=[load_text(x)[0]for x in a.history]
  b=prepare35(a.mode,s,a.limit,a.green,a.protect,anchors=a.anchor,history=history)
  attach(a.mode,s,b,read_json(a.plan) if a.plan else None,a.limit)
  evidence=getattr(a,'evidence',None)
  cut=route(a.mode,s,b,a.limit,read_json(evidence)if evidence else None)
  if a.mode=='E':
   files['删节候选.txt']=cut
   files['删改记录.json']=dump(b['专项']['直接删节'])
  if a.compare:
   other,_=load_text(a.compare)
   if len(paragraphs(other))!=len(paragraphs(s)):raise ValueError('两稿段落数量不一致，请先人工对齐。')
   if '场景范围'in b:raise ValueError('逐行碎片稿请先人工划分对应场景，避免错位。')
   f=gain(a.mode,s,other,green=a.green,anchors=a.anchor,locked=b['奖励依据'])
   adjudicate(a.mode,paragraphs(s),paragraphs(other),b,f)
   out=analyze(a.mode,other,green=a.green)
   info={'返修稿动态复核':f,'改稿复查':out}
   revised,rr=follow(a.mode,other,paragraphs(s),paragraphs(other),b,f)
   info['专项回读']=rr
   # A comparison may deliberately show mistakes. An edited protected paragraph must never pass.
   if any(paragraphs(s)[i-1]!=paragraphs(other)[i-1] for i in b['保护段']):
    f['阻断'].append('保护段变动');f['建议']='退回';f['可直接采纳的奖励']=None
   files['两稿核对.json']=dump(info)
  files['检查.json']=dump(dict(input=sha(a.src),release=sha(ROOT/'assets/release.json'),digest=source(dump(b)),packet=b))
  files['返修要求.txt']=b['给执笔者'] or '没有自动指定的返修段。请查看语境提示与原文。'
 if a.mode=='E' and other is not None:
  files['回稿删节候选.txt']=revised
  files['回稿删改记录.json']=dump(info['专项回读']['回稿专项']['直接删节'])
 if a.mode=='E':
  scope+='  初稿有%d处可还原删节。'%len(b['专项']['直接删节']['改动'])
 if '分段试读.txt' in files:
  trace=info['分段试读']
  info['试读预览']=dict(text=files['分段试读.txt'],kept=trace['保留底稿'],accepted=trace['采用返修供试读'],cuts=len(trace['工作稿删改'].get('改动',[])))
 if a.mode=='E' and not getattr(a,'stable',False):
  from notes40 import integrate
  scope+='  '+integrate(paragraphs(other if other is not None else s),b,info,files,other is not None,dump)
  if not other:info['本轮返修要求']=files['返修要求.txt']
 files['审读.html']=render(a.mode,s,b,info,a.title or a.src.stem,other,record,scope,paired=bool(a.compare))
 files['用语与标点.json']=dump(info['辅助检查'])
 trial=info.get('返修稿动态复核')
 if trial:
  context=trial.get('语境复核',{})
  follow=['本轮建议　'+trial['建议']]+trial['阻断']+trial['需复读']
  for k,reason in info.get('分段试读',{}).get('保留底稿',{}).items():
   follow.append('第'+k+'段保留底稿　'+'、'.join(reason))
  for i,sec in context.get('分段',{}).items():
   if sec['复读提示']:follow.append('第'+i+'段　'+'　'.join(sec['复读提示']))
  for i,notes in info['辅助检查']['回稿'].get('段落',{}).items():
   follow+=['第'+i+'段　'+label+'　'+msg for label,msg in notes]
  for i,items in info.get('审读40',{}).get('提示',{}).items():
   follow.extend('第'+i+'段　'+label+'　'+msg for label,msg in items)
  files['复读要点.txt']='\n'.join(follow)
  files['语境核对.json']=dump(context)
 else:
  # Local language checks are context for the author, never orders to normalize punctuation.
  hints=[]
  for i,notes in info['辅助检查']['初稿'].get('段落',{}).items():
   if int(i) in b['目标']:hints+=['第'+i+'段　'+label+'　'+msg for label,msg in notes]
  if hints:files['返修要求.txt']+='\n按语境决定是否处理\n'+'\n'.join(hints[:10])
 a.dst.mkdir(parents=True,exist_ok=False)
 for n,v in files.items():
  with (a.dst/n).open('x',encoding='utf8')as fp:fp.write(v)
 print(dump(dict(工具=m['display_name'],版本=m['version'],报告=str(a.dst/'审读.html'),首批=b['目标'],其他提示=b['其余警报'],退回=b['退回'],原稿可还原删节=len(b['专项']['直接删节']['改动']),回稿处置=info.get('返修稿动态复核',{}).get('建议'))))
 return a.dst/'审读.html'
def parser():
 p=argparse.ArgumentParser(description='经济学 E 或小说 N。输出必须是新文件夹。')
 p.add_argument('mode',choices=['E','N']);p.add_argument('src',type=Path);p.add_argument('dst',type=Path)
 p.add_argument('--protect',type=int,nargs='*',default=[]);p.add_argument('--anchor',action='append',default=[])
 p.add_argument('--history',nargs='*',type=Path,default=[]);p.add_argument('--limit',type=int,default=4)
 p.add_argument('--packet',type=Path);p.add_argument('--reply',type=Path);p.add_argument('--compare',type=Path)
 p.add_argument('--supplement',type=Path,help='一次局部补修，只接受程序指定的段号')
 p.add_argument('--plan',type=Path,help='改稿前的段落用途、关键内容与允许的范围')
 p.add_argument('--evidence',type=Path,help='原始材料摘录，JSON 对象，键为段号，值为原始文字')
 p.add_argument('--stable',action='store_true',help='仅使用原有流程，跳过语义建议')
 p.set_defaults(green=False);p.add_argument('--title');return p
if __name__=='__main__':
 try:run(parser().parse_args())
 except Exception as e:print('未生成报告。'+str(e),file=sys.stderr);sys.exit(1)
