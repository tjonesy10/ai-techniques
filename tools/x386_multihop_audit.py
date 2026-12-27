"""Independent source-coordinate/chronology, chain and publisher-answer audit."""
import collections,json,sys,time,unicodedata,resource
from pathlib import Path
import pyarrow.parquet as pq
from x386_multihop import REL  # shared declared fact wire format, not execution

def norm(a):return " ".join(unicodedata.normalize("NFKC",a).casefold().split())
def check(packet,program,lines,latest):
    if packet is None:return True
    if not program:return False
    subject,chain=program
    if len(chain)!=len(packet["hops"]):return False
    for k,h in zip(chain,packet["hops"]):
        if h["relation"]!=k or h["subject"]!=subject:return False
        p=REL[k].format(s=subject);n=h["id"]
        if type(n)!=int or not 0<=n<len(lines):return False
        source=lines[n]
        if source!=h["fact"] or not source.startswith(p) or not source.endswith(".") or source[len(p):-1]!=h["answer"]:return False
        if any(t.startswith(p) for t in (lines[n+1:] if latest else lines[:n])):return False
        subject=h["answer"]
    return packet["answer"]==subject and len(json.dumps(packet,ensure_ascii=False,separators=(",",":")).encode())<=2048

def main(path,report,out):
    start=time.process_time();data=pq.read_table(path).to_pylist();r=json.loads(Path(report).read_text())
    seen=set(data[0]["questions"]);expected=set();excluded=[];lines={}
    for i in (1,2,3):
        ls=[x.partition(". ") for x in data[i]["context"].splitlines()[1:] if x]
        assert all(int(n)==j for j,(n,_,_) in enumerate(ls))
        lines[i]=[t for _,_,t in ls]
        for j,q in enumerate(data[i]["questions"]):
            if q in seen:excluded.append([i,j])
            else:expected.add((i,j))
        seen.update(data[i]["questions"])
    arms=("first","reverse","memo","projection");paired=collections.defaultdict(dict);counts=collections.defaultdict(collections.Counter);errors=[];verified=0;corruptions={}
    for x in r["receipts"]:
        i,j,a=x["row"],x["query"],x["arm"];p=x["packet"];program=x["program"];ls=lines[i]
        assert (i,j) in expected and a in arms and a not in paired[i,j]
        paired[i,j][a]=p;c=counts[a];c["queries"]+=1;c["compiled"]+=program is not None;c["proposed"]+=p is not None;c["bytes"]+=len(json.dumps(p,ensure_ascii=False,separators=(",",":")).encode())
        if p:
            good=norm(p["answer"]) in {norm(z) for z in data[i]["answers"][j]};c["correct"]+=good
            c["hops"]+=len(p["hops"])
            valid=check(p,program,ls,a!="first") and program[0] in data[i]["questions"][j]
            if not valid:errors.append([i,j,a])
            else:verified+=1
            if a=="memo" and valid and not corruptions and len(p["hops"])>=2:
                import copy
                h=p["hops"][0];prefix=REL[h["relation"]].format(s=h["subject"])
                earlier=next((k for k,v in enumerate(ls[:h["id"]]) if v.startswith(prefix)),None)
                if earlier is not None:
                    wrong=copy.deepcopy(p);wrong["hops"][1]["subject"]+="!"
                    badid=copy.deepcopy(p);badid["hops"][0]["id"]=-1
                    stale=copy.deepcopy(p);stale["hops"][0].update(id=earlier,fact=ls[earlier],answer=ls[earlier][len(prefix):-1])
                    corruptions={"broken_chain":not check(wrong,program,ls,True),"wrong_id":not check(badid,program,ls,True),"stale_hop":not check(stale,program,ls,True)}
    assert set(paired)==expected and all(set(v)==set(arms) for v in paired.values()) and r["excluded"]==excluded
    n=len(expected);eq=sum(v["memo"]==v["reverse"]==v["projection"] for v in paired.values())
    common=sum(v["common_cpu"] for v in r["setup"].values());cpu={a:t+common for a,t in r["cpu"].items()}
    gates={"accuracy":counts["memo"]["correct"]>=.5*n,"improvement":counts["memo"]["correct"]-counts["first"]["correct"]>=.15*n,"equivalence":eq==n,"memo_cpu":cpu["memo"]<=1.05*cpu["reverse"],"packets":not errors,"corruptions":len(corruptions)==3 and all(corruptions.values())}
    Path(out).write_text(json.dumps(dict(counts=counts,queries=n,excluded=excluded,agreements=eq,verified_packets=verified,errors=errors,corruptions=corruptions,gates=gates,cpu=cpu,common_cpu=common,setup=r["setup"],scorer_RSS_kib=r["rss_kib"],audit_RSS_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,audit_cpu_seconds=time.process_time()-start),indent=2))
if __name__=="__main__":main(*sys.argv[1:])
