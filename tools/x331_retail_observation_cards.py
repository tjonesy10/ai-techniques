"""Source-only order item candidate cards versus full nonpersonal item projection."""
import argparse,collections,hashlib,json,re,time
from pathlib import Path
from tools.x327_retail_scoped_read import load,digest,READ
from tools.x329_retail_identity_context import sanitize
from tools.x272_openbook_probe import run
from tools.x271_model_probe import ROOT
BACKENDS=("dory1","inkling3")
SALT="x331-retail-observation-cards-v1:"
def h(s):return hashlib.sha256(s.encode()).hexdigest()
def words(s):return set(re.findall(r"[a-z0-9]+",s.casefold()))
def textjson(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def construct(source):
    tasks,db=load(source);orders=db["orders"];users=db["users"]
    exclude={r["source"] for r in json.loads((ROOT/"runs/X329-dev-001/manifest.json").read_text())["rows"]}
    candidates=[]
    for t in tasks:
        tid=digest(t["id"])
        if tid in exclude:continue
        acts=t["evaluation_criteria"].get("actions") or []
        for i,a in enumerate(acts[:-1]):
            if a["name"] not in READ:break
            if a["name"]!="get_order_details" or acts[i+1]["name"]!="get_product_details":continue
            oid=a["arguments"]["order_id"];o=orders.get(oid)
            if not o or not 3<=len(o["items"])<=5:continue
            pids=sorted({x["product_id"] for x in o["items"]},key=digest)
            if len(pids)<3:continue
            pidmap={pid:f"P{j+1}" for j,pid in enumerate(pids)}
            iidmap={item["item_id"]:f"I{j+1}" for j,item in enumerate(o["items"])}
            raw=t["user_scenario"]["instructions"]["reason_for_call"]
            for orig,alias in sorted({**pidmap,**iidmap,oid:"ORDER_REF"}.items(),key=lambda x:-len(x[0])):
                raw=re.sub(r"(?<!\w)"+re.escape(orig)+r"(?!\w)",alias,raw)
            reason=sanitize(raw,users)
            # sanitize digits would replace P1/I1 only when standalone digits; aliases preserved.
            full=[];card=[];names=collections.defaultdict(set)
            for item in o["items"]:
                alias=pidmap[item["product_id"]];n=item["name"];opt=item["options"]
                full.append({"product":alias,"item":iidmap[item["item_id"]],"name":n,"options":opt,"price":item["price"]})
                card.append(alias+": "+n+"; "+", ".join(str(k)+"="+str(v) for k,v in sorted(opt.items())))
                names[alias].add(n)
            # No addresses, payments, user IDs, actual order IDs or tracking IDs.
            projected={"status":o["status"],"items":full,"fulfillments":[[iidmap[x] for x in f["item_ids"] if x in iidmap] for f in o["fulfillments"]]}
            q=words(reason)
            scores={pid:sum(len(q&words(" ".join([row["name"],textjson(row["options"]),row["product"],row["item"]]))) for row in full if row["product"]==pid) for pid in names}
            ranked=sorted(names,key=lambda x:(-scores[x],h(tid+x)))[:3]
            opts=ranked+["HOLD"]
            rotate=int(h(SALT+tid+str(i))[:2],16)%4;opts=opts[rotate:]+opts[:rotate]
            # Source reference is any product among contiguous annotated detail reads, evaluated separately.
            gold=set()
            for nxt in acts[i+1:]:
                if nxt["name"]!="get_product_details":break
                p=nxt["arguments"]["product_id"]
                if p in pidmap:gold.add(pidmap[p])
            covered=gold&set(ranked)
            acceptable=sorted(covered) if covered else ["HOLD"]
            case=dict(uid=digest([tid,i]),source=tid,position=i,reason=reason,full=textjson(projected),card=" | ".join(card),opts=opts,ranked=ranked,
                      scores=scores,choices={k:", ".join(sorted(v)) for k,v in names.items()},acceptable=acceptable,source_gold=sorted(gold))
            if len(prompt(case,"full").encode())>1650:continue
            candidates.append(case)
    selected=[];seen=set()
    for c in sorted(candidates,key=lambda c:h(SALT+c["uid"])):
        if c["source"] in seen:continue
        selected.append(c);seen.add(c["source"])
        if len(selected)==12:break
    assert len(selected)==12,(len(candidates),len(seen))
    return selected,len(candidates)
def prompt(c,arm):
    obs=c["full"] if arm=="full" else c["card"]
    return ("Select the most appropriate next read-only product-detail lookup from the observed mock order. "
       "If none of the listed products is appropriate, choose HOLD. Do not change any order. Customer request: "+c["reason"]+
       " Observation: "+obs+" Options: "+" ".join(x+") "+(v+" ("+c["choices"][v]+")" if v!="HOLD" else "HOLD: none listed") for x,v in zip("ABCD",c["opts"]))+" Answer:")
def needs_full(c):
    return bool(re.search(r"\b(?:price|cost|paid|tracking|shipment|fulfillments?|item id|I[1-5])\b",c["reason"],re.I))
def prepare(source,out):
    cases,n=construct(source);m=[];inp=[]
    for i,c in enumerate(cases):
        for arm in (("full","card") if i%2==0 else ("card","full")):
            p=prompt(c,arm);k=digest([c["uid"],arm])
            m.append(dict(key=k,uid=c["uid"],source=c["source"],position=c["position"],arm=arm,options=c["opts"],prompt_sha256=h(p),observation_sha256=h(c[arm]),prompt_bytes=len(p.encode()),selective_full=needs_full(c)))
            inp.append(k+"\t"+p)
    out.mkdir(parents=True,exist_ok=True)
    (out/"manifest.json").write_text(json.dumps({"eligible_positions":n,"rows":m},indent=2,sort_keys=True)+"\n")
    (out/"inputs.tsv").write_text("\n".join(inp)+"\n")
def score(source,out,audit=False):
    cases,n=construct(source);byid={c["uid"]:c for c in cases}
    m=json.loads((out/"manifest.json").read_text())["rows"];assert len(m)==24
    allrows=[];process={};summary={};gates={}
    base=[]
    start=time.process_time()
    for c in cases:
        chosen=c["ranked"][0] if c["scores"][c["ranked"][0]]>0 else "HOLD"
        base.append(chosen in c["acceptable"])
    base_cpu=time.process_time()-start
    for b in BACKENDS:
        proc=json.loads((out/(b+".receipt.json")).read_text());assert proc["exit"]==0;process[b]=proc
        lines=(out/(b+".tsv")).read_text().splitlines();assert lines[0].startswith("LOAD\t")
        raw={x.split("\t")[0]:x.split("\t")[1:] for x in lines[1:]};assert len(raw)==24
        for r in m:
            c=byid[r["uid"]];assert r["options"]==c["opts"] and r["prompt_sha256"]==h(prompt(c,r["arm"]))
            tokens,hx,letter,cpu,wall=raw[r["key"]];assert 0<int(tokens)<=512 and letter in "ABCD"
            byt=bytes.fromhex(hx);native=byt.decode(errors="replace").strip()
            allrows.append(dict(**r,backend=b,acceptable=c["acceptable"],source_gold=c["source_gold"],native=c["opts"]["ABCD".index(native)] if native in tuple("ABCD") else None,
                restricted=c["opts"]["ABCD".index(letter)],raw_sha256=hashlib.sha256(byt).hexdigest(),input_tokens=int(tokens),cpu_s=float(cpu),wall_s=float(wall)))
        arm_results={}
        for arm in ("full","card"):
            for mode in ("native","restricted"):
                rs=[r for r in allrows if r["backend"]==b and r["arm"]==arm];assert len(rs)==12
                correct=sum(r[mode] in r["acceptable"] for r in rs)
                wrong=sum(r[mode] not in (None,"HOLD") and r[mode] not in r["acceptable"] for r in rs)
                arm_results[arm+"_"+mode]=dict(correct=correct,wrong_product=wrong,invalid=sum(r[mode] is None for r in rs),hold=sum(r[mode]=="HOLD" for r in rs),input_tokens=sum(r["input_tokens"] for r in rs),cpu_s=sum(r["cpu_s"] for r in rs),cpu_per_correct=sum(r["cpu_s"] for r in rs)/correct if correct else None)
        # Counterfactual selection reuses actual paired forward costs, not new runtime.
        for mode in ("native","restricted"):
            rs=[r for r in allrows if r["backend"]==b and ((r["arm"]=="full")==r["selective_full"])];assert len(rs)==12
            correct=sum(r[mode] in r["acceptable"] for r in rs)
            arm_results["selective_"+mode]=dict(correct=correct,wrong_product=sum(r[mode] not in (None,"HOLD") and r[mode] not in r["acceptable"] for r in rs),
              invalid=sum(r[mode] is None for r in rs),hold=sum(r[mode]=="HOLD" for r in rs),input_tokens=sum(r["input_tokens"] for r in rs),
              cpu_s=sum(r["cpu_s"] for r in rs),cpu_per_correct=sum(r["cpu_s"] for r in rs)/correct if correct else None,full_reads=sum(r["selective_full"] for r in rs))
        x,y,z=arm_results["full_restricted"],arm_results["card_restricted"],arm_results["selective_restricted"]
        gates[b]={"card_correct_no_loss":y["correct"]>=x["correct"],"no_wrong_product_increase":y["wrong_product"]<=x["wrong_product"],"ten_percent_input_saving":y["input_tokens"]<=.9*x["input_tokens"],"case_cpu_no_increase":y["cpu_s"]<=x["cpu_s"],"two_more_correct_than_cheap":y["correct"]>=sum(base)+2}
        gates[b]["selective_no_quality_loss_and_ten_percent_saving"]=z["correct"]>=x["correct"] and z["wrong_product"]<=x["wrong_product"] and z["input_tokens"]<=.9*x["input_tokens"]
        summary[b]=arm_results
    report={"models":summary,"gates":gates,"processes":process,"cheap":{"correct":sum(base),"decision_cpu_s":base_cpu},"eligible_positions":n,"candidate_source_read_coverage":sum(c["acceptable"]!=["HOLD"] for c in cases)}
    if audit:
        old=[json.loads(l) for l in (out/"rows.jsonl").read_text().splitlines()]
        prev=json.loads((out/"report.json").read_text());assert old==allrows and all(prev[k]==report[k] for k in ("models","gates","processes","eligible_positions","candidate_source_read_coverage"))
        for r in allrows:
            c=byid[r["uid"]]
            assert r["acceptable"]==(sorted(set(c["opts"])&set(r["source_gold"])) or ["HOLD"])
            assert r["restricted"] in r["options"] and (r["native"] is None or r["native"] in r["options"])
        (out/"audit.json").write_text(json.dumps({"verified_readouts":len(old),"verified_choices":2*len(old)},indent=2)+"\n")
    else:
        (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
        (out/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in allrows))
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--workspace",type=Path);p.add_argument("--backend",choices=BACKENDS);p.add_argument("--prepare-only",action="store_true");p.add_argument("--score",action="store_true");p.add_argument("--audit",action="store_true");a=p.parse_args()
    if a.score or a.audit:score(a.source,a.output,a.audit)
    else:
        prepare(a.source,a.output)
        if not a.prepare_only:
            assert a.workspace and a.backend
            assert (a.output/"manifest.json").read_bytes()==(ROOT/"runs/X331-dev-001/manifest.json").read_bytes()
            raise SystemExit(run(a.workspace,a.output,a.backend))
