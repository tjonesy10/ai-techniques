import argparse
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from src.claim_gate import MODES,initialize,issue,revise,propose,release,visible
from src.checked_normalization import sha
from benchmarks.claim_gate.fixtures import BASE,CASES


def run_case(path,base,case,mode):
    source,label=base
    initialize(path,source)
    issue(path,"issued")
    packet=propose(source)
    job="issued"
    if case=="irrelevant_note":revise(path,note="another dossier changed")
    elif case=="invented_same_label":
        target=source.replace(" $query$", ". Hazel is purple $query$")
        packet=propose(target)
        # Trusting this self-reported source hash still must fail replay.
        packet["normalization"]["source_sha"]=sha(source)
    elif case=="wrong_label":packet["label"]="false" if label!="false" else "true"
    elif case=="wrong_proof":
        packet["proofs"]["query"]=deepcopy(packet["proofs"]["not_query"])
    elif case=="source_change":revise(path,source=source.replace(" $query$", ". Hazel is purple $query$"))
    elif case=="same_value_revision":revise(path,source=source)
    elif case=="aba":
        revise(path,source="Lena is red $query$ Lena is red.")
        revise(path,source=source)
    elif case=="cancel":revise(path,active=False)
    elif case=="renew":
        revise(path,active=False);revise(path,active=True)
    elif case=="pipeline":revise(path,pipeline=True)
    elif case=="unsupported_current":revise(path,source=source.replace(" $query$ ", " $query$ Probably, "))
    elif case=="reissued":
        revise(path,active=False);revise(path,active=True);issue(path,"renewed");job="renewed"
    elif case=="unknown_job":job="not-issued"
    outcome=release(path,mode,job,"op",packet)
    with sqlite3.connect(path) as c:rows=c.execute("SELECT count(*) FROM releases").fetchone()[0]
    return {"case":case,"mode":mode,"label":label,"candidate_label":packet["label"],
            "outcome":outcome,"effect_count":rows,"visible":visible(path)}


def main(out):
    started=datetime.now(timezone.utc).isoformat()
    rows=[];crashes=[]
    with tempfile.TemporaryDirectory() as d:
        for i,base in enumerate(BASE):
            for case in CASES:
                for mode in MODES:
                    row=run_case(f"{d}/{i}-{case}-{mode}.db",base,case,mode)
                    rows.append({"base":i,**row})
            for when,code in (("before",41),("after",42)):
                path=f"{d}/{i}-{when}.db"
                initialize(path,base[0]);issue(path,"issued");packet=propose(base[0])
                p=subprocess.run([sys.executable,__file__,"--child",path,when],capture_output=True,text=True,timeout=10)
                assert p.returncode==code,p.stderr
                revise(path,active=False)
                retry=release(path,"issued_checked","issued","op",packet)
                mutated=deepcopy(packet);mutated["label"]="other"
                collision=release(path,"issued_checked","issued","op",mutated)
                with sqlite3.connect(path) as c:count=c.execute("SELECT count(*) FROM releases").fetchone()[0]
                crashes.append({"base":i,"when":when,"exit":p.returncode,"retry":retry,"mutated_retry":collision,"effects":count,"visible":visible(path)})
    out.mkdir(parents=True,exist_ok=True)
    (out/"outcomes.json").write_text(json.dumps({"rows":rows,"crashes":crashes,"started_at":started,"completed_at":datetime.now(timezone.utc).isoformat()},indent=2)+"\n")
    print(len(rows),len(crashes))


if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--child":
        path,when=sys.argv[2:]
        with sqlite3.connect(path) as c:source=c.execute("SELECT source FROM state").fetchone()[0]
        release(path,"issued_checked","issued","op",propose(source),crash=when)
        sys.exit(1)
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);main(p.parse_args().out)
