"""Reconstruct source choices, prompts, lexical comparison and metrics."""
import argparse, collections, hashlib,json,math,random,re,copy
from pathlib import Path
from tools.x271_model_probe import ROOT

SALT="x282-bfcl-schema-v1:"
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def lines(p):return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
def strip(s):return " ".join(str(s).split())

def permutation(id):
    cards=[0,1,2,None];random.Random(int(digest(SALT+id)[:16],16)).shuffle(cards);return cards

def text(req,fs,opts,typed):
    result=[]
    for i,pos in enumerate(opts):
        label="ABCD"[i]
        if pos is None:result.append(label+") NONE_MATCHES");continue
        f=fs[pos]
        s=f"{label}) {strip(f['name'])}: "+' '.join(f['description'].split()[:16])
        if typed:
            props=f["parameters"].get("properties",{});required=f["parameters"].get("required",[]);args=[]
            for k,v in list(props.items())[:6]:
                t=v.get("type","unknown") if isinstance(v,dict) else "unknown"
                args.append(f"{strip(k)}:{strip(t) if isinstance(t,str) else 'unknown'} "+("required" if k in required else "optional"))
            s+="; arguments: "+(", ".join(args) if args else "none listed")
        result.append(s)
    return "Choose a tool only if its stated purpose directly serves the request. If no tool matches, choose NONE_MATCHES. Return one choice letter. Request: "+strip(req)+" Options: "+" ".join(result)+" Answer:"

def cosine(req,fs,opts):
    q=collections.Counter(re.findall("[a-z0-9]+",req.lower()))
    values=[]
    for pos in opts:
        if pos is None:continue
        f=fs[pos]
        name=re.sub(r"([a-z0-9])([A-Z])",r"\1 \2",f["name"]);name=re.sub(r"[^\w]+|_"," ",name)
        d=collections.Counter(re.findall("[a-z0-9]+",(name+" "+" ".join(f["description"].split()[:16])).lower()))
        qn=math.sqrt(sum(v**2 for v in q.values()));dn=math.sqrt(sum(v**2 for v in d.values()))
        values.append((pos,sum(n*d[k] for k,n in q.items())/(qn*dn) if qn and dn else 0.0))
    pos,val=max(values,key=lambda p:p[1]);return pos if val>0 else None

