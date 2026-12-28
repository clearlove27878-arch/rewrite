"""Produce traceable, advisory-only notes from the R40 economics heads."""
import re
from semantic40 import scores, packet, editrow

def sentences(text):
    return [v.strip() for v in re.findall(r'[^。！？\n]+[。！？]?',text) if v.strip()]

def inspect(ps,materials,protect):
    # Keep line numbers stable. Scoring never modifies a paragraph or expands a plan.
    sentences_by_line = [sentences(p) for p in ps]
    jobs={'edit':[], 'cloze':[], 'relation':[]}
    out={'版本':'R40-B401','模式':'只读复核','跳过超长候选':0,'分句':[],'段间':[],'依据':[],'提示':{}}
    for i,ss in enumerate(sentences_by_line,1):
        if i in protect or not ss:
            continue
        for j,cur in enumerate(ss[1:],1):
            body,sep,tail=cur.rstrip('。！？').rpartition('，')
            if not sep or len(body)<5 or len(tail)<6:
                continue
            if len(ss[j-1])>108 or len(body)>88 or len(tail)>84:
                out['跳过超长候选']+=1
                continue
            jobs['edit'].append((editrow(ss[j-1],body,tail),i,j+1,tail,ss[j-1]))
        if i>1 and sentences_by_line[i-2] and len(ss)>1:
            left=sentences_by_line[i-2][-1]
            # Keep the right-hand continuation out of the candidate set.
            choices=ss[:3] if len(ss)>3 else ss[:2]
            q=left[-80:]+'[MASK]'+(ss[len(choices)][:75] if len(ss)>len(choices) else '')
            if all(len(s)<=165 for s in choices):
                for s in choices:
                    jobs['cloze'].append((packet(q,s),i,s))
            else:
                out['跳过超长候选']+=1
        evidence=sentences(materials.get(str(i),''))
        if evidence:
            claim=next((s for s in reversed(ss) if len(s)<=165 and len(s)>7),None)
            if claim:
                grams=lambda x:set(zip(x,x[1:]))
                words=grams(claim)
                shortlist=sorted((s for s in evidence if len(s)<=180),key=lambda s:-len(grams(s)&words))[:6]
                for s in shortlist:
                    jobs['relation'].append((packet(s,claim),i,s,claim))
    def note(i,topic,msg):
        out['提示'].setdefault(str(i),[]).append([topic,msg])
    def run(mode):
        jobs0=jobs[mode]
        return zip(jobs0,scores(mode,[r[0] for r in jobs0]),strict=True)
    best={}
    for (_,i,j,tail,before),v in run('edit'):
        protected=bool(re.search(r'\d|[％%]|不显著|显著|置信|标准误|口径|单位|定义|样本|基期|组间|未达|未通过|不能|尚未|不足|不确定|仅限|不代表|不意味着|无法|不等同|上限|下限',tail))
        out['分句'].append(dict(段=i,句=j,前句=before,末分句=tail,分数=round(v,5),保护=protected))
        if v>0 and not protected and v>best.get(i,(-1,))[0]:
            best[i]=(v,j,tail)
    for i,(_,j,tail) in best.items():
        note(i,'R40 · 分句',f'第{j}句末“{tail}”可能重述上文。核对主体和条件，有新增含义就保留。')
    for mode,key in [('cloze','段间'),('relation','依据')]:
        grouped={}
        for (_,i,*data),v in run(mode):
            grouped.setdefault(i,[]).append((v,*data))
        for i,choices in grouped.items():
            top=max(choices,key=lambda r:r[0])
            rec=dict(段=i,候选=[{'原句':r[1],'分数':round(r[0],5)} for r in choices],首选=top[1])
            if mode=='relation':
                rec['待核句']=top[2]
                note(i,'R40 · 材料定位','请对照原材料“'+top[1]+'”，复核该段结论。')
            elif top[1]!=choices[0][1] and top[0]-choices[0][0]>.25:
                note(i,'R40 · 段间',f'复读第{i-1}段结尾和本段开头，检查“{top[1]}”承接的是哪项发现。')
            out[key].append(rec)
    return out

def integrate(ps,packet,info,files,other,dump):
    d=inspect(ps,packet.get('材料',{}),packet['保护段'])
    stage='回稿' if other else '初稿'
    info['审读40']=d
    files['语义复核.json']=dump(d)
    lines=[]
    for i,items in d['提示'].items():
        if int(i) in packet['目标']:
            lines.extend(f'第{i}段　{msg}' for label,msg in items)
    if lines and not other:
        files['返修要求.txt']+='\n\nR40 复读线索，保留原定修改范围\n'+'\n'.join(lines[:8])
    return stage+'已用 R40 复核。分句和段间提示仅供复读。'
