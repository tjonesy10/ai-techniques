"""Advisory finite-catalog dependency repair. No package installation or execution."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name
from packaging.version import Version

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def environment(py):
    return dict(implementation_name="cpython",implementation_version=py,os_name="posix",
                platform_machine="x86_64",platform_release="6.0",platform_system="Linux",
                platform_version="6.0",python_full_version=py,platform_python_implementation="CPython",
                python_version=".".join(py.split(".")[:2]),sys_platform="linux",extra="")

class Catalog:
    def __init__(self, root: Path, manifest):
        self.rows={}
        self.versions={}
        for r in manifest:
            name, version=r["name"],r["version"]
            stem=name+"-"+version
            api=(root/(stem+".json")).read_bytes()
            meta=(root/(stem+".metadata")).read_bytes()
            if sha(api)!=r["api_sha256"] or sha(meta)!=r["metadata_sha256"]:
                raise ValueError("source hash mismatch: "+stem)
            info=json.loads(api)["info"]
            if canonicalize_name(info["name"])!=name or info["version"]!=version:
                raise ValueError("source identity mismatch: "+stem)
            if (name,version) in self.rows:
                raise ValueError("duplicate source identity")
            reqs=info.get("requires_dist")
            self.rows[name,version]=(SpecifierSet(info.get("requires_python") or ""), [Requirement(x) for x in (reqs or [])],r)
            self.versions.setdefault(name,[]).append(version)
        self.names=sorted(self.versions)
        for name in self.names:self.versions[name].sort(key=Version)
    def compile(self,py):
        env=environment(py)
        python_ok={}
        edges={}
        for (n,v),(spec,reqs,_) in self.rows.items():
            python_ok[n,v]=Version(py) in spec
            rules=[]
            for req in reqs:
                if req.marker is not None and not req.marker.evaluate(env):continue
                dest=canonicalize_name(req.name)
                if req.url or req.extras or dest not in self.versions:
                    raise ValueError(f"unsupported active dependency {n} {v}: {req}")
                rules.append((dest,frozenset(d for d in self.versions[dest] if Version(d) in req.specifier)))
            edges[n,v]=rules
        return python_ok,edges

class Planner:
    def __init__(self,catalog,py,allowed=None):
        self.c=catalog
        self.allowed={n:frozenset(vs) for n,vs in (catalog.versions if allowed is None else allowed).items()}
        if set(self.allowed)!=set(catalog.names) or any(not vs.issubset(catalog.versions[n]) for n,vs in self.allowed.items()):
            raise ValueError("invalid allowed catalog")
        self.py=py
        self.py_ok,self.edges=catalog.compile(py)
    def valid(self,assignment,goal):
        c=self.c
        return (set(assignment)==set(c.names) and all(assignment.get(n)==v for n,v in goal.items())
            and all((n,v) in c.rows and v in self.allowed[n] and self.py_ok[n,v] for n,v in assignment.items())
            and all(assignment[dest] in allowed for n,v in assignment.items() for dest,allowed in self.edges[n,v]))
    def objective(self,plan,before):
        return (sum(plan[n]!=before[n] for n in self.c.names),tuple(self.c.versions[n].index(plan[n]) for n in self.c.names))
    def solve(self,before,goal):
        c=self.c
        if set(before)!=set(c.names) or any((n,v) not in c.rows for n,v in before.items()) or any((n,v) not in c.rows for n,v in goal.items()):
            raise ValueError("unknown inventory or goal version")
        domains={n:[v for v in c.versions[n] if v in self.allowed[n] and self.py_ok[n,v] and (n not in goal or v==goal[n])] for n in c.names}
        best=None
        best_key=None
        nodes=0
        leaves=0
        def dfs(state,dom,changed):
            nonlocal best,best_key,nodes,leaves
            nodes+=1
            if any(not values for values in dom.values()):return
            if best_key is not None and changed+sum(before[n] not in vs for n,vs in dom.items())>best_key[0]:return
            if not dom:
                leaves+=1
                if not self.valid(state,goal):return
                key=self.objective(state,before)
                if best_key is None or key<best_key:best,best_key=dict(state),key
                return
            # Roots, then smallest domain, then high outgoing degree.
            n=min(dom,key=lambda n:(len(dom[n]),n not in goal,-max(len(self.edges[n,v]) for v in dom[n]),n))
            for v in sorted(dom[n],key=lambda v:(v!=before[n],c.versions[n].index(v))):
                state[n]=v
                next_dom={key:list(values) for key,values in dom.items() if key!=n}
                ok=True
                for parent,pv in state.items():
                    for dest,allowed in self.edges[parent,pv]:
                        if dest in state:
                            if state[dest] not in allowed:ok=False
                        else:
                            next_dom[dest]=[dv for dv in next_dom[dest] if dv in allowed]
                if ok:dfs(state,next_dom,changed+(v!=before[n]))
                state.pop(n)
        dfs({},domains,0)
        if best is None:return dict(status="catalog-unsatisfiable",plan=None,changes=None,sources={},nodes=nodes,leaves=leaves)
        return dict(status="advisory",plan=best,changes=best_key[0],sources={n:self.c.rows[n,v][2]["api_sha256"] for n,v in best.items()},nodes=nodes,leaves=leaves)
    def verify(self,result,before,goal):
        if result.get("status")!="advisory": return False
        plan=result.get("plan") or {}
        return (self.valid(plan,goal)
                and result.get("changes")==self.objective(plan,before)[0]
                and result.get("sources")=={n:self.c.rows[n,v][2]["api_sha256"] for n,v in plan.items()})
