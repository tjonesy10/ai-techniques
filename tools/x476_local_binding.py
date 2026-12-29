"""Local role frames, nested noun phrases and clausal composition for COGS."""
import collections
import hashlib
import json
import re
import resource
import sys
import time
from pathlib import Path
from x475_cogs_binding import parse, fit, predict, rows, digest, TRAIN_SHA, DEV_SHA

DET={"a","the"}

def model(train):
    lex,_,_=fit(train)
    # Recover typed isolated primitives, not inferred gold from the evaluation.
    observations=collections.defaultdict(set)
    for w,v in lex.items():
        observations[w].add(v)
    prep=set()
    prim_roles=collections.defaultdict(set)
    for text,target,cat in train:
        if cat=="primitive":
            if text==target:
                observations[text].add(("C",text))
            elif target==f"LAMBDA a . {text} ( a )":
                observations[text].add(("N",text))
            elif "LAMBDA e ." in target:
                observations[text].add(("V",text))
                prim_roles[text].update(re.findall(r" \. (agent|theme|recipient) \(",target))
        else:
            prep.update(re.findall(r" \. nmod \. (\w+) \(",target))
    # Only regular inflections for otherwise unknown forms of isolated verbs.
    for lemma in prim_roles:
        past=lemma+"d" if lemma.endswith("e") else lemma[:-1]+"ied" if lemma.endswith("y") and lemma[-2] not in "aeiou" else lemma+"ed"
        if past not in observations:
            observations[past].add(("V",lemma))
    lex={w:next(iter(v)) for w,v in observations.items() if len(v)==1}
    pooled=collections.defaultdict(set)
    specific=collections.defaultdict(set)
    eligible=0
    # Build local frames from source-aligned complete annotations.
    for text,target,cat in train:
        try:
            atoms,anchors=parse(text,target)
            chunks,base=segment(text,lex,prep)
            if any(lex.get(text.split()[p])!=val for p,val in anchors.items()):
                continue
            gold=set(re.split(r" ; | AND ",target))
            if not base<=gold:
                continue
            used=set(base)
            entries=[]
            for i,slots in enumerate(chunks):
                indices={p:j for j,(_,p) in enumerate(slots) if p is not None}
                root=next(p for kind,p in slots if kind=="V")
                nxt=next((p for kind,p in chunks[i+1] if kind=="V"),None) if i+1<len(chunks) else None
                frame=[]
                for star,rel,pos in atoms:
                    if not rel or rel[0]=="nmod" or pos[0][1] not in indices:
                        continue
                    h,a=pos[0][1],pos[1][1]
                    if slots[indices[h]][0]!="V":
                        raise ValueError
                    dest=-1 if rel==("ccomp",) and a==nxt else indices[a]
                    frame.append((indices[h],rel[0],dest))
                frame=tuple(sorted(frame))
                candidate=render(text,lex,slots,frame,nxt)
                used.update(candidate)
                key=tuple(k for k,p in slots)
                spec=tuple(lex[text.split()[p]][1] if k=="V" else k for k,p in slots)
                entries.append((key,spec,frame))
            if used!=gold:
                continue
            eligible+=1
            for key,spec,frame in entries:
                pooled[key].add(frame); specific[spec].add(frame)
        except (ValueError,KeyError,StopIteration,IndexError):
            continue
    return lex,prep,pooled,specific,prim_roles,eligible

