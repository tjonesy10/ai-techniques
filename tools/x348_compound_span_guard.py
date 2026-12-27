"""Fixed compact proposal plus actual model candidate verification on source-disjoint QuAC."""
import argparse,collections,hashlib,json,math,re,time,resource
from pathlib import Path
from tools.x347_neural_span_transfer import MODEL,QUAC,sha,encode,span,packed,unpack
from tools.x345_span_evidence import fixture,norm,digest,TOKEN
from tools.x344_answerability_interface import run as run_llm, STOP
ROOT=Path(__file__).resolve().parents[1];SALT="x348-quac-guard-v1:"
BACKENDS=("dory1","inkling3");ARMS=("bare","proposal","wrong","reference")
def words(s):return set(norm(s).split())-STOP
def distractors(c,q,g):
    forbid=words(q)|set().union(*(words(x) for x in g))
    tt=list(TOKEN.finditer(c));pool=[]
    for i in range(0,len(tt)-2):
        a,b=tt[i].start(),tt[i+2].end();v=c[a:b]
        if len(v)>65 or not words(v) or words(v)&forbid or norm(v) in g or re.search(r"[.!?\n]",v):continue
        pool.append((a,b))
    selected=[]
    for a,b in sorted(pool,key=lambda p:digest(SALT+c[p[0]:p[1]]+str(p))):
        if all(b<=x or a>=y for x,y in selected):
            selected.append((a,b))
            if len(selected)==2:break
    return selected
def cases(src,quac,tok):
    assert sha(quac)==QUAC
    prior=json.loads((ROOT/"runs/X347-heldout-001/manifest.json").read_text())
    qt={r["title_sha"] for r in prior if r["split"]=="transfer"}
    titles={norm(p["title"].replace("_"," ")) for rows in fixture(src).values() for p in rows}
    data=json.loads(quac.read_text())["data"];titles|={norm(a["title"].replace("_"," ")) for a in data if digest(a["title"]) in qt}
    pool={True:[],False:[]}
    for a in data:
        title=norm(a["title"].replace("_"," "))
        if title in titles:continue
        for p in a["paragraphs"]:
            c=p["context"];q=p["qas"][0];aa=q["answers"]+[q["orig_answer"]]
            if not c.endswith(" CANNOTANSWER") or not all(c[x["answer_start"]:x["answer_start"]+len(x["text"])]==x["text"] for x in aa):continue
            flags={x["text"]!="CANNOTANSWER" for x in aa}
            if len(flags)!=1:continue
            c=c[:-len(" CANNOTANSWER")];answerable=flags.pop()
            g={norm(x["text"]) for x in aa} if answerable else set()
            if "" in g or (answerable and not all(x["answer_start"]+len(x["text"])<=len(c) for x in aa)):continue
            if len(tok.encode(q["question"],c).ids)>512:continue
            ds=distractors(c,q["question"],g)
            if len(ds)!=2:continue
            v=q["orig_answer"];ref=(v["answer_start"],v["answer_start"]+len(v["text"])) if answerable else ds[1]
            pool[answerable].append(dict(qid=q["id"],title=title,source=digest(c),ctx=c,question=q["question"],gold=g,wrong=ds[0],reference=ref))
    out=[];taken=set()
    for a in (False,True):
        l=[]
        for r in sorted(pool[a],key=lambda r:digest(SALT+r["qid"])):
            if r["title"] in taken:continue
            taken.add(r["title"]);l.append(r)
            if len(l)==6:break
        assert len(l)==6,(a,len(l))
        out+=l
    return out,{str(k):len(v) for k,v in pool.items()}
def source_manifest(cs,tok):
    return [dict(qid=r["qid"],title_sha=digest(r["title"]),source=r["source"],answerable=bool(r["gold"]),tokens=len(encode(tok,r["question"],r["ctx"]).ids),wrong=list(r["wrong"]),reference=list(r["reference"])) for r in cs]
def options(qid,arm):return sorted(("YES","NO"),key=lambda x:digest(SALT+qid+arm+x))
def prompt(c,arm,candidate,opts):
    v="Passage: "+" ".join(c["ctx"].split())+" Question: "+" ".join(c["question"].split())
    if arm=="bare":v="Can the question be answered using only information in the passage? "+v
    else:v="Does the proposed answer correctly answer the question using only the passage? "+v+" Proposed answer: "+" ".join(candidate.split())
    return v+" Options: "+" ".join(f"{z}) {x}" for z,x in zip("AB",opts))+" Answer:"
