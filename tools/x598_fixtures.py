"""Preregistered cohorts: no model or external source access."""
from itertools import combinations
import json
from pathlib import Path

def make(edges,x="X",y="Y",latent=(),extra=()):
    nodes=sorted({x,y,*extra,*latent,*[n for e in edges for n in e]})
    return dict(nodes=nodes,edges=[list(e) for e in edges],observed=sorted(set(nodes)-set(latent)),treatment=x,outcome=y)

def exhaustive():
    nodes=list("ABCDE")
    possible=list(combinations(nodes,2))
    for mask in range(1<<len(possible)):
        edges=[list(e) for i,e in enumerate(possible) if (mask>>i)&1]
        for x,y in (("B","E"),("D","B"),("A","E"),("C","D")):
            rest=[n for n in nodes if n not in (x,y)]
            for o in range(8):
                yield dict(nodes=nodes,edges=edges,observed=sorted({x,y}|{n for i,n in enumerate(rest) if (o>>i)&1}),treatment=x,outcome=y)

# Fixed explicit expected all-set collections; min/inclusion computed separately by oracle.
EXAMPLES={
    "observed_confounder":(make([("C","X"),("C","Y"),("X","Y")]),[["C"]]),
    "latent_confounder":(make([("U","X"),("U","Y"),("X","Y")],latent=("U",)),[]),
    "collider_descendant":(make([("A","X"),("A","C"),("B","C"),("B","Y"),("C","D")]),[[],["A"],["B"],["A","B"],["A","C"],["A","D"],["B","C"],["B","D"],["A","B","C"],["A","B","D"],["A","C","D"],["B","C","D"],["A","B","C","D"]]),
    "mediator":(make([("X","M"),("M","Y")]),[[]]),
    "proxy":(make([("U","X"),("U","Y"),("U","P"),("X","Y")],latent=("U",)),[]),
    "instrument":(make([("I","X"),("U","X"),("U","Y"),("X","Y")],latent=("U",)),[]),
    "frontdoor":(make([("U","X"),("U","Y"),("X","M"),("M","Y")],latent=("U",)),[]),
    "disconnected":(make([],extra=("Z",)),[[],["Z"]]),
    "irrelevant":(make([("C","X"),("C","Y")],extra=("Z",)),[["C"],["C","Z"]]),
}
def prior_cases():
    root=Path(__file__).resolve().parents[1]
    old=json.loads((root/"runs/X596-dev-001/typed.json").read_text())["rows"]
    refs={r["scene_id"]:r for r in json.loads((root/"runs/X597-dev-001/references.json").read_text())["references"]}
    unobserved={"scene_000867":{"Baseline Hyperandrogenism Severity Score"},"scene_000114":{"Underlying Community Distrust in Police"}}
    for r in old:
        x,y=r["query"] or sorted(r["nodes"])[:2]
        case=dict(nodes=r["nodes"],edges=[[e["source"],e["target"]] for e in r["edges"]],
                  observed=sorted(set(r["nodes"])-unobserved.get(r["scene_id"],set())),treatment=x,outcome=y)
        yield r["scene_id"],case,refs[r["scene_id"]],r["operational"],r["query"] is not None
