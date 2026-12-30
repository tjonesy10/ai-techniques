"""Pinned compact neural reader proposals; source coordinates are not authority."""
import collections
import datetime
import hashlib
import json
import math
import resource
import sys
import time
from pathlib import Path

from tools.x546_dialogue_text_receipts import PIN, SENTINEL, prepare
from tools.x547_dialogue_shortlists import selected, Index, tokens, qualifies
from tools.x347_neural_span_transfer import MODEL, sha, encode, span, packed

ARMS = ("full", "one", "three")

def select(data, tok):
    old, _ = prepare(data)
    ids = {r[0] for r in old}
    excluded = {p["title"].strip().casefold() for p in data
                if any(x["id"] in ids for x in p["paragraphs"])}
    excluded.update(t for t, _ in selected(data)[0])
    candidates = {}
    for page in sorted(data, key=lambda p: hashlib.sha256(
            ("X548:" + p["title"].strip().casefold()).encode()).hexdigest()):
        title = page["title"].strip().casefold()
        if title in excluded or title in candidates:
            continue
        for p in page["paragraphs"]:
            raw = p["context"]
            if not raw.endswith(SENTINEL) or len(raw)-len(SENTINEL)<768 or len(p["qas"])<3:
                continue
            c=raw[:-len(SENTINEL)]
            qs = [q for q in p["qas"][1:] if len(tok.encode(q["question"], c).ids)<=512][:2]
            if len(qs)==2:
                candidates[title]=(raw,qs)
                break
        if len(candidates)==48:
            break
    assert len(candidates)==48 and not set(candidates)&excluded
    return list(candidates.items()),len(excluded)

def digest(v):
    return hashlib.sha256(json.dumps(v,sort_keys=True).encode()).hexdigest()

def independent(e, start, end, c):
    # Enumerate by context token end, independently of candidate decoder.
    best=None
    for j,seq in enumerate(e.sequence_ids):
        if seq!=1:
            continue
        for i in range(max(0,j-29),j+1):
            if e.sequence_ids[i]!=1:
                continue
            lo,hi=e.offsets[i][0],e.offsets[j][1]
            v=c[lo:hi]
            a=lo+len(v)-len(v.lstrip());b=lo+len(v.rstrip())
            if a>=b:
                continue
            key=(float(start[i])+float(end[j]),-i,-j)
            if best is None or key>best[0]:
                best=(key,a,b)
    key,a,b=best
    return a,b,key[0]-(float(start[0])+float(end[0]))

def replay(docs, tok, sess, reverse, tracefile):
    import numpy as np
    begin=time.process_time();wall=time.perf_counter()
    outputs=[];forward_receipts=[];cpu=collections.Counter()
    for title,(raw,qs) in reversed(docs) if reverse else docs:
        c=raw[:-len(SENTINEL)]
        for q in reversed(qs) if reverse else qs:
            question=q["question"]
            for arm in ARMS:
                tick=time.process_time()
                if arm=="full":
                    windows=[(0,len(c))]
                else:
                    idx=Index(c);rank=idx.rank(idx.scores(tokens(question)))
                    windows=[idx.w[i] for i in rank[:1 if arm=="one" else 3]]
                allp=[];audits=[]
                for lo,hi in windows:
                    s=c[lo:hi];e=encode(tok,question,s)
                    feed={"input_ids":np.array([e.ids],dtype=np.int64),
                          "attention_mask":np.array([e.attention_mask],dtype=np.int64)}
                    start,end=sess.run(["start_logits","end_logits"],feed)
                    start,end=start[0],end[0]
                    a,b,i,j,score,null=span(e,start,end,s)
                    proposal=(lo+a,lo+b,score-null)
                    allp.append(proposal)
                    audits.append((e,start,end,s,proposal,lo,hi))
                a,b,m=max(allp,key=lambda x:(x[2],-x[0],-x[1]))
                cpu[arm]+=time.process_time()-tick
                for e,start,end,s,p,lo,hi in audits:
                    x,y,margin=independent(e,start,end,s)
                    assert p==(lo+x,lo+y,margin)
                    assert 0<=lo<hi<=len(c) and c[p[0]:p[1]]==s[x:y]
                    assert math.isfinite(margin)
                    forward_receipts.append((q["id"],arm,lo,hi,len(e.ids),p,
                                             digest(packed(start,end))))
                    tracefile.write(json.dumps([q["id"],arm,lo,hi,len(e.ids),
                                                p,packed(start,end)])+"\n")
                outputs.append((title,q["id"],arm,a,b,m,windows,sum(len(e.ids) for e,*_ in audits)))
    by={q["id"]:(raw,q) for _,(raw,qs) in docs for q in qs}
    counts={x:collections.Counter() for x in ARMS};labels=collections.Counter()
    for qid,(raw,q) in by.items():
        kind,g=qualifies(raw,q);labels[kind]+=1
    for title,qid,arm,a,b,m,windows,n in outputs:
        raw,q=by[qid];kind,g=qualifies(raw,q)
        exact=kind=="positive" and (a,b)==g[:2]
        hold=m<0
        r=counts[arm];r["turns"]+=1;r["tokens"]+=n;r["forwards"]+=len(windows)
        r["source_chars"]+=sum(hi-lo for lo,hi in windows)
        r["candidate_exact"]+=exact;r["hold"]+=hold
        r["correct"]+=exact and not hold
        r["wrong"]+=not exact and not hold and kind!="unsupported"
        r["no_answer_proposals"]+=kind=="no_answer" and not hold
        r["coverage"]+=kind=="positive" and any(lo<=g[0] and hi>=g[1] for lo,hi in windows)
        r["unsupported_proposals"]+=kind=="unsupported" and not hold
    return dict(counts={x:dict(v) for x,v in counts.items()},labels=dict(labels),
                digest=digest(sorted(outputs)),logit_digest=digest(sorted(forward_receipts)),
                checked=len(forward_receipts),cpu=dict(cpu),
                total_cpu=time.process_time()-begin,wall=time.perf_counter()-wall)