def make_inputs(cs,proposal):
    m=[];tsv=[]
    for i,c in enumerate(cs):
        p=proposal[c["qid"]]
        for arm in ARMS[i%4:]+ARMS[:i%4]:
            offsets=None if arm=="bare" else [p["start"],p["end"]] if arm=="proposal" else list(c[arm])
            cand="" if offsets is None else c["ctx"][offsets[0]:offsets[1]]
            opts=options(c["qid"],arm);v=prompt(c,arm,cand,opts);key=digest(SALT+c["qid"]+arm)
            m.append(dict(key=key,qid=c["qid"],source=c["source"],arm=arm,offsets=offsets,options=opts,prompt_sha256=digest(v),candidate_sha256=digest(cand)))
            tsv.append(key+"\t2\t"+v)
    assert len(m)==48
    return m,"\n".join(tsv)+"\n"
def propose(cs,tok,path):
    import numpy as np,onnxruntime as ort
    for f,h in MODEL.items():assert sha(path/f)==h
    w=time.monotonic();cpu=time.process_time();opts=ort.SessionOptions();opts.intra_op_num_threads=2;opts.inter_op_num_threads=1
    s=ort.InferenceSession(str(path/"onnx/model_int8.onnx"),sess_options=opts,providers=["CPUExecutionProvider"])
    setup=dict(wall_s=time.monotonic()-w,cpu_s=time.process_time()-cpu)
    out={}
    for c in cs:
        tick=time.process_time();e=encode(tok,c["question"],c["ctx"])
        start,end=s.run(["start_logits","end_logits"],{"input_ids":np.asarray([e.ids],dtype=np.int64),"attention_mask":np.asarray([e.attention_mask],dtype=np.int64)})
        a,b,i,j,sc,null=span(e,start[0],end[0],c["ctx"])
        out[c["qid"]]=dict(start=a,end=b,score=sc-null,cpu_s=time.process_time()-tick,logits=packed(start[0],end[0]))
    return dict(proposals=out,setup=setup,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
def audit_proposals(cs,tok,p):
    assert set(p)=={r["qid"] for r in cs}
    for c in cs:
        q=p[c["qid"]];e=encode(tok,c["question"],c["ctx"]);a,b,i,j,score,null=span(e,*unpack(q["logits"],len(e.ids)),c["ctx"])
        assert [a,b,score-null]==[q["start"],q["end"],q["score"]]
def calc(rows,proposals,cs,threshold,processes):
    cs={r["qid"]:r for r in cs};by={q:norm(cs[q]["ctx"][p["start"]:p["end"]]) in cs[q]["gold"] for q,p in proposals.items()}
    def policy(name,allow,cpu):
        releases=[q for q in by if allow(q)];correct=sum(by[q] for q in releases);wrong=len(releases)-correct
        return dict(correct=correct,wrong=wrong,released=len(releases),held=len(by)-len(releases),impossible_released=sum(not cs[q]["gold"] for q in releases),precision=correct/len(releases) if releases else None,cpu_s=cpu,cpu_per_correct=cpu/correct if correct else None)
    pc=sum(p["cpu_s"] for p in proposals.values())
    base={a:policy(a,fn,pc) for a,fn in (("always",lambda q:True),("native",lambda q:proposals[q]["score"]>=0),("calibrated",lambda q:threshold is not None and proposals[q]["score"]>=threshold))}
    models={}
    for b in BACKENDS:
        rr=[r for r in rows if r["backend"]==b];d={(r["qid"],r["arm"]):r for r in rr}
        arms={}
        for arm in ARMS:
            x=[r for r in rr if r["arm"]==arm]
            arms[arm]={mode:dict(correct=sum(r[mode]==r["gold"] for r in x),false_yes=sum(r[mode]=="YES" and r["gold"]=="NO" for r in x),false_no=sum(r[mode]=="NO" and r["gold"]=="YES" for r in x),invalid=sum(r[mode] is None for r in x),yes_correct=sum(r[mode]==r["gold"]=="YES" for r in x),no_correct=sum(r[mode]==r["gold"]=="NO" for r in x)) for mode in ("native","restricted")}
            arms[arm]["cpu_s"]=sum(r["cpu_s"] for r in x)
        policies={}
        for mode in ("native","restricted"):
            bare=lambda q:d[q,"bare"][mode]=="YES"
            verify=lambda q:d[q,"proposal"][mode]=="YES"
            passes=lambda q:threshold is not None and proposals[q]["score"]>=threshold
            policies[mode]=dict(bare=policy("bare",bare,pc+arms["bare"]["cpu_s"]),verify=policy("verify",verify,pc+arms["proposal"]["cpu_s"]),calibrated_verify=policy("calibrated_verify",lambda q:passes(q) and verify(q),pc+sum(d[q,"proposal"]["cpu_s"] for q in by if passes(q))))
        a=policies["restricted"]["verify"];bare=policies["restricted"]["bare"];cal=base["calibrated"];ref=arms["reference"]["restricted"];wrong=arms["wrong"]["restricted"]
        g=dict(low_false=a["wrong"]<=bare["wrong"]-1,correct_retention=a["correct"]>=max(1,bare["correct"]-1),wrong_control=wrong["false_yes"]<=2,reference_control=ref["yes_correct"]>=5 and ref["false_yes"]<=1,better_than_calibrated=a["correct"]>=cal["correct"] and a["wrong"]<=cal["wrong"],cost_per_correct=a["cpu_per_correct"] is not None and cal["cpu_per_correct"] is not None and a["cpu_per_correct"]<=3*cal["cpu_per_correct"])
        models[b]=dict(arms=arms,policies=policies,gates=g)
    return dict(proposal_baselines=base,models=models,processes=processes,threshold=threshold,rows=len(rows))
def score(cs,tok,out,threshold,audit=False):
    pj=json.loads((out/"proposal.json").read_text());p=pj["proposals"];audit_proposals(cs,tok,p)
    m,tsv=make_inputs(cs,p);assert m==json.loads((ROOT/"runs/X348-heldout-001/prompt-manifest.json").read_text())
    assert (out/"proposal.json").read_bytes()==(ROOT/"runs/X348-heldout-001/proposal.json").read_bytes()
    rows=[];procs={};cases_={r["qid"]:r for r in cs}
    for b in BACKENDS:
        procs[b]=json.loads((out/(b+".receipt.json")).read_text());assert procs[b]["exit"]==0
        lines=(out/(b+".tsv")).read_text().splitlines();assert len(lines)==49 and lines[0].startswith("LOAD\t")
        raw={l.split("\t")[0]:l.split("\t")[1:] for l in lines[1:]};assert len(raw)==48
        assert {k:int(v) for k,v in json.loads((out/(b+".preflight.json")).read_text())}=={k:int(v[0]) for k,v in raw.items()}
        for r in m:
            c=cases_[r["qid"]];n,hx,ch,ct,wt,z1,z2,zn=raw[r["key"]];z=list(map(float,[z1,z2,zn]));assert ch in "AB" and z["AB".index(ch)]==max(z[:2]) and all(math.isfinite(x) for x in z) and 0<int(n)<=1024
            native=bytes.fromhex(hx).decode(errors="replace").strip();a=r["offsets"];g=bool(c["gold"]) if a is None else norm(c["ctx"][a[0]:a[1]]) in c["gold"]
            rows.append(dict(**r,backend=b,gold="YES" if g else "NO",native=r["options"]["AB".index(native)] if native in ("A","B") else None,restricted=r["options"]["AB".index(ch)],tokens=int(n),cpu_s=float(ct),wall_s=float(wt),label_logits=z[:2],normalizer=z[2],native_sha=digest(native)))
    report=calc(rows,p,cs,threshold,procs);report["proposal_process"]={k:v for k,v in pj.items() if k!="proposals"}
    if audit:
        assert rows==[json.loads(l) for l in (out/"rows.jsonl").read_text().splitlines()]
        assert report==json.loads((out/"report.json").read_text())
        (out/"audit.json").write_text(json.dumps(dict(verified_llm_rows=len(rows),verified_label_logits=2*len(rows),verified_specialist_rows=len(p),verified_prompt_hashes=len(m)),indent=2)+"\n")
    else:
        (out/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows));(out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
def main():
    from tokenizers import Tokenizer
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--quac",type=Path,required=True);p.add_argument("--model",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--workspace",type=Path);p.add_argument("--prepare-only",action="store_true");p.add_argument("--propose",action="store_true");p.add_argument("--backend",choices=BACKENDS);p.add_argument("--score",action="store_true");p.add_argument("--audit",action="store_true");a=p.parse_args()
    tok=Tokenizer.from_file(str(a.model/"tokenizer.json"));assert sha(a.model/"tokenizer.json")==MODEL["tokenizer.json"]
    cs,pool=cases(a.source,a.quac,tok);m=source_manifest(cs,tok);a.output.mkdir(parents=True,exist_ok=True)
    dest=ROOT/"runs/X348-heldout-001"
    if a.prepare_only:
        (a.output/"manifest.json").write_text(json.dumps(m,indent=2)+"\n");print(pool);return
    assert m==json.loads((dest/"manifest.json").read_text())
    if a.propose:
        pj=propose(cs,tok,a.model);(a.output/"proposal.json").write_text(json.dumps(pj,indent=2)+"\n")
        m,tsv=make_inputs(cs,pj["proposals"]);(a.output/"prompt-manifest.json").write_text(json.dumps(m,indent=2)+"\n");(a.output/"inputs.tsv").write_text(tsv);return
    pj=json.loads((dest/"proposal.json").read_text());audit_proposals(cs,tok,pj["proposals"]);mm,tsv=make_inputs(cs,pj["proposals"])
    assert mm==json.loads((dest/"prompt-manifest.json").read_text())
    threshold=json.loads((ROOT/"runs/X347-heldout-001/report.json").read_text())["threshold"]
    if a.backend:
        (a.output/"inputs.tsv").write_text(tsv);raise SystemExit(run_llm(a.workspace,a.output,a.backend))
    score(cs,tok,a.output,threshold,a.audit)
if __name__=="__main__":main()
