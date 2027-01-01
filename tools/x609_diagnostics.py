"""Preregistered synthetic check-order comparison. Never release or merge."""
import argparse
import hashlib
import json
import resource
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "fb5c6ad442e09352f82112a609c56dd173cf2d09"
FIXTURES = (
    ("clean", None), ("doc", None), ("regenerated", None),
    ("findings", "findings"), ("frontier", "frontier"),
    ("site", "site"), ("markdown", "markdown"),
    ("corpus", "corpus"), ("unit", "unit"),
)
COMMANDS = {
    "corpus": ("tools/validate_corpus.py",),
    "resources": ("tools/validate_resources.py",),
    "preregistrations": ("tools/validate_prereg.py",),
    "findings": ("tools/build_findings.py", "--check"),
    "frontier": ("tools/build_frontier.py", "--check"),
    "site": ("tools/build_site.py", "--check"),
    "markdown": ("tools/check_markdown_links.py",),
    "unit": ("-m", "unittest", "discover", "-s", "tests", "-p", "test_profile_verification.py"),
}
BASELINE = tuple(COMMANDS)
CANDIDATE = ("findings", "frontier", "site", "corpus", "resources", "preregistrations", "markdown", "unit")


def cpu():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime + r.ru_stime


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(root, name, argv):
    start, c = time.monotonic(), cpu()
    try:
        p = subprocess.run([sys.executable,*argv], cwd=root, capture_output=True, timeout=20)
        status = "passed" if p.returncode == 0 else "failed"
        code = p.returncode
    except subprocess.TimeoutExpired:
        status, code = "timeout", None
    return {"check": name, "status": status, "code": code,
            "wall_s": time.monotonic()-start, "cpu_s": cpu()-c}


def diagnostic(root, order):
    rows=[]
    for i,label in enumerate(order):
        row=run(root,label,COMMANDS[label])
        rows.append(row)
        if row["status"] != "passed":
            rows.extend({"check": x,"status": "not_run","code": None,
                         "wall_s": None,"cpu_s":None} for x in order[i+1:])
            break
    return rows


def fixture(root, name):
    paths = {
        "doc": "docs/agent-verification-loop.md",
        "findings": "docs/findings.md",
        "frontier": "site/frontier/x99-retrieval-query-latency.svg",
        "site": "site/index.html",
        "markdown": "docs/agent-verification-loop.md",
        "corpus": "data/experiments.jsonl",
        "unit": "tests/test_profile_verification.py",
    }
    if name=="clean":
        return {}
    if name=="regenerated":
        p=root/"data/experiments.jsonl"
        rows=[json.loads(line) for line in p.read_text().splitlines()]
        next(row for row in rows if row["id"]=="X608")["title"] += " (local diagnostic fixture)"
        p.write_text("\n".join(json.dumps(row,ensure_ascii=False) for row in rows)+"\n")
        for script in ("tools/build_findings.py","tools/build_site.py"):
            result=run(root,script,(script,))
            if result["status"]!="passed":
                raise RuntimeError("fixture generation failed")
        return {str(p.relative_to(root)):sha(p) for p in (
            root/"data/experiments.jsonl",root/"docs/findings.md",root/"site/index.html",
            root/"site/experiments.html",root/"site/findings.html",root/"site/experiments/X608.html")}
    p=root/paths[name]
    additions = {
        "doc":"\n\nLocal harmless fixture note.\n",
        "findings":"\n<!-- diagnostic fixture -->\n",
        "frontier":"\n<!-- diagnostic fixture -->\n",
        "site":"\n<!-- diagnostic fixture -->\n",
        "markdown":"\n[Missing document](nonexistent-x609-fixture.md)\n",
        "corpus":"\n{not valid JSON}\n",
        "unit":"\n\nclass DeliberateFailure(unittest.TestCase):\n    def test_deliberate_failure(self):\n        self.fail('synthetic fixture')\n",
    }
    with p.open("a") as f:
        f.write(additions[name])
    return {paths[name]:sha(p)}


