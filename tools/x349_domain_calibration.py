"""Domain-separated, history-aware compact QA with independent confidence gate."""
import argparse,collections,hashlib,json,math,resource,time
from pathlib import Path
from tools.x347_neural_span_transfer import MODEL,sha,encode,score_row,packed,unpack
from tools.x345_span_evidence import norm,digest,cut,metrics
ROOT=Path(__file__).resolve().parents[1]
SALT="x349-faq-calibration-v1:"
DOMAINS={"cooking":"0faab8bd98f75ea236c255c2cde08ecfc59722d6330cfa53434fe1382d60692d","movies":"ea45f0846b52339dce8d95171ece629bd7af43d88385dbcce9ecdf0ea1206af9","travel":"4f0d80e6a3ecf9e9177223c9bdb8f566ce7117c38c6ed0128aa5e621ba4bb9de"}
ARMS=("current","history");SPLITS={"fit":32,"cert":32,"held":48};SENTINEL="sorry. i cannot find the answer based on the context."
def case_manifest(cs,tok):
    return [dict(domain=r["domain"],split=r["split"],qid=r["qid"],source=r["source"],title=digest(r["title"]),answerable=bool(r["gold"]),current_tokens=len(encode(tok,r["question"],r["ctx"]).ids),history_tokens=len(encode(tok,r["history"],r["ctx"]).ids),prior_gold=r["prior_gold"]) for r in cs]
def cases(src,tok):
    pools={};all_cs=[];seen=set();title_seen=set()
    for domain,hash_ in DOMAINS.items():
        path=src/(domain+".json");assert sha(path)==hash_
        groups=collections.defaultdict(lambda:{True:[],False:[]})
        for ix,r in enumerate(json.loads(path.read_text())):
            if len(r["ctxs"])!=1 or len(r["messages"])<3 or r["messages"][-1]["role"]!="user":continue
            c=r["ctxs"][0]["text"];title=norm(r["ctxs"][0]["title"]);q=r["messages"][-1]["content"];aa=r["answers"]
            flags={x.strip().lower()!=SENTINEL for x in aa}
            if len(flags)!=1:continue
            answerable=flags.pop()
            if answerable and not any(x in c for x in aa):continue
            gold={norm(x) for x in aa} if answerable else set()
            if "" in gold:continue
            history=" ".join(x["role"]+": "+x["content"] for x in r["messages"])
            if len(tok.encode(history,c).ids)>512 or len(tok.encode(q,c).ids)>512:continue
            key=digest(c)
            if key in seen or title in title_seen:continue
            prior=" ".join(x["content"] for x in r["messages"][:-1] if x["role"]=="assistant")
            pr=" "+norm(prior)+" "
            prior_gold=any(" "+x+" " in pr for x in gold)
            groups[key][answerable].append(dict(domain=domain,qid=f"{domain}:{ix}",source=key,title=title,ctx=c,question=q,history=history,gold=gold,prior_gold=prior_gold))
        pairs=[]
        for key,by in groups.items():
            if not all(by.values()):continue
            rows=[min(by[b],key=lambda x:digest(SALT+x["qid"])) for b in (True,False)]
            assert rows[0]["title"]==rows[1]["title"]
            pairs.append((key,rows))
        pools[domain]=len(pairs)
        chosen=[]
        for key,rows in sorted(pairs,key=lambda x:digest(SALT+x[0])):
            title=rows[0]["title"]
            if title in title_seen:continue
            seen.add(key);title_seen.add(title);chosen.append(rows)
            if len(chosen)==sum(SPLITS.values()):break
        assert len(chosen)==sum(SPLITS.values()),(domain,len(chosen))
        off=0
        for split,n in SPLITS.items():
            for pair in chosen[off:off+n]:
                all_cs.extend(dict(r,split=split) for r in pair)
            off+=n
    assert len(all_cs)==672 and len({r["qid"] for r in all_cs})==672 and len(seen)==336
    return all_cs,pools
