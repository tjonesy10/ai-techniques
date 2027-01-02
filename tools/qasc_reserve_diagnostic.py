"""Retrospective diagnostic: bind to X675, no new model calls or reserve tuning."""
import collections
import json
import math
import shutil
import statistics
import sys
import tempfile
from pathlib import Path
from tools import x675_qasc_model as prior
from tools import x672_qasc_cohorts as q

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/"runs/X675-dev-001"
PINS={
 "raw-1.tsv":"159e533ea582a5b3c11bfc19a1740075dfb7bfc2b62264219f3a612f5e665228",
 "raw-2.tsv":"013aa46512a58e06bac1df58855859e5e6072117c8c9910318fa94174cdd5acf",
 "choices-1.json":"cb51437854667398a721405d7304b95a0ea9d505ebdfa431d7d3e15ca4729bf7",
 "choices-2.json":"5ce989ca9229a7669f6c25191683542eeb3e08b9875ac0013b619fe25b5d5206",
 "score.json":"f26c51a07c14e3bbe6bfc3bc09357a0bad5660ecf638145fdef9735c18c7c60f",
 "link.json":"49769bcc471924495f431bd554120d4964ae1cf1536c0b0755853747f1bb6e1e",
 "process-1.json":"d3b0bf972ba09aef28b34e98ddf0e8218da0e57202111221076b88954fe8ede7",
 "process-2.json":"5bc714afb36ab6a2478a4fbed3cee774a6e78e3a440bf29dbe022c11902bcf0e",
}
def verify_pins(source):
    for name,expected in PINS.items():
        if prior.sha(source/name)!=expected:raise ValueError("X675 identity: "+name)
def status(pred,target):
    return "hold" if pred is None else "correct" if pred==target else "wrong"
def pair_class(a,b,target):
    if a==b:return "agree_"+status(a,target)
    return "split_one_correct" if target in (a,b) else "split_both_wrong"
def paired(rows,a,b):
    c=collections.Counter(f"{status(r[a],r['target'])}->{status(r[b],r['target'])}" for r in rows)
    if sum(c.values())!=len(rows):raise ValueError("pair count")
    return dict(sorted(c.items()))
def summarize(rows):
    arms=["literal","both1","both2","none1","none2"]
    counts={k:dict(collections.Counter(status(r[k],r["target"]) for r in rows)) for k in arms}
    transitions={f"{a}:{b}":paired(rows,a,b) for a,b in (
        ("both1","both2"),("none1","none2"),("none1","both1"),("none2","both2"),("literal","both2"))}
    pair_counts={k:dict(collections.Counter(r["views"][k]["kind"] for r in rows)) for k in arms if k!="literal"}
    union=sum(r["literal"]==r["target"] or r["both2"]==r["target"] for r in rows)
    intersection=sum(r["literal"]==r["target"] and r["both2"]==r["target"] for r in rows)
    # Descriptive oracle coverage, not a deployable selector.
    view_oracle=sum(r["target"] in r["views"]["both2"]["choices"] for r in rows)
    view_stats={}
    for k in arms[1:]:
        correct=[(v["margins"][i],v["masses"][i]) for r in rows if (v:=r["views"][k]) for i in (0,1) if v["choices"][i]==r["target"]]
        wrong=[(v["margins"][i],v["masses"][i]) for r in rows if (v:=r["views"][k]) for i in (0,1) if v["choices"][i]!=r["target"]]
        view_stats[k]=dict(correct_views_by_order=[sum(r["views"][k]["choices"][i]==r["target"] for r in rows) for i in (0,1)],
            label_counts_by_order=[dict(collections.Counter(r["views"][k]["labels"][i] for r in rows)) for i in (0,1)],
            margin_median_correct_wrong=[statistics.median(x[0] for x in a) for a in (correct,wrong)],
            mass_median_correct_wrong=[statistics.median(x[1] for x in a) for a in (correct,wrong)])
    return dict(counts=counts,transitions=transitions,view_pair_counts=pair_counts,view_stats=view_stats,
        literal_or_either_two_loop_view_correct=sum(r["literal"]==r["target"] or r["target"] in r["views"]["both2"]["choices"] for r in rows),
        literal_two_loop_correct_union=union,literal_two_loop_correct_intersection=intersection,
        two_loop_any_view_correct=view_oracle,
        target_literal_match_counts=dict(collections.Counter(str(r["target"] in r["literal_matches"]) for r in rows)))
def analyze(qroot,sroot,source=SOURCE):
    verify_pins(source)
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for name in PINS:shutil.copy2(source/name,tmp/name)
        # Rebuild exact prompts, parse actual outputs and grade against original source.
        prior.grade(qroot,sroot,tmp/"prompts",tmp)
        if (tmp/"score.json").read_bytes()!=(source/"score.json").read_bytes():raise ValueError("score replay")
        views=json.loads((tmp/"prompts/views.json").read_text())
    score=json.loads((source/"score.json").read_text())
    data=q.eligible(qroot,sroot)
    decoded={}
    for d in (1,2):
        raw=(source/f"raw-{d}.tsv").read_text()
        preds=prior.parse(raw,views)
        for line in raw.splitlines()[1:]:
            k,n,h,label,c,w,*z=line.split("\t")
            scores=list(map(float,z[:8])); ordered=sorted(scores,reverse=True)
            # Logit margin and candidate probability use the full vocabulary normalizer.
            mass=math.exp(ordered[0]-float(z[8]))
            if not 0<=mass<=1.000001:raise ValueError("invalid log normalizer")
            decoded[d,k]=(preds[k],label,ordered[0]-ordered[1],mass)
    out=[]
    for r in score["rows"]:
        i=r["id"];target=r["target"]
        _,f1,f2,opts=q.canonical(data[i])
        matches=[j for j,o in enumerate(opts) if any(" "+q.norm(o)+" " in " "+q.norm(f)+" " for f in (f1,f2))]
        if r["literal"]!=(matches[0] if len(matches)==1 else None):raise ValueError("literal replay")
        v={}
        for d in (1,2):
            for c in ("both","none"):
                a,b=(decoded[d,f"{i}-{c}-{j}"] for j in (0,1))
                k=f"{c}{d}"
                if r[k]!=(a[0] if a[0]==b[0] else None):raise ValueError("merge replay")
                v[k]=dict(choices=[a[0],b[0]],labels=[a[1],b[1]],margins=[a[2],b[2]],masses=[a[3],b[3]],kind=pair_class(a[0],b[0],target))
        out.append(dict(r,views=v,literal_matches=matches))
    summary=summarize(out)
    for k,v in summary["counts"].items():
        if {s:v.get(s,0) for s in ("correct","wrong","hold")}!=score["counts"][k]:raise ValueError("count replay")
    return {"source_pins":PINS,"rows":out,"summary":summary,"new_forwards":0,"new_reserve_rows":0,"adoption":False}
if __name__=="__main__":
    result=analyze(*map(Path,sys.argv[1:3]))
    prior.write(Path(sys.argv[3]),result)
    print(json.dumps(result["summary"],indent=2,sort_keys=True))
