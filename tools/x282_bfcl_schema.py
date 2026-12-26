"""BFCL tool relevance with schema clues, no external tool calls."""
import argparse,collections,hashlib,json,math,random,re,time
from pathlib import Path
from tools.x271_model_probe import ROOT
from tools.x272_openbook_probe import run

SALT="x282-bfcl-schema-v1:"
def load(path):return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def clean(s):return " ".join(str(s).split())
def verify(source):
    m=json.loads((ROOT/"runs/X136-heldout-001/assets.json").read_text())
    for n in ("multiple.json","answers.json","irrelevance.json"):
        b=(source/n).read_bytes();assert len(b)==m[n]["bytes"] and hashlib.sha256(b).hexdigest()==m[n]["sha256"]

def options(r):
    a=[0,1,2,None];random.Random(int(digest(SALT+r["id"])[:16],16)).shuffle(a);return a

def render(r,order,schema):
    lines=[]
    for label,j in zip("ABCD",order):
        if j is None:lines.append(label+") NONE_MATCHES");continue
        f=r["functions"][j]; desc=" ".join(f["description"].split()[:16])
        t=label+") "+clean(f["name"])+": "+desc
        if schema:
            p=f["parameters"].get("properties",{});req=f["parameters"].get("required",[])
            clues=[]
            for key,details in list(p.items())[:6]:
                typ=details.get("type","unknown") if isinstance(details,dict) else "unknown"
                if not isinstance(typ,str):typ="unknown"
                clues.append(clean(key)+":"+clean(typ)+(" required" if key in req else " optional"))
            t+="; arguments: "+(", ".join(clues) or "none listed")
        lines.append(t)
    return ("Choose a tool only if its stated purpose directly serves the request. If no tool matches, choose NONE_MATCHES. "
            "Return one choice letter. Request: "+clean(r["text"])+" Options: "+" ".join(lines)+" Answer:")

def lexical(r,order):
    def bag(s):return collections.Counter(re.findall(r"[a-z0-9]+",s.lower()))
    q=bag(r["text"]);nq=math.sqrt(sum(v*v for v in q.values()))
    scores=[]
    for j in order:
        if j is None:continue
        f=r["functions"][j];name=re.sub(r"[^\w]+|_"," ",re.sub(r"([a-z0-9])([A-Z])",r"\1 \2",f["name"]))
        d=bag(name+" "+" ".join(f["description"].split()[:16]));den=nq*math.sqrt(sum(v*v for v in d.values()))
        scores.append((j,sum(v*d[k] for k,v in q.items())/den if den else 0.))
    j,score=max(scores,key=lambda r:r[1]);return j if score>0 else None

def select(source):
    verify(source);ans={r["id"]:r["ground_truth"] for r in load(source/"answers.json")};selected=[];counts={}
    for cohort,name in (("relevant","multiple.json"),("irrelevant","irrelevance.json")):
        eligible=[]; raw=load(source/name);lens=0;structure=0
        for r in raw:
            fs=r["function"];q=r["question"]
            if len(q)!=1 or len(q[0])!=1 or q[0][0].get("role")!="user" or not isinstance(q[0][0].get("content"),str) or len(fs)!=3:structure+=1;continue
            if any(not isinstance(f.get("name"),str) or not f["name"].strip() or not isinstance(f.get("description"),str) or not f["description"].strip() or not isinstance(f.get("parameters"),dict) or not isinstance(f["parameters"].get("properties",{}),dict) or not isinstance(f["parameters"].get("required",[]),list) or not all(isinstance(x,str) for x in f["parameters"].get("required",[])) for f in fs):structure+=1;continue
            names=[f["name"] for f in fs]
            if len(set(names))!=3:structure+=1;continue
            target=None
            if cohort=="relevant":
                g=ans.get(r["id"],[])
                if len(g)!=1 or len(g[0])!=1 or next(iter(g[0])) not in names:structure+=1;continue
                target=names.index(next(iter(g[0])))
            c={"id":r["id"],"cohort":cohort,"text":q[0][0]["content"],"functions":fs,"target":target}
            if len(c["text"].split())>48 or len(render(c,options(c),True).encode())>1250:lens+=1;continue
            eligible.append(c)
        counts[cohort]={"raw":len(raw),"structure":structure,"length":lens,"eligible":len(eligible)}
        assert len(eligible)>=8 and len({r["id"] for r in eligible})==len(eligible)
        selected+=sorted(eligible,key=lambda c:digest(SALT+c["id"]))[:8]
    return selected,counts

def prepare(source,out):
    t=time.process_time();cases,counts=select(source);setup=time.process_time()-t
    manifest=[];prompts=[];lex_cpu=0.
    for c in cases:
        order=options(c)
        for arm,sch in (("description",False),("schema",True)):
            for ordering,o in (("original",order),("reverse",order[::-1])):
                p=render(c,o,sch);key=c["id"]+"|"+arm+"|"+ordering
                t=time.process_time();lex=lexical(c,o);lex_cpu+=time.process_time()-t
                manifest.append({"key":key,"id":c["id"],"cohort":c["cohort"],"target":c["target"],"choices":o,"baseline":lex,"prompt_sha256":digest(p)})
                prompts.append(key+"\t"+p)
    (out/"inputs.tsv").write_text("\n".join(prompts)+"\n")
    (out/"manifest.json").write_text(json.dumps({"counts":counts,"selection":[c["id"] for c in cases],"setup_cpu_s":setup,"lexical_cpu_s":lex_cpu,"rows":manifest},indent=2)+"\n")

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--workspace",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True);prepare(a.source,a.output)
    for backend in ("dory1","inkling3"):print("exit",run(a.workspace,a.output,backend),flush=True)
if __name__=="__main__":main()