def logit_row(c,arm,tok,start,end):
    d=dict(c,question=c["history"] if arm=="history" else c["question"])
    r=score_row(d,tok,start,end);r.update(domain=c["domain"],arm=arm,prior_gold=c["prior_gold"])
    return r
def cert_bound(success,n,alpha=.05/6):
    """One-sided exact binomial lower bound; solve binomial survival=p(alpha)."""
    assert 0<=success<=n
    if success==0:return 0.
    lo,hi=0.,1.
    for _ in range(60):
        p=(lo+hi)/2
        survival=sum(math.comb(n,j)*p**j*(1-p)**(n-j) for j in range(success,n+1))
        if survival>=alpha:hi=p
        else:lo=p
    return lo
def group_stats(rows,t):
    groups=collections.defaultdict(list)
    for r in rows:
        if t is not None and r["score"]>=t:groups[r["source"]].append(r)
    clean=sum(all(r["exact"] for r in part) for part in groups.values())
    return dict(clean_groups=clean,released_groups=len(groups),clean_fraction=clean/len(groups) if groups else None)
def summary(rows,squad):
    reports={};thresholds={}
    for domain in DOMAINS:
        for arm in ARMS:
            by=[r for r in rows if r["domain"]==domain and r["arm"]==arm]
            fit=[r for r in by if r["split"]=="fit"];cert=[r for r in by if r["split"]=="cert"]
            t=cut(fit);m=metrics(cert,t);groups=group_stats(cert,t);bound=cert_bound(groups["clean_groups"],groups["released_groups"])
            thresholds[domain,arm]=dict(empirical=t,certified=t if bound>=.8 and m["correct"]>=12 else None,cert_stats=m,cert_groups=groups,group_clean_lower_bound=bound,fit_stats=metrics(fit,t))
    for domain in DOMAINS:
        reports[domain]={}
        for arm in ARMS:
            h=[r for r in rows if r["domain"]==domain and r["arm"]==arm and r["split"]=="held"];t=thresholds[domain,arm]
            ts={"always":-float("inf"),"native":0.,"squad":squad,"cooking":thresholds["cooking",arm]["empirical"],"local":t["empirical"],"certified":t["certified"]}
            out={}
            for name,th in ts.items():
                m=metrics(h,th);released=[r for r in h if th is not None and r["score"]>=th]
                ans=[r for r in h if r["answerable"]]
                m.update(group_stats(h,th));m.update(accepted_f1=sum(r["f1"] for r in released)/len(released) if released else None,correct_with_prior=sum(r["exact"] and r["prior_gold"] for r in released),correct_without_prior=sum(r["exact"] and not r["prior_gold"] for r in released),threshold=th if name!="always" else "always")
                out[name]=m
            reports[domain][arm]=dict(held=out,thresholds=t,answerable_f1=sum(r["f1"] for r in h if r["answerable"])/48,answerable_prior_gold=sum(r["prior_gold"] for r in h))
    def agg(arm,policy):
        ms=[reports[d][arm]["held"][policy] for d in DOMAINS];c=sum(m["correct"] for m in ms);w=sum(m["wrong"] for m in ms)
        return dict(correct=c,wrong=w,impossible_released=sum(m["impossible_accepted"] for m in ms),held=sum(m["hold"] for m in ms),precision=c/(c+w) if c+w else None)
    aggregates={a:{p:agg(a,p) for p in ("always","native","squad","cooking","local","certified")} for a in ARMS}
    h=aggregates["history"];c=aggregates["current"];local=h["local"];cert=h["certified"]
    gates=dict(history_exact_gain=h["always"]["correct"]>=c["always"]["correct"]+10,history_no_domain_regression=all(reports[d]["history"]["held"]["always"]["correct"]>=reports[d]["current"]["held"]["always"]["correct"] for d in DOMAINS),local_gain=local["correct"]>=h["squad"]["correct"] and local["wrong"]<=h["squad"]["wrong"]-5,local_precision=local["precision"] is not None and local["precision"]>=.8,certificate_precision=cert["precision"] is not None and cert["precision"]>=.8,certificate_coverage=cert["correct"]>=24,certificate_impossible=cert["impossible_released"]<=3)
    return dict(domains=reports,aggregates=aggregates,gates=gates)
