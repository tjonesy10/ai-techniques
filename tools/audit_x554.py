"""Independent lockfile package resolution, graph traversal and receipt audit."""
from collections import defaultdict, deque
import hashlib
import json
from pathlib import Path
import sys
import tomllib

PROTOCOL=Path(__file__).resolve().parents[1]/"docs/cargo-dependency-revalidation-protocol.md"


def canonical(x):
    return json.dumps(x,ensure_ascii=True,separators=(",",":"),sort_keys=True)


def sha(x):
    return hashlib.sha256(canonical(x).encode("utf-8")).hexdigest()


def independent(raw,repo,rev):
    entries=tomllib.loads(raw.decode("utf-8"))["package"]
    identities={}
    spellings=defaultdict(set)
    for r in entries:
        name=r["name"];version=r["version"];source=r.get("source","")
        node=canonical([name,version,source])
        assert node not in identities
        identities[node]=r
        for prefix in (name,name+" "+version):
            spellings[prefix].add(node)
            if source:spellings[prefix+" ("+source+")"].add(node)
    links={}; hashes={}
    for node,row in identities.items():
        adjacency=[]
        for dep in row.get("dependencies",[]):
            resolved=spellings[dep]
            assert len(resolved)==1
            adjacency.append(next(iter(resolved)))
        assert len(set(adjacency))==len(adjacency)
        links[node]=set(adjacency)
        hashes[node]=sha([row,sorted(adjacency)])
    manifest=hashlib.sha256(raw).hexdigest();reports=[]; memberships={}
    for root in sorted(identities):
        found={root}; q=deque([root])
        while q:
            for v in links[q.popleft()]:
                if v not in found: found.add(v);q.append(v)
        memberships[root]=found
        payload=dict(repo=repo,rev=rev,manifest=manifest,root=root,count=len(found),
                     body=sha([[p,hashes[p]] for p in sorted(found)]))
        reports.append(dict(payload,receipt=sha(payload)))
    return reports,hashes,links,memberships


def audit(root,out):
    data=defaultdict(list); pin_rows=[]
    for line in PROTOCOL.read_text().splitlines():
        if line.startswith(("| BurntSushi/","| astral-sh/")):
            repo,tag,commit,blob,size=map(str.strip,line.split("|")[1:-1])
            b=(root/repo/tag/"Cargo.lock").read_bytes()
            assert len(b)==int(size)
            assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==blob
            data[repo].append((tag,b))
            pin_rows.append(dict(repo=repo,tag=tag,commit=commit,blob=blob,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
    assert len(pin_rows)==12
    expected=[];changes={}
    for repo,series in data.items():
        previous={}; old_links={}; old_members={}; old_bodies={}; total=0;stats=[]
        for rev,(tag,b) in enumerate(series,1):
            rows,hashes,links,members=independent(b,repo,rev)
            current={r["root"]:r["body"] for r in rows}
            changed={p for p in previous.keys()|hashes.keys() if previous.get(p)!=hashes.get(p) or old_links.get(p)!=links.get(p)}
            # Independently compute affected set by expanding the union
            # forward from each current root, rather than reverse index.
            union={p:links.get(p,set())|old_links.get(p,set()) for p in links.keys()|old_links.keys()}
            affected=0
            for p in links:
                seen={p}; todo=[p]
                while todo:
                    for a in union[todo.pop()]-seen:
                        seen.add(a);todo.append(a)
                affected+=bool(seen&changed)
            body_changed=sum(old_bodies.get(p)!=h for p,h in current.items())
            max_fanout=max((sum(p in m for m in members.values()) for p in links),default=0)
            total+=len(rows)
            stats.append(dict(tag=tag,roots=len(rows),edges=sum(map(len,links.values())),changed=len(changed),removed=len(previous.keys()-hashes.keys()),
                              affected=affected,body_changed=body_changed,unchanged=len(rows)-body_changed,max_root_fanout=max_fanout,
                              stale=len(previous),mutants=4*len(rows),cardinality=[rev,total]))
            expected.extend(rows)
            previous=hashes;old_links=links;old_members=members;old_bodies=current
        changes[repo]=stats
    expected.sort(key=lambda r:(r["repo"],r["rev"],r["root"]))
    measured=json.loads((out/"result.json").read_text())
    exact={};exits=0;mutants=0;stale=0
    for name,metrics in measured.items():
        observed=sorted([json.loads(l) for l in (out/(name+".jsonl")).read_text().splitlines()],key=lambda r:(r["repo"],r["rev"],r["root"]))
        assert observed==expected,name
        exact[name]=len(observed)
        for repo,m in metrics["repositories"].items():
            for got,want in zip(m["revisions"],changes[repo],strict=True):
                assert all(got[k]==want[k] for k in ("tag","roots","edges","cardinality"))
                assert got["mutants_held"]==want["mutants"] and got["stale_held"]==want["stale"]
                assert got["exits"]==([77,93] if name.startswith("recovery-") and got["rev"]==3 else [])
                if not got["exits"]:
                    assert got["changed"]==want["changed"] and got["removed"]==want["removed"]
                    assert got["computed"]==(want["affected"] if name.endswith("-affected") else want["roots"])
                    assert got["reused"]==want["roots"]-got["computed"]
                else:
                    assert got["status"]=="reuse"
                exits+=len(got["exits"]);mutants+=got["mutants_held"];stale+=got["stale_held"]
    assert len(exact)==9 and exits==12
    assert len({m["sha256"] for m in measured.values()})==1
    economic={}
    for direction in ("forward","reverse"):
        economic[direction]={}
        for repo in data:
            t={a:measured[direction+"-"+a]["repositories"][repo]["cpu_s"] for a in ("dfs","bitset","affected")}
            economic[direction][repo]=1-t["affected"]/min(t["dfs"],t["bitset"])
    outdata=dict(pins=pin_rows,exact=exact,changes=changes,actual_exits=exits,mutants_held=mutants,stale_held=stale,
                 gates=[True]*6,economic_reduction=economic,economic_gate=all(v>=.20 for d in economic.values() for v in d.values()))
    (out/"audit.json").write_text(json.dumps(outdata,indent=2,sort_keys=True)+"\n")
    print(json.dumps({k:v for k,v in outdata.items() if k not in ("pins","changes")},indent=2))


if __name__=="__main__":
    audit(Path(sys.argv[1]),Path(sys.argv[2]))
