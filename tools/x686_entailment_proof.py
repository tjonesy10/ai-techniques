"""Strict DOT reference contract and separate nested-tree edge replay."""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from tools.x682_entailment_source import PINS, pairs
from tools.x685_entailment_freeze import sha
from tools.x671_qasc_source import digest

LEAF = re.compile(r"sent[0-9]+")
INT = re.compile(r"int[0-9]+")
ROSTER = "e028981d101cb39441facf3b05f7c696b4813cd67c392ea387a073b57b7c7f72"

def norm(text):
    return text.replace("  ", " ").replace(".", "").replace("\n", "").replace("( ", "").replace(" )", "").lower().strip()

def dot(proof, leaves, target):
    if not isinstance(proof, str) or not target or not leaves or not all(LEAF.fullmatch(k) for k in leaves):
        raise ValueError("input shape")
    steps = proof.strip().split(";")
    if steps[-1].strip() == "":
        steps.pop()
    edges, texts = {}, {}
    for step in steps:
        if "hypothesis" in edges:
            raise ValueError("post-target step")
        m = re.fullmatch(r"\s*(.*?)\s*->\s*(int[0-9]+|hypothesis)\s*(?::\s*(.*))?\s*", step, flags=re.S)
        if not m:
            raise ValueError("step syntax")
        lhs, rhs, body = m.groups()
        premises = [x.strip() for x in re.split(r"[&,]", lhs)]
        if len(set(premises)) != len(premises) or not all(p in leaves or p in edges for p in premises):
            raise ValueError("premises")
        if rhs in edges or rhs in leaves:
            raise ValueError("duplicate conclusion")
        if rhs != "hypothesis" and not (body and norm(body)):
            raise ValueError("missing intermediate text")
        if rhs == "hypothesis" and body and norm(body) != norm(target):
            raise ValueError("root text")
        edges[rhs] = sorted(premises)
        texts[rhs] = norm(target if rhs == "hypothesis" else body)
    reached = set()
    stack = ["hypothesis"]
    while stack:
        k = stack.pop()
        if k in reached or k in leaves:
            continue
        if k not in edges:
            raise ValueError("missing target")
        reached.add(k)
        stack.extend(edges[k])
    if reached != set(edges):
        raise ValueError("disconnected step")
    return edges, texts

def lisp(tree, leaves, root):
    if not isinstance(tree, str) or not isinstance(root,str) or not INT.fullmatch(root):
        raise ValueError("tree root")
    tokens = re.findall(r"->|[a-zA-Z0-9]+|\S", tree)
    stack = [[]]
    for t in tokens:
        if t == "(":
            stack.append([])
        elif t == ")":
            if len(stack) == 1:
                raise ValueError("unmatched close")
            child = stack.pop()
            stack[-1].append(child)
        else:
            stack[-1].append(t)
    if len(stack) != 1:
        raise ValueError("unmatched open")
    edges = {}
    def walk(node):
        if isinstance(node,str):
            if node not in leaves:
                raise ValueError("unknown tree leaf")
            return node
        if len(node) == 1:
            return walk(node[0])
        if len(node) != 3 or node[1] != "->" or not isinstance(node[0],list) or not isinstance(node[2],str) or not INT.fullmatch(node[2]):
            raise ValueError("tree syntax")
        rhs = node[2]
        sources = [walk(x) for x in node[0]]
        if not sources or len(set(sources)) != len(sources) or rhs in edges or rhs in sources:
            raise ValueError("tree duplicate")
        edges[rhs] = sorted(sources)
        return rhs
    if walk(stack[0]) != root:
        raise ValueError("tree target")
    return {("hypothesis" if k==root else k): v for k,v in edges.items()}

def match(proof, leaves, target, tree, root, intermediates):
    edges,texts=dot(proof,leaves,target)
    expected=lisp(tree,leaves,root)
    if edges != expected:
        return False
    if not isinstance(intermediates,dict) or set(intermediates) != (set(edges)-{"hypothesis"}) | {root}:
        return False
    return texts == {("hypothesis" if k==root else k):norm(v) for k,v in intermediates.items()}

def controls(proof, leaves, target, tree, root, ints):
    edges,texts=dot(proof,leaves,target)
    def render(es, ts):
        return "; ".join(" & ".join(v)+" -> "+k+(": "+ts[k] if k!="hypothesis" else "") for k,v in es.items())+";"
    first=next(iter(edges)); source=edges[first][0]
    bad={}
    for name, replacement in (("unknown_leaf","sent99999999"),("unresolved","int99999999")):
        e={k:list(v) for k,v in edges.items()};e[first][0]=replacement;bad[name]=render(e,texts)
    e={k:list(v) for k,v in edges.items()};e[first].append(source);bad["duplicate_premise"]=render(e,texts)
    bad["duplicate_conclusion"]=render({first:edges[first]},texts)+render(edges,texts)
    bad["missing_target"]=render({k:v for k,v in edges.items() if k!="hypothesis"},texts)
    unused="int99999998"
    bad["disconnected"]=render({unused:[next(iter(leaves))],**edges},{**texts,unused:"unconnected assertion"})
    for value in bad.values():
        try:
            dot(value,leaves,target)
        except ValueError:
            continue
        raise ValueError("accepted structural corruption")
    if first!="hypothesis":
        altered={**texts,first:"synthetic altered intermediate conclusion"}
        changed=render(edges,altered)
        dot(changed,leaves,target)
        if match(changed,leaves,target,tree,root,ints):
            raise ValueError("accepted altered text")
        return len(bad),1
    return len(bad),0

def main(source, manifest):
    raw=source.read_bytes();n,g=PINS["dev"]
    if len(raw)!=n or hashlib.sha1(f"blob {n}\0".encode()+raw).hexdigest()!=g:
        raise ValueError("source identity")
    m=json.loads(manifest.read_text())["manifest"]
    q=set(m["qualification"]["id_sha256"]);r=set(m["reserve"]["id_sha256"])
    if len(q)!=12 or len(r)!=19 or q&r or m["qualification"]["roster_sha256"]!=ROSTER:
        raise ValueError("manifest")
    rows=[]
    for line in raw.splitlines():
        row=json.loads(line,object_pairs_hook=pairs)
        if sha(row["id"]) in q:
            rows.append(row)
    if len(rows)!=12 or digest(sorted(x["id"] for x in rows))!=ROSTER:
        raise ValueError("roster identity")
    counts=Counter()
    for row in rows:
        meta=row["meta"]
        params=(row["proof"],meta["triples"],row["hypothesis"],meta["lisp_proof"],meta["hypothesis_id"],meta["intermediate_conclusions"])
        try:
            if match(*params):
                counts["exact"]+=1
                a,b=controls(*params)
                counts["structural_corruptions_rejected"]+=a
                counts["text_corruptions_held"]+=b
            else:
                counts["reference_mismatch"]+=1
        except (ValueError, KeyError, TypeError) as exc:
            counts["structural_or_control_failure"]+=1
    return dict(counts=dict(counts), qualification_rows=12, reserve_outputs_selected=0, model_forwards=0,
                gate=counts["exact"]==12 and not counts["structural_or_control_failure"] and counts["structural_corruptions_rejected"]==72)

if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True))