def segment(text,lex,prep):
    words=text.split()
    if not words or words[-1]!=".": raise ValueError
    chunks=[[]]; base=set()
    def noun(i):
        if words[i].lower() in DET and i+1<len(words) and lex.get(words[i+1], ("",))[0]=="N":
            p=i+1
            base.add(("* " if words[i].lower()=="the" else "")+f"{lex[words[p]][1]} ( x _ {p} )")
            return p,i+2
        if lex.get(words[i], ("",))[0]=="C" and words.count(words[i])==1:
            return i,i+1
        raise ValueError
    i=0
    while i<len(words)-1:
        w=words[i]; kind=lex.get(w,("",))[0]
        if w.lower() in DET or kind=="C":
            p,i=noun(i); chunks[-1].append(("NP",p))
            h=p
            while i<len(words)-1 and words[i] in prep:
                if lex[words[h]][0]!="N": raise ValueError
                rel=words[i]; a,i=noun(i+1)
                if lex[words[a]][0]!="N": raise ValueError
                base.add(f"{lex[words[h]][1]} . nmod . {rel} ( x _ {h} , x _ {a} )")
                h=a
        elif w=="that":
            chunks[-1].append(("that",None)); chunks.append([]); i+=1
        elif kind=="V":
            chunks[-1].append(("V",i)); i+=1
        elif w in {"was","to","by"}:
            chunks[-1].append((w,None)); i+=1
        else:
            raise ValueError("unknown or ungrounded")
    if any(not any(k=="V" for k,p in slots) for slots in chunks): raise ValueError
    return chunks,base

def render(text,lex,slots,frame,nxt):
    words=text.split(); out=[]
    for head,rel,dest in frame:
        h=slots[head][1]; a=nxt if dest==-1 else slots[dest][1]
        if a is None: raise ValueError
        arg=words[a] if lex[words[a]][0]=="C" else f"x _ {a}"
        out.append(f"{lex[words[h]][1]} . {rel} ( x _ {h} , {arg} )")
    return out

def local(text,m,arm):
    lex,prep,pooled,specific,prim_roles,_=m
    try:
        chunks,base=segment(text,lex,prep)
        words=text.split()
        for i,slots in enumerate(chunks):
            key=tuple(k for k,p in slots)
            spec=tuple(lex[words[p]][1] if k=="V" else k for k,p in slots)
            nxt=next((p for k,p in chunks[i+1] if k=="V"),None) if i+1<len(chunks) else None
            options=pooled.get(key,set()) if arm=="local_pooled" else specific.get(spec) or pooled.get(key,set())
            if len(options)>1 and arm=="local_typed":
                # Use primitive role evidence to distinguish ambiguous intransitive frames only.
                options={f for f in options if all(not (key==("NP","V") and lex[words[slots[h][1]]][1] in prim_roles and r not in prim_roles[lex[words[slots[h][1]]][1]]) for h,r,d in f)}
            if len(options)!=1: return None
            base.update(render(text,lex,slots,next(iter(options)),nxt))
        return sorted(base)
    except (ValueError,KeyError,IndexError,StopIteration):
        return None

def score(train_path,eval_path,seen_paths):
    st=time.process_time()
    assert digest(train_path)==TRAIN_SHA
    train=rows(train_path); seen={r[0] for p in [train_path,*seen_paths] for r in rows(p)}
    baseline=fit(train); m=model(train)
    fit_cpu=time.process_time()-st
    metrics=collections.defaultdict(collections.Counter); traces=[]
    for i,(text,target,cat) in enumerate(rows(eval_path)):
        group="seen" if text in seen else "disjoint"
        outputs={"cascade":predict(text,baseline)["cascade"],**{a:local(text,m,a) for a in ["local_pooled","local_typed"]}}
        gold=sorted(re.split(r" ; | AND ",target))
        verdicts={a:"held" if v is None else "exact" if v==gold else "wrong" for a,v in outputs.items()}
        for a,v in verdicts.items():
            metrics[group,cat,a]["n"]+=1; metrics[group,cat,a][v]+=1
        traces.append({"index":i,"sha":hashlib.sha256(text.encode()).hexdigest(),"category":cat,"group":group,"verdicts":verdicts,"outputs":outputs})
    return {"eval_sha":digest(eval_path),"counts":{"|".join(k):dict(v) for k,v in sorted(metrics.items())},"eligible_train":m[-1],"local_pooled_frames":len(m[2]),"local_specific_frames":len(m[3]),"traces":traces},{"fit_cpu_s":fit_cpu,"total_cpu_s":time.process_time()-st,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
if __name__=="__main__":
    train,evaluation,report,timing,*seen=sys.argv[1:]
    r,t=score(train,evaluation,seen)
    Path(report).write_text(json.dumps(r,sort_keys=True)+"\n")
    Path(timing).write_text(json.dumps(t,sort_keys=True)+"\n")