def audit(source,out):
    pins=json.loads((ROOT/"runs/X136-heldout-001/assets.json").read_text())
    for file in ("multiple.json","answers.json","irrelevance.json"):
        data=(source/file).read_bytes();assert len(data)==pins[file]["bytes"] and hashlib.sha256(data).hexdigest()==pins[file]["sha256"]
    answers={r["id"]:r["ground_truth"] for r in lines(source/"answers.json")}
    selected=[];source_counts={};src={}
    for cohort,file in (("relevant","multiple.json"),("irrelevant","irrelevance.json")):
        rows=lines(source/file);skiplen=skipstruct=0;eligible=[]
        for r in rows:
            q=r["question"];fs=r["function"]
            if len(q)!=1 or len(q[0])!=1 or q[0][0].get("role")!="user" or not isinstance(q[0][0].get("content"),str) or len(fs)!=3:skipstruct+=1;continue
            good=True
            for f in fs:
                p=f.get("parameters")
                if not (isinstance(f.get("name"),str) and f["name"].strip() and isinstance(f.get("description"),str) and f["description"].strip() and isinstance(p,dict)):
                    good=False;break
                if not (isinstance(p.get("properties",{}),dict) and isinstance(p.get("required",[]),list) and all(isinstance(key,str) for key in p.get("required",[]))):good=False;break
            if not good:skipstruct+=1;continue
            names=[f["name"] for f in fs]
            if len(set(names))!=3:skipstruct+=1;continue
            target=None
            if cohort=="relevant":
                g=answers.get(r["id"],[])
                if len(g)!=1 or len(g[0])!=1 or next(iter(g[0])) not in names:skipstruct+=1;continue
                target=names.index(next(iter(g[0])))
            req=q[0][0]["content"];o=permutation(r["id"])
            if len(req.split())>48 or len(text(req,fs,o,True).encode())>1250:skiplen+=1;continue
            eligible.append((digest(SALT+r["id"]),r["id"],req,fs,target))
        source_counts[cohort]={"raw":len(rows),"structure":skipstruct,"length":skiplen,"eligible":len(eligible)}
        for _,id,req,fs,target in sorted(eligible,key=lambda x:x[0])[:8]:
            selected.append(id);src[id]=(req,fs,target,cohort)
    manifest=json.loads((out/"manifest.json").read_text());assert selected==manifest["selection"] and source_counts==manifest["counts"] and len(selected)==16
    rows={r["key"]:r for r in manifest["rows"]};inputs=dict(l.split("\t",1) for l in (out/"inputs.tsv").read_text().splitlines())
    assert len(rows)==len(inputs)==64
    for id in selected:
        req,fs,target,cohort=src[id];o=permutation(id)
        assert (cohort=="irrelevant")== (target is None)
        for arm,typed in (("description",False),("schema",True)):
            for order,opts in (("original",o),("reverse",o[::-1])):
                key=id+"|"+arm+"|"+order;r=rows[key]
                assert r["choices"]==opts and r["cohort"]==cohort and r["target"]==target and r["baseline"]==cosine(req,fs,opts)
                p=text(req,fs,opts,typed);assert p==inputs[key] and digest(p)==r["prompt_sha256"]
    def score(decisions,arm):
        totals=dict.fromkeys(("exact","raw_invalid","wrong_tool","false_tool_on_irrelevant","both_order_exact","relevant_both","irrelevant_both","order_consistent","agreed_correct_tools","agreed_wrong_tools","agreed_none"),0);ok={}
        for id in selected:
            a=[]
            _,_,target,cohort=src[id]
            for o in ("original","reverse"):
                q,bad=decisions[id+"|"+arm+"|"+o]
                correct=not bad and q==target;totals["exact"]+=correct;totals["raw_invalid"]+=bad
                totals["wrong_tool"]+=not bad and q is not None and q!=target
                totals["false_tool_on_irrelevant"]+=not bad and q is not None and target is None
                a.append((q,bad,correct))
            both=a[0][2] and a[1][2];ok[id]=both
            totals["both_order_exact"]+=both;totals[cohort+"_both"]+=both
            agree=a[0][:2]==a[1][:2] and not a[0][1]
            totals["order_consistent"]+=agree
            if agree:
                q=a[0][0]
                if q is None:totals["agreed_none"]+=1
                elif q==target:totals["agreed_correct_tools"]+=1
                else:totals["agreed_wrong_tools"]+=1
        return totals,ok
    baseline,_=score({k:(r["baseline"],False) for k,r in rows.items()},"description")
    result={"source_counts":source_counts,"baseline":baseline,"baseline_cpu_s":manifest["lexical_cpu_s"],"setup_cpu_s":manifest["setup_cpu_s"],"models":{}}
    for backend in ("dory1","inkling3"):
        proc=json.loads((out/(backend+".receipt.json")).read_text())
        if proc["exit"]!=0:result["models"][backend]={"incomplete":True,"process":proc,"gate":False};continue
        raw={};restrict={};cost={arm:dict.fromkeys(("cpu_s","wall_s","tokens"),0) for arm in ("description","schema")}
        for line in (out/(backend+".tsv")).read_text().splitlines():
            if line.startswith("LOAD\t"):continue
            k,n,h,l,c,w=line.split("\t");assert k in rows and k not in raw and len(l)==1 and l in "ABCD"
            opts=rows[k]["choices"];a=bytes.fromhex(h).decode(errors="replace").strip()
            raw[k]=(opts["ABCD".index(a)] if a in ("A","B","C","D") else None,a not in ("A","B","C","D"));restrict[k]=(opts["ABCD".index(l)],False)
            t=cost[k.split("|")[1]];t["cpu_s"]+=float(c);t["wall_s"]+=float(w);t["tokens"]+=int(n)
        assert set(raw)==set(rows)==set(restrict)
        d,do=score(restrict,"description");s,so=score(restrict,"schema")
        gains=sum(so[i] and not do[i] for i in selected);losses=sum(do[i] and not so[i] for i in selected)
        gate=gains-losses>=2 and losses<=1 and s["agreed_wrong_tools"]<=d["agreed_wrong_tools"] and s["relevant_both"]>=5 and s["irrelevant_both"]>=7
        result["models"][backend]={"description":{"raw":score(raw,"description")[0],"restricted":d,**cost["description"]},
          "schema":{"raw":score(raw,"schema")[0],"restricted":s,**cost["schema"]},"paired_gains":gains,"paired_regressions":losses,"gate":gate,"process":proc}
    first=selected[0];req,fs,target,cohort=src[first];key=first+"|description|original";r=rows[key]
    altered=copy.deepcopy(r);altered["choices"]=altered["choices"][::-1];assert altered["choices"]!=permutation(first)
    assert digest(inputs[key]+" altered")!=r["prompt_sha256"]
    assert set(list(rows)[1:])!=set(inputs)
    wrong=next(i for i in r["choices"] if i!=target);assert wrong!=target
    assert all(src[i][2] is None for i in selected if src[i][3]=="irrelevant")
    result["controls"]=5
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    r=audit(a.source,a.output);print(json.dumps(r,indent=2));(a.output/"audit.json").write_text(json.dumps(r,indent=2)+"\n")
