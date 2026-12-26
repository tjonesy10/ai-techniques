"""Paired source-history vs oracle-state read-tool proposals on pinned BFCL mock tasks."""
from __future__ import annotations
import argparse
import collections
import hashlib
import inspect
import json
from pathlib import Path

from tools.x271_model_probe import ROOT
from tools.x310_bfcl_model_generate import run
from tools.x319_bfcl_filesystem_replay import (
    FlatFS, READ, Unsupported, digest, load_reference, parse_call, pinned, reference_snapshot,
)

SALT = "x320-state-conditioned-read-v1:"
CATALOG = {
    "pwd": {}, "ls": {"a": "bool=false"}, "cat": {"file_name": "str"},
    "find": {"path": "str=.", "name": "str|null=null"},
    "wc": {"file_name": "str", "mode": "str=l (l=lines,w=words,c=characters)"},
    "sort": {"file_name": "str"}, "grep": {"file_name": "str", "pattern": "str"},
    "du": {"human_readable": "bool=false"}, "tail": {"file_name": "str", "lines": "int=10"},
    "diff": {"file_name1": "str", "file_name2": "str"},
}
TYPES = {"a": bool, "human_readable": bool, "lines": int}

def h(text):
    return hashlib.sha256(text.encode()).hexdigest()

def clean(text):
    return " ".join(text.split())

def render(history, task, state=None):
    text = ("Choose exactly one read-only mock filesystem tool for the current user request. "
            "Use prior requests only for context. Where an observed state is supplied, treat it as the current state. "
            "Return JSON only: {\"name\":\"tool\",\"arguments\":{...}} or {} if no applicable tool. "
            "Do not invent a file or value. Optional arguments can be omitted. "
            "Catalog (argument names, types, defaults): " + json.dumps(CATALOG,separators=(",",":")) +
            "\nEarlier user requests: " + " | ".join(history) + "\n")
    if state is not None:
        text += "Observed prior mock state (current directory and immediate files/directories; no file contents): " + json.dumps(state,ensure_ascii=False,separators=(",",":")) + "\n"
    return text + "Current user request: " + task + "\nJSON:"

def select(source):
    cls, directory = load_reference(source)
    questions = [json.loads(x) for x in pinned(source, "base.json").splitlines()]
    answers = {x["id"]: x["ground_truth"] for x in map(json.loads,pinned(source,"base-answers.json").splitlines())}
    candidates, counts = [], collections.Counter()
    for question in questions:
        if "GorillaFileSystem" not in question["involved_classes"]:
            continue
        ident = question["id"]
        initial = question["initial_config"]["GorillaFileSystem"]
        turns = answers[ident]
        flat, reference = FlatFS(initial), cls()
        reference._load_scenario(initial)
        prefix = []
        stopped = False
        for turn, calls in enumerate(turns):
            if stopped: break
            for step, raw in enumerate(calls):
                try:
                    name, args = parse_call(raw, cls)
                    if turn > 0 and len(calls) == 1 and name in READ:
                        counts["single_later_read"] += 1
                        texts = question["question"][:turn+1]
                        if all(len(t)==1 and t[0]["role"]=="user" and isinstance(t[0]["content"],str) for t in texts):
                            usr = [clean(t[0]["content"]) for t in texts]
                            state = {"cwd": "/" + "/".join((flat.rootname,) + flat.cwd),
                                     "children": [{"name": k, "type": "directory" if flat.nodes[flat.cwd+(k,)] is None else "file"} for k in flat.children(flat.cwd)]}
                            # Current action is used only for structural selection/scoring. No name or arguments in prompts.
                            prompts = {"history":render(usr[:-1],usr[-1]), "state":render(usr[:-1],usr[-1],state)}
                            if all(len(p.encode())<=2300 for p in prompts.values()):
                                candidates.append({"id":ident,"turn":turn,"initial":initial,"prefix":list(prefix),
                                                   "name":name,"args":args,"prompts":prompts,"context_digest":digest(state),
                                                   "history_digest":digest(usr[:-1]),"task_digest":digest(usr[-1])})
                            else: counts["length_excluded"] += 1
                    flat_out = flat.operation(name,args)
                    ref_out = getattr(reference,name)(**args)
                    assert flat_out == ref_out and flat.snapshot() == reference_snapshot(reference,directory)
                    prefix.append((name,args))
                except (Unsupported,AttributeError,TypeError,SyntaxError):
                    stopped=True
                    break
    count_ids=set()
    chosen=[]
    for c in sorted(candidates,key=lambda c:h(SALT+c["id"]+":"+str(c["turn"]))):
        if c["id"] in count_ids: continue
        count_ids.add(c["id"])
        chosen.append(c)
    counts["eligible_turns"]=len(candidates)
    counts["eligible_dialogues"]=len(chosen)
    assert len(chosen)>=12
    return chosen[:12],dict(counts)

def prepare(source,output):
    cases,counts=select(source)
    rows,inputs=[],[]
    for i,c in enumerate(cases):
        for arm in (("history","state") if i%2==0 else ("state","history")):
            uid=f"{c['id']}|{c['turn']}|{arm}"
            p=c["prompts"][arm]
            rows.append({"uid":uid,"id":c["id"],"turn":c["turn"],"arm":arm,
                         "prompt_sha256":h(p),"context_digest":c["context_digest"],
                         "history_digest":c["history_digest"],"task_digest":c["task_digest"]})
            inputs.append(uid+"\t"+p.encode().hex())
    output.mkdir(parents=True,exist_ok=True)
    (output/"manifest.json").write_text(json.dumps({"counts":counts,"rows":rows},indent=2,sort_keys=True)+"\n")
    (output/"inputs.tsv").write_text("\n".join(inputs)+"\n")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--workspace",type=Path)
    p.add_argument("--prepare-only",action="store_true")
    a=p.parse_args()
    prepare(a.source,a.output)
    if not a.prepare_only:
        assert a.workspace
        assert (a.output/"manifest.json").read_bytes()==(ROOT/"runs/X320-heldout-001/manifest.json").read_bytes()
        raise SystemExit(run(a.workspace,a.output,"dory1"))

if __name__=="__main__": main()