def audit(cs,tok,rows,report,threshold):
    by={r["qid"]:r for r in cs};assert len(rows)==2*len(by) and len({(r["qid"],r["arm"]) for r in rows})==len(rows)
    for r in rows:
        c=by[r["qid"]];e=encode(tok,c["history"] if r["arm"]=="history" else c["question"],c["ctx"])
        s,z=unpack(r["logits"],len(e.ids));d=logit_row(c,r["arm"],tok,s,z)
        assert all(r[k]==v for k,v in d.items()),r["qid"]
    assert all(report[k]==v for k,v in summary(rows,threshold).items())
    return dict(verified_rows=len(rows),verified_logits=sum(2*r["tokens"] for r in rows),verified_cases=len(by),verified_independent_certification_fits=6)
def main():
    from tokenizers import Tokenizer
    import numpy as np
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--model",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--prepare-only",action="store_true");p.add_argument("--audit",action="store_true");a=p.parse_args()
    for f,h in MODEL.items():assert sha(a.model/f)==h
    tok=Tokenizer.from_file(str(a.model/"tokenizer.json"));cs,pools=cases(a.source,tok);m=case_manifest(cs,tok);a.output.mkdir(parents=True,exist_ok=True)
    if a.prepare_only:(a.output/"manifest.json").write_text(json.dumps(m,indent=2)+"\n");print(pools);return
    assert m==json.loads((ROOT/"runs/X349-heldout-001/manifest.json").read_text())
    threshold=json.loads((ROOT/"runs/X347-heldout-001/report.json").read_text())["threshold"]
    if a.audit:
        rows=[json.loads(l) for l in (a.output/"rows.jsonl").read_text().splitlines()];r=json.loads((a.output/"report.json").read_text())
        v=audit(cs,tok,rows,r,threshold);(a.output/"audit.json").write_text(json.dumps(v,indent=2)+"\n");print(v);return
    import onnxruntime as ort
    opts=ort.SessionOptions();opts.intra_op_num_threads=2;opts.inter_op_num_threads=1
    w=time.monotonic();cpu=time.process_time();sess=ort.InferenceSession(str(a.model/"onnx/model_int8.onnx"),sess_options=opts,providers=["CPUExecutionProvider"])
    setup=dict(wall_s=time.monotonic()-w,cpu_s=time.process_time()-cpu)
    rows=[];wall=time.monotonic()
    for i,c in enumerate(cs):
        for arm in ARMS[i%2:]+ARMS[:i%2]:
            tick=time.process_time();e=encode(tok,c["history"] if arm=="history" else c["question"],c["ctx"])
            inf=time.process_time();start,end=sess.run(["start_logits","end_logits"],{"input_ids":np.asarray([e.ids],dtype=np.int64),"attention_mask":np.asarray([e.attention_mask],dtype=np.int64)});infer=time.process_time()-inf
            r=logit_row(c,arm,tok,start[0],end[0]);r.update(infer_cpu_s=infer,stage_cpu_s=time.process_time()-tick,logits=packed(start[0],end[0]));rows.append(r)
        if (i+1)%32==0:print(f"{i+1}/{len(cs)} cases",flush=True)
    report={**summary(rows,threshold),"setup":setup,"wall_s":time.monotonic()-wall,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"candidate_pools":pools,"model_bytes":(a.model/"onnx/model_int8.onnx").stat().st_size,"timings":{a:{k:sum(r[k] for r in rows if r["arm"]==a) for k in ("infer_cpu_s","stage_cpu_s")} for a in ARMS}}
    audit(cs,tok,rows,report,threshold)
    (a.output/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows));(a.output/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
