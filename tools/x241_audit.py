"""Independent offset/group label and receipt census; no model import."""
import collections,csv,hashlib,io,json,math,sys,zipfile
from pathlib import Path
from copy import deepcopy

KINDS={"MeasuredEntity","MeasuredProperty","Qualifier"}
def census(path):
    expected={}; anchors=set(); excluded=set()
    with zipfile.ZipFile(path) as z:
        for n in sorted(z.namelist()):
            if "/data/eval/tsv/" not in n or not n.endswith(".tsv"):continue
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
def main():
    ex,an,excluded=census(sys.argv[1]); r=json.loads(Path(sys.argv[2]).read_bytes())
    counts=verify(r,ex,an,excluded)
    result=json.loads(Path(sys.argv[3]).read_bytes())
    for name,c in counts.items():
        for k,v in c.items():assert v==result["results"][name]["all"][k]
    assert hashlib.sha256(Path(sys.argv[2]).read_bytes()).hexdigest()==result["receipt_sha256"]
    controls=[]
    for mode in range(6):
        a=deepcopy(r)
        if mode==0:a["rows"][0][3]=not a["rows"][0][3]
        if mode==1:a["rows"][0][4]=not a["rows"][0][4]
        if mode==2:a["rows"].pop()
        if mode==3:a["rows"].append(a["rows"][0])
        if mode==4:a["rows"][0][5]=1.1
        if mode==5:a["anchors"].pop()
        try:verify(a,ex,an,excluded)
        except ValueError:controls.append(mode)
    assert len(controls)==6
    print(json.dumps({"independent_pair_checks":len(ex),"anchors":len(an),"excluded":len(excluded),"counts":counts,"controls_rejected":len(controls)},indent=2,sort_keys=True))
if __name__=="__main__":main()
