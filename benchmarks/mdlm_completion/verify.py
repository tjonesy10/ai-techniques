"""Separate trace reconstruction, exact token scorer, paired outcomes and negative controls."""
import argparse,copy,itertools,json,math
from pathlib import Path
import tokenizers
ARMS=("parallel4","confidence2","left1","confidence1")
MASK=50257
def audit(rows,cases,tokenizer):
    tasks={x["id"]:x for x in cases}; seen={};stats={}
    for r in rows:
        k=r["case"],r["arm"];assert k not in seen and k[0] in tasks and k[1] in ARMS
        seen[k]=r;case=tasks[k[0]]
        gold=tokenizer.encode(case["text"]).ids;pos=[len(gold)*j//5 for j in (1,2,3,4)]
        assert r["gold"]==gold and r["positions"]==pos and r["group"]==case["group"]
        pending=set(pos);current=[MASK if i in pending else v for i,v in enumerate(gold)]
        assert len(r["rounds"])=={"parallel4":1,"confidence2":2,"left1":4,"confidence1":4}[k[1]]
        elapsed=0
        for step in r["rounds"]:
            ps={p["position"]:(p["token"],p["confidence"]) for p in step["proposals"]}
            assert set(ps)==pending and len(ps)==len(step["proposals"])
            assert all(type(t)==int and 0<=t<MASK and math.isfinite(c) and 0<=c<=1 for t,c in ps.values())
            ranking=sorted(pending,key=lambda x:(-ps[x][1],x))
            want=sorted(pending) if k[1]=="parallel4" else sorted(pending)[:1] if k[1]=="left1" else ranking[:2] if k[1]=="confidence2" else ranking[:1]
            assert step["committed"]==want
            for i in want:current[i]=ps[i][0];pending.remove(i)
            assert math.isfinite(step["seconds"]) and step["seconds"]>=0
            elapsed+=step["seconds"]
        assert not pending and current==r["final"];correct=sum(current[i]==gold[i] for i in pos)
        assert r["correct_tokens"]==correct and r["exact"]==(correct==4)
        for group in (case["group"],"all"):
            s=stats.setdefault(k[1]+"|"+group,dict(cases=0,correct_tokens=0,exact=0,forwards=0,seconds=0.))
            s["cases"]+=1;s["correct_tokens"]+=correct;s["exact"]+=int(r["exact"]);s["forwards"]+=len(r["rounds"]);s["seconds"]+=elapsed
    assert set(seen)==set(itertools.product(tasks,ARMS))
    paired={}
    for arm in ARMS[1:]:
        d=[seen[(i,arm)]["correct_tokens"]-seen[(i,"parallel4")]["correct_tokens"] for i in tasks]
        paired[arm]=dict(wins=sum(x>0 for x in d),losses=sum(x<0 for x in d),ties=sum(x==0 for x in d))
    for s in stats.values():s["seconds_per_correct_token"]=s["seconds"]/s["correct_tokens"] if s["correct_tokens"] else None;s["seconds_per_exact"]=s["seconds"]/s["exact"] if s["exact"] else None
    return dict(cases=len(tasks),outcomes=len(rows),stats=stats,paired_vs_parallel=paired)
def main():
    p=argparse.ArgumentParser();p.add_argument("receipts",type=Path);p.add_argument("fixtures",type=Path);p.add_argument("tokenizer",type=Path);a=p.parse_args()
    rows=[json.loads(x) for x in a.receipts.read_text().splitlines()];cases=json.loads(a.fixtures.read_text());tok=tokenizers.Tokenizer.from_file(str(a.tokenizer));m=audit(rows,cases,tok)
    controls=0
    for change in ("missing","gold","commit","visible","score","invalid_token"):
        b=copy.deepcopy(rows)
        if change=="missing":b.pop()
        elif change=="gold":b[0]["gold"][0]=MASK
        elif change=="commit":b[0]["rounds"][0]["committed"]=[0]
        elif change=="visible":b[0]["final"][0]=MASK
        elif change=="score":b[0]["correct_tokens"]=-1
        else:b[0]["rounds"][0]["proposals"][0]["token"]=MASK
        try:audit(b,cases,tok)
        except AssertionError:controls+=1
        else:raise AssertionError(change)
    m["corruptions_rejected"]=controls;print(json.dumps(m,indent=2))
if __name__=="__main__":main()
