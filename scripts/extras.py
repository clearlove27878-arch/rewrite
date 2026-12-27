"""Offline diagnostics. No component modifies the original or alters R35 logits."""
from pathlib import Path
import json,os,re,subprocess,shutil
from signals import signals,engine
def extra_checks(ps,g):
 seen=signals(ps,g)
 # Only flag within-document conflicts. Balanced quotes across multiple paragraphs need no alert.
 for j,p in enumerate(ps,1):
  if g=='E' and re.search('因此|据此',p):
   for sent in re.split('[。！？]',p):
    if re.fullmatch(r'\s*(?:据此|因此)[，, ]*(?:其|该|各|基准|回归|估计|结果|的|系数|交互项|值|分别|为|是|等于|约|p|t|DID|[0-9%−.，、 +\-*和与及]){2,}',sent) and re.search(r'\d',sent):
     seen[j].append(['结论落点','这个承接句只给出数值。核对读者能否从中得知比较对象和经济变化。']);break
  if g=='N'and p.count('。')>=3:
   pieces=[v.strip() for v in re.split('[。！？]',p) if v.strip()]
   if any(len(set(pieces[i+a][:2] for a in range(3)))==1 and re.fullmatch('[一-龥]{2}',pieces[i][:2]) for i in range(len(pieces)-2)):
    seen[j].append(['叙述节奏','连续三句用相同的两个字起笔。若是有意的反复或人物口吻，照留。'])
 node=shutil.which('node')
 status='zhlint 0.8.2'
 if node:
  try:
   env={k:v for k,v in os.environ.items() if k.upper() not in ['NODE_OPTIONS','NODE_PATH','NODE_EXTRA_CA_CERTS']}
   task=subprocess.run([node,str(Path(__file__).with_name('lint.mjs'))],input=json.dumps(ps,ensure_ascii=False).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,cwd=Path(__file__).parent,timeout=25,check=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
   flags=json.loads(task.stdout)
   if len(flags)!=len(ps):raise ValueError('标点结果不完整')
   for i,values in enumerate(flags,1):seen[i].extend(values)
  except (OSError,subprocess.SubprocessError,ValueError):status='标点组件未运行，人工核查'
 else:status='未找到 Node，标点需人工核查'
 return {'状态':status,'文本比对':engine,'段落':{str(k):v for k,v in seen.items()if v}}
