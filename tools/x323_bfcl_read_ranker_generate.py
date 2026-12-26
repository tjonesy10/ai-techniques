"""Fixed top-four cue candidates, actual Dory/Inkling paired ranking."""
import argparse
import hashlib
import json
from pathlib import Path
from tools.x271_model_probe import ROOT
from tools.x272_openbook_probe import run
from tools.x322_bfcl_read_candidates import pool,rank,cue_score
from tools.x319_bfcl_filesystem_replay import digest

def h(x):return hashlib.sha256(x.encode()).hexdigest()

def render(c,opts):
    # No gold, no rank labels. Option orders reversed to expose position dependence.
    return ("Choose the candidate read-only mock filesystem action that best answers the current user request. "
            "Earlier requests are context, current directory file names are observed. Return one letter. "
            "Earlier requests: "+" | ".join(c["history"])+" Current files: "+json.dumps(c["files"],ensure_ascii=False)+
            " Current request: "+c["task"]+" Options: "+
            " ".join(a+") "+json.dumps(o,ensure_ascii=False,separators=(",",":")) for a,o in zip("ABCD",opts))+" Answer:")

def prepare(source,out):
    cases=pool(source);assert len(cases)==18
    fixed={ (r["id"],r["turn"]):r for r in map(json.loads,(ROOT/"runs/X322-heldout-001/rows.jsonl").read_text().splitlines()) }
    rows=[];inputs=[]
    for c in cases:
        b,ranked=rank(c);opts=ranked[:4]
        assert len(opts)==4
        check=fixed[c["id"],c["turn"]]
        assert [digest(o) for o in opts]==check["cue_digests"][:4]
        scores=[cue_score(o,c["task"],c["history"],c["files"]) for o in opts]
        # Selective policy uses a fixed top-two margin, not gold or model confidence.
        margin=scores[0]-scores[1]
        for order,ordered in (("forward",opts),("reverse",opts[::-1])):
            key=f"{c['id']}|{c['turn']}|{order}"
            p=render(c,ordered)
            rows.append({"key":key,"id":c["id"],"turn":c["turn"],"order":order,"candidate_digests":[digest(o) for o in ordered],
                         "margin":margin,"prompt_sha256":h(p)})
            inputs.append(key+"\t"+p)
    out.mkdir(parents=True,exist_ok=True)
    (out/"manifest.json").write_text(json.dumps(rows,indent=2,sort_keys=True)+"\n")
    (out/"inputs.tsv").write_text("\n".join(inputs)+"\n")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--workspace",type=Path);p.add_argument("--prepare-only",action="store_true");p.add_argument("--backend",choices=("dory1","inkling3"),default="dory1");a=p.parse_args()
    prepare(a.source,a.output)
    if not a.prepare_only:
        assert a.workspace
        assert (a.output/"manifest.json").read_bytes()==(ROOT/"runs/X323-dev-001/manifest.json").read_bytes()
        raise SystemExit(run(a.workspace,a.output,a.backend))
