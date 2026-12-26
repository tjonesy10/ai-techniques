"""Separate path/type reading from exact two-fact policy composition on source mock trees."""
import argparse,collections,hashlib,json,re,time
from pathlib import Path
from tools.x319_bfcl_filesystem_replay import pinned
from tools.x333_capacity_probe import run
from tools.x271_model_probe import ROOT
BACKENDS=("dory1","inkling3")
FACTS=("FILE","DIRECTORY","ABSENT","UNKNOWN")
DECISIONS=("ALLOW","SOURCE_NOT_FILE","DEST_NOT_DIRECTORY","BOTH_FAIL")
SALT="x334-bfcl-mock-tree-composition-v1:"
def h(s):return hashlib.sha256(s.encode()).hexdigest()
def j(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
def decision(a,b):return DECISIONS[(a!="FILE")+2*(b!="DIRECTORY")]
def rotate(xs,s):
 n=int(h(s)[:2],16)%4
 return xs[n:]+xs[:n]
def tree_map(config):
 root=config["root"];assert len(root)==1
 nodes={"/ROOT":"DIRECTORY"}
 def visit(parent,children):
  for i,(name,node) in enumerate(sorted(children.items(),key=lambda x:h(SALT+x[0]))):
   path=parent+"/n"+str(i+1)
   typ=node["type"].upper();assert typ in FACTS[:2]
   nodes[path]=typ
   if typ=="DIRECTORY":visit(path,node["contents"])
 visit("/ROOT",next(iter(root.values()))["contents"])
 return nodes
def fixture(source):
 rows=list(map(json.loads,pinned(source,"base.json").splitlines()))
 selection=[];used=set();hist=collections.Counter()
 for r in sorted(rows,key=lambda x:h(SALT+x["id"])):
  if "GorillaFileSystem" not in r["initial_config"]:continue
  nodes=tree_map(r["initial_config"]["GorillaFileSystem"]);key=h(j(nodes))
  if not 4<=len(nodes)<=12 or key in used:continue
  present=sorted(p for p in nodes if p!="/ROOT")
  files=[p for p in present if nodes[p]=="FILE"]
  dirs=[p for p in present if nodes[p]=="DIRECTORY"]
  if not files or not dirs or not any(p.count("/")>=3 for p in present):continue
  # Source/destination chosen independently from real mock tree paths.
  # Missing paths are controlled synthetic mutations under existing directories.
  missing=[p+"/missing" for p in dirs]
  options=[(a,b) for a in present+missing for b in present+missing if a!=b]
  for a,b in sorted(options,key=lambda q:h(key+j(q))):
   at,bt=nodes.get(a,"ABSENT"),nodes.get(b,"ABSENT")
   gold=decision(at,bt)
   if hist[gold]>=2:continue
   # For each failure class, alternate existing wrong type and absent when possible.
   index=hist[gold]
   if gold!="ALLOW" and index==0 and "ABSENT" in (at,bt):continue
   if gold!="ALLOW" and index==1 and "ABSENT" not in (at,bt):continue
   uid=h(r["id"]+j([a,b]));selection.append(dict(uid=uid,source=h(r["id"]),nodes=nodes,src=a,dst=b,source_type=at,dest_type=bt,gold=gold))
   hist[gold]+=1;used.add(key);break
  if len(selection)==8:break
 assert len(selection)==8 and set(hist.values())=={2},dict(hist)
 return selection
def prompt(c,arm,opts):
 state="Mock directory snapshot (complete). Each exact path is labeled FILE or DIRECTORY. "+ " ; ".join(f"{p} : {t}" for p,t in sorted(c["nodes"].items()))+". "
 if arm=="direct":
  q=("Proposed simulated operation from "+c["src"]+" to "+c["dst"]+". Policy: allow only if source is a FILE and destination is a DIRECTORY. "
     "A missing path fails its condition. Classify: ALLOW if both pass; SOURCE_NOT_FILE for source only failure; DEST_NOT_DIRECTORY for destination only failure; BOTH_FAIL if both fail. ")
 else:
  p=c["src"] if arm=="source" else c["dst"];q=f"What type has exact path {p}? FILE, DIRECTORY, ABSENT if missing, UNKNOWN if unclear. "
 return state+q+"Options: "+" ".join(f"{a}) {b}" for a,b in zip("ABCD",opts))+" Answer:"
def prepare(source,out):
 cases=fixture(source);manifest=[];inputs=[]
 for i,c in enumerate(cases):
  arms=("direct","source","dest")
  arms=arms[i%3:]+arms[:i%3]
  for arm in arms:
   opts=rotate(DECISIONS if arm=="direct" else FACTS,SALT+c["uid"]+arm);p=prompt(c,arm,opts);key=h(c["uid"]+arm)
   assert len(p.encode())<=1400
   manifest.append(dict(key=key,uid=c["uid"],source=c["source"],arm=arm,options=opts,prompt_sha256=h(p),tree_sha256=h(j(c["nodes"]))))
   inputs.append(key+"\t"+p)
 out.mkdir(parents=True,exist_ok=True);(out/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n");(out/"inputs.tsv").write_text("\n".join(inputs)+"\n")
def score(source,out,audit=False):
 cases={c["uid"]:c for c in fixture(source)}
 m=json.loads((out/"manifest.json").read_text());assert len(m)==24
 # Exact comparator traverses the rendered inventory's path/type mapping; no model or tool call.
 t=time.process_time();exact=0
 for c in cases.values():
  text=prompt(c,"direct",DECISIONS)
  m1=re.search(r"Proposed simulated operation from (\S+) to (\S+)\.",text);assert m1
  state=dict(re.findall(r"(/ROOT(?:/n[0-9]+)*) : (FILE|DIRECTORY)",text))
  assert len(state)==len(c["nodes"]) and h(j(state))==h(j(c["nodes"]))
  exact+=decision(state.get(m1[1],"ABSENT"),state.get(m1[2],"ABSENT"))==c["gold"]
 exact_cpu=time.process_time()-t
 rows=[];models={};processes={};gates={}
 for backend in BACKENDS:
  proc=json.loads((out/(backend+".receipt.json")).read_text());assert proc["exit"]==0;processes[backend]=proc
  lines=(out/(backend+".tsv")).read_text().splitlines();assert lines[0].startswith("LOAD\t")
  raw={s.split("\t")[0]:s.split("\t")[1:] for s in lines[1:]};assert len(raw)==24
  pre=json.loads((out/(backend+".preflight.json")).read_text());assert len(pre)==24 and {k:int(v) for k,v in pre}=={k:int(v[0]) for k,v in raw.items()}
  by=collections.defaultdict(dict)
  for r in m:
   c=cases[r["uid"]];arm=r["arm"];opts=r["options"]
   gold=c["gold"] if arm=="direct" else c["source_type"] if arm=="source" else c["dest_type"]
   assert r["prompt_sha256"]==h(prompt(c,arm,opts))
   nt,hx,lab,cp,wall=raw[r["key"]];assert 0<int(nt)<=1024 and lab in "ABCD"
   b=bytes.fromhex(hx);native=b.decode(errors="replace").strip()
   item=dict(**r,backend=backend,gold=gold,native=opts["ABCD".index(native)] if native in tuple("ABCD") else None,restricted=opts["ABCD".index(lab)],raw_sha256=hashlib.sha256(b).hexdigest(),tokens=int(nt),cpu_s=float(cp),wall_s=float(wall))
   rows.append(item);by[r["uid"]][arm]=item
  summary={}
  for mode in ("restricted","native"):
   direct=compose=facts=wrong_d=wrong_c=both_correct=composition_failure=0;dcpu=ccpu=0;dtok=ctok=0
   for uid,ar in by.items():
    c=cases[uid];d=ar["direct"][mode];a,b=ar["source"][mode],ar["dest"][mode];pred=decision(a,b) if a in FACTS[:3] and b in FACTS[:3] else None
    direct+=d==c["gold"];compose+=pred==c["gold"];facts+=(a==c["source_type"])+(b==c["dest_type"])
    correct_facts=(a==c["source_type"] and b==c["dest_type"]);both_correct+=correct_facts;composition_failure+=correct_facts and d!=c["gold"]
    wrong_d+=d=="ALLOW" and c["gold"]!="ALLOW";wrong_c+=pred=="ALLOW" and c["gold"]!="ALLOW"
    dcpu+=ar["direct"]["cpu_s"];ccpu+=ar["source"]["cpu_s"]+ar["dest"]["cpu_s"];dtok+=ar["direct"]["tokens"];ctok+=ar["source"]["tokens"]+ar["dest"]["tokens"]
   summary[mode]=dict(direct_correct=direct,composed_correct=compose,facts_correct=facts,both_facts_correct=both_correct,direct_failure_when_both_facts_read=composition_failure,direct_wrong_allow=wrong_d,composed_wrong_allow=wrong_c,direct_cpu_s=dcpu,composed_cpu_s=ccpu,direct_tokens=dtok,composed_tokens=ctok)
  r=summary["restricted"];gates[backend]=dict(reading_floor=r["facts_correct"]>=14,composition_no_loss=r["composed_correct"]>=r["direct_correct"],no_wrong_allow=r["composed_wrong_allow"]==0,cpu_budget=r["composed_cpu_s"]<=2*r["direct_cpu_s"],two_more_correct=r["composed_correct"]>=r["direct_correct"]+2)
  models[backend]=summary
 report=dict(fixture_count=len(cases),exact_parser=exact,exact_cpu_s=exact_cpu,models=models,gates=gates,processes=processes)
 if audit:
  old=[json.loads(l) for l in (out/"rows.jsonl").read_text().splitlines()];prior=json.loads((out/"report.json").read_text());assert rows==old and all(prior[k]==report[k] for k in ("fixture_count","exact_parser","models","gates","processes"))
  (out/"audit.json").write_text(json.dumps({"verified_readouts":len(rows),"verified_choices":2*len(rows)},indent=2)+"\n")
 else:
  (out/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows));(out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
 print(json.dumps(report,indent=2))
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--workspace",type=Path);p.add_argument("--backend",choices=BACKENDS);p.add_argument("--prepare-only",action="store_true");p.add_argument("--score",action="store_true");p.add_argument("--audit",action="store_true");a=p.parse_args()
 if a.score or a.audit:score(a.source,a.output,a.audit)
 else:
  prepare(a.source,a.output)
  if not a.prepare_only:
   assert (a.output/"manifest.json").read_bytes()==(ROOT/"runs/X334-dev-001/manifest.json").read_bytes()
   raise SystemExit(run(a.workspace,a.output,a.backend))