def total(rows,key):
    return sum(row[key] or 0 for row in rows)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    started=datetime.now(timezone.utc).isoformat()
    wall0,cpu0=time.monotonic(),cpu()
    output={"base":BASE,"started_at":started,"python":sys.version.split()[0],"fixtures":[],"merge_authority":False}
    # Archive each fixture from the exact base, not the evolving preregistration.
    with tempfile.TemporaryDirectory() as tmp:
        archive=Path(tmp)/"snapshot.tar"
        with archive.open("wb") as f:
            subprocess.run(["git","archive",BASE],cwd=ROOT,stdout=f,check=True)
        for name,expected in FIXTURES:
            if time.monotonic()-wall0>360 or cpu()-cpu0>180:
                output["stop"]="budget"
                break
            with tempfile.TemporaryDirectory(dir=tmp) as d:
                root=Path(d)
                setup0,sc0=time.monotonic(),cpu()
                subprocess.run(["tar","-xf",str(archive),"-C",d],check=True)
                hashes=fixture(root,name)
                prepared={"name":name,"expected":expected,"changed_hashes":hashes,
                          "setup_wall_s":time.monotonic()-setup0,"setup_cpu_s":cpu()-sc0}
                oracle=[run(root,label,COMMANDS[label]) for label in BASELINE]
                all_pass=all(x["status"]=="passed" for x in oracle)
                intended=expected is None and all_pass or expected is not None and any(
                    x["check"]==expected and x["status"]=="failed" for x in oracle)
                prepared.update(oracle=oracle,oracle_valid=intended,pairs=[])
                if not intended:
                    output["fixtures"].append(prepared)
                    output["stop"]="fixture oracle"
                    break
                for i in range(2):
                    pair={"repeat":i}
                    for arm in (("baseline","candidate") if i==0 else ("candidate","baseline")):
                        pair[arm]=diagnostic(root, BASELINE if arm=="baseline" else CANDIDATE)
                    prepared["pairs"].append(pair)
                output["fixtures"].append(prepared)
    positives=[];negatives=[];stale=[];diagnoses=[];skips=[]
    for f in output["fixtures"]:
        for pair in f["pairs"]:
            for name in ("baseline","candidate"):
                rows=pair[name]
                first=next((r for r in rows if r["status"]!="passed"),None)
                correct=first is None if f["expected"] is None else first is not None and first["status"]=="failed" and first["check"]==f["expected"]
                diagnoses.append(correct)
                skips.append(first is None or all(r["status"]=="not_run" for r in rows[rows.index(first)+1:]))
            t=[total(pair[arm],"wall_s") for arm in ("baseline","candidate")]
            if f["expected"] is None:
                positives.append((t, pair))
            else:
                negatives.append((t,pair))
                if f["name"] in ("findings","frontier","site"):
                    stale.append((t,pair))
    def med(group):
        return [statistics.median(x[0][i] for x in group) for i in range(2)] if group else [None,None]
    complete=len(output["fixtures"])==len(FIXTURES) and not output.get("stop")
    pm,nm,sm=map(med,(positives,negatives,stale))
    gates=[complete and all(all(r["status"]=="passed" for r in pair[a]) for _,pair in positives for a in ("baseline","candidate")),
           complete and all(any(r["status"]=="failed" for r in pair[a]) for _,pair in negatives for a in ("baseline","candidate")),
           complete and all(diagnoses), complete and all(skips),
           complete and sm[1]<=.8*sm[0], complete and pm[1]<=1.1*pm[0]]
    output.update(gates=gates, positives_median=pm, negatives_median=nm, stale_median=sm,
                  first_diagnoses_correct=sum(diagnoses),first_diagnoses_total=len(diagnoses),
                  wall_s=time.monotonic()-wall0,cpu_s=cpu()-cpu0,
                  completed_at=datetime.now(timezone.utc).isoformat(),verdict="ADOPT_DIAGNOSTIC_ONLY" if all(gates) else "HOLD")
    args.out.write_text(json.dumps(output,indent=2)+"\n")

if __name__=="__main__":
    main()