def main(source, model, dest):
    import onnxruntime as ort
    from tokenizers import Tokenizer
    started=datetime.datetime.now(datetime.timezone.utc).isoformat()
    tick=time.process_time();wall=time.perf_counter()
    source,model,dest=Path(source),Path(model),Path(dest)
    assert sha(source)==PIN and all(sha(model/f)==h for f,h in MODEL.items())
    tok=Tokenizer.from_file(str(model/"tokenizer.json"))
    docs,excluded=select(json.loads(source.read_text())["data"],tok)
    opts=ort.SessionOptions();opts.intra_op_num_threads=2;opts.inter_op_num_threads=1
    sess=ort.InferenceSession(str(model/"onnx/model_int8.onnx"),sess_options=opts,providers=["CPUExecutionProvider"])
    setup=dict(cpu=time.process_time()-tick,wall=time.perf_counter()-wall)
    import tempfile
    with tempfile.TemporaryFile(mode="w+") as f:
        a=replay(docs,tok,sess,False,f);b=replay(docs,tok,sess,True,f)
    def gate(r):
        full,one=r["counts"]["full"],r["counts"]["one"]
        return (full["correct"]>0 and one["correct"]>=.9*full["correct"] and
                one["wrong"]<=full["wrong"] and one["correct"]>0 and
                r["cpu"]["one"]/one["correct"]<=.75*r["cpu"]["full"]/full["correct"])
    gates=[len(docs)==48 and excluded==144,
           all(v["forwards"]==96*(1 if arm!="three" else 3) for arm,v in a["counts"].items()),
           all(v["candidate_exact"]<=v["coverage"] for v in a["counts"].values()),
           a["checked"]==b["checked"]==480,
           a["labels"].get("unsupported",0)==0 and all(v["correct"]+v["wrong"]+v["hold"]==96 for v in a["counts"].values()),
           all(a[k]==b[k] for k in ["counts","labels","digest","logit_digest"]) and max(a["wall"],b["wall"])<=180]
    out=dict(started_at=started,completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
             setup=setup,providers=sess.get_providers(),source_sha256=PIN,model_sha256=MODEL,
             model_bytes=(model/"onnx/model_int8.onnx").stat().st_size,
             peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
             docs=len(docs),excluded_titles=excluded,forward=a,reverse=b,gates=gates,
             adoption=gate(a) and gate(b))
    dest.write_text(json.dumps(out,indent=2,sort_keys=True)+"\n");print(json.dumps(out,indent=2))
if __name__=="__main__":
    main(*sys.argv[1:])
