"""Independent offset/group label and receipt census; no model import."""
import collections,csv,hashlib,io,json,math,sys,zipfile
from pathlib import Path
from copy import deepcopy

KINDS={"MeasuredEntity","MeasuredProperty","Qualifier"}
def census(path):
    expected={}; anchors=set(); excluded=set()
    with zipfile.ZipFile(path) as z:
        for n in sorted(z.namelist()):
            if "/data/trial/tsv/" not in n or not n.endswith(".tsv"):continue
            doc=Path(n).stem
            text=z.read(n.replace("/tsv/","/text/")[:-4]+".txt").decode("utf-8-sig")
            group=collections.defaultdict(list); invalid=False
            for r in csv.DictReader(io.StringIO(z.read(n).decode("utf-8-sig")),delimiter="\t"):
                a,b=int(r["startOffset"]),int(r["endOffset"])
                if not (0<=a<b<=len(text)) or text[a:b]!=r["text"] or r["annotType"] not in KINDS|{"Quantity"}:invalid=True
                group[r["annotSet"]].append((r["annotType"],a,b))
            quantity_groups=collections.defaultdict(set); candidate_groups=collections.defaultdict(set)
            for gid, spans in group.items():
                qs=[s for s in spans if s[0]=="Quantity"]
                if len(qs)!=1:invalid=True;break
                quantity_groups[qs[0]].add(gid)
                for s in spans:
                    if s[0] in KINDS:candidate_groups[s].add(gid)
            if invalid:excluded.add(doc);continue
            for q, gids in quantity_groups.items():
                anchors.add((doc,*q))
                for c,cg in candidate_groups.items():
                    same=[p for p in candidate_groups if p[0]==c[0]]
                    def key(p):
                        if p[2]<=q[1]:d=q[1]-p[2]
                        elif p[1]>=q[2]:d=p[1]-q[2]
                        else:d=0
                        return d,p[1],p[2]
                    expected[(doc,q,c)]=(bool(gids&cg),c==min(same,key=key))
    return expected,anchors,excluded
def verify(receipts, expected, anchors, excluded):
    if set(map(tuple,receipts["anchors"]))!=anchors or len(receipts["anchors"])!=len(anchors):raise ValueError("anchors")
    if set(receipts["excluded"])!=excluded:raise ValueError("exclusions")
    seen=set();counts={p:collections.Counter() for p in ("all","nearest","logistic_05","logistic_09")}
    for doc,q,c,g,n,p in receipts["rows"]:
        k=(doc,tuple(q),tuple(c))
        if k in seen or expected.get(k)!=(g,n):raise ValueError("pair label or duplicate")
        if type(g)!=bool or type(n)!=bool or not math.isfinite(p) or not 0<=p<=1:raise ValueError("value")
        seen.add(k)
        for name,pred in zip(counts,(True,n,p>=.5,p>=.9)):
            counts[name]["tp"]+=int(g and pred);counts[name]["wrong"]+=int(not g and pred);counts[name]["missed"]+=int(g and not pred)
    if seen!=set(expected):raise ValueError("census")
    return {k:dict(v) for k,v in counts.items()}
def evaluate(r, expected, anchors,excluded):
    # Existing independent census validates flags, complete candidate inventory and offsets.
    counts=verify(r,expected,anchors,excluded)
    thresholds=(r["pair_threshold"],r["set_threshold"])
    grid={x/100 for x in range(50,100,5)}|{.99,2.}
    if not set(thresholds)<=grid:raise ValueError("invalid threshold")
    pair=collections.Counter()
    by=collections.defaultdict(list)
    for d,q,c,g,n,p in r["rows"]:
        pair["tp"]+=int(g and p>=thresholds[0])
        pair["wrong"]+=int(not g and p>=thresholds[0])
        pair["missed"]+=int(g and p<thresholds[0])
        by[(d,*q)].append((g,p))
    scores={}
    for label,t in (("fixed_05",.5),("fixed_09",.9),("calibrated",thresholds[1])):
        cc=collections.Counter()
        for a in anchors:
            pairs=by[a]
            accept=all(max(p,1-p)>=t for g,p in pairs) if pairs else t<=1
            correct=all(g==(p>=.5) for g,p in pairs)
            cc["accepted"]+=int(accept);cc["correct"]+=int(accept and correct);cc["wrong"]+=int(accept and not correct);cc["abstained"]+=int(not accept)
        scores[label]=dict(cc)
    return dict(pair),scores
def main():
    expected,anchors,ex=census(sys.argv[1]);r=json.loads(Path(sys.argv[2]).read_bytes());summary=json.loads(Path(sys.argv[3]).read_bytes())
    pair,sets=evaluate(r,expected,anchors,ex)
    for k,v in pair.items():assert summary["pairs"]["calibrated"][k]==v
    for n,s in sets.items():
        for k,v in s.items():assert summary["sets"][n][k]==v
    assert hashlib.sha256(Path(sys.argv[2]).read_bytes()).hexdigest()==summary["receipt_sha256"]
    trial={a[0].rsplit("-",1)[0] for a in anchors}
    assert not (set(r["fit_articles"])&set(r["cal_articles"]) or trial&(set(r["fit_articles"])|set(r["cal_articles"])))
    controls=0
    for mode in range(6):
        a=deepcopy(r)
        if mode==0:a["rows"][0][3]=not a["rows"][0][3]
        if mode==1:a["rows"][0][4]=not a["rows"][0][4]
        if mode==2:a["rows"].pop()
        if mode==3:a["rows"].append(a["rows"][0])
        if mode==4:a["rows"][0][5]=1.1
        if mode==5:a["set_threshold"]=.25
        try:evaluate(a,expected,anchors,ex)
        except ValueError:controls+=1
    assert controls==6
    print(json.dumps({"pairs":len(expected),"anchors":len(anchors),"pair_counts":pair,"set_counts":sets,"controls_rejected":controls},indent=2,sort_keys=True))
if __name__=="__main__":main()
