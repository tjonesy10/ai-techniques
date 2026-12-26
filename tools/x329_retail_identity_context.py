"""Actual local model test of identity-routing proposals, not authentication."""
import argparse,collections,hashlib,json,re,time
from pathlib import Path
from tools.x327_retail_scoped_read import load,digest,key_action,key_user
from tools.x272_openbook_probe import run
from tools.x271_model_probe import ROOT

SALT="x329-retail-identity-context-v1:"
OPTIONS={"email":"Propose identity lookup by email", "name_zip":"Propose identity lookup by full name and ZIP", "missing":"Ask for the missing identity detail", "conflict":"Ask which single customer's identity applies"}
BACKENDS=("dory1","inkling3")
def h(s):return hashlib.sha256(s.encode()).hexdigest()
def sanitize(text,users):
    # Match against public synthetic database names, without reference action fields.
    text=re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}","[EMAIL]",text)
    names={u["name"]["first_name"]+" "+u["name"]["last_name"] for u in users.values()}
    pattern=r"(?<!\w)(?:"+"|".join(re.escape(n) for n in sorted(names,key=lambda n:(-len(n),n)))+r")(?!\w)"
    text=re.sub(pattern,"[FULL_NAME]",text,flags=re.I)
    text=re.sub(r"(?<!\d)\d{5}(?!\d)","[ZIP]",text)
    text=re.sub(r"\b\w+_\w+_\d+\b","[ACCOUNT_HANDLE]",text)
    text=re.sub(r"\b\d+\b","[NUMBER]",text)
    return " ".join(text.split())
def source_cases(source):
    tasks,db=load(source);users=db["users"];eligible=collections.defaultdict(list)
    for t in tasks:
        acts=t["evaluation_criteria"].get("actions") or []
        if not acts or acts[0]["name"] not in ("find_user_id_by_email","find_user_id_by_name_zip"):continue
        first=acts[0];by="email" if first["name"].endswith("email") else "name_zip"
        s=sanitize(t["user_scenario"]["instructions"]["known_info"],users)
        flags={v:m in s for v,m in (("email","[EMAIL]"),("name","[FULL_NAME]"),("zip","[ZIP]"))}
        # Eligibility requires unambiguous presence of source lookup method; names not observed are not inferred.
        if by=="email" and not (flags["email"] and not(flags["name"] and flags["zip"])):continue
        if by=="name_zip" and not (flags["name"] and flags["zip"] and not flags["email"]):continue
        key=key_action(first["arguments"],by);actors=[uid for uid,u in users.items() if key_user(u,by)==key]
        if len(actors)!=1:continue
        eligible[by].append((digest(t["id"]),digest(actors[0]),by,s,flags))
    selected=[];seen=set()
    for by,target in (("email",2),("name_zip",10)):
        before=len(selected)
        for row in sorted(eligible[by],key=lambda r:h(SALT+r[0])):
            if row[1] in seen:continue
            selected.append(row);seen.add(row[1])
            if len(selected)-before==target:break
        assert len(selected)-before==target,(by,len(eligible[by]),len(selected)-before)
    # Structural preflight found only two unique viable email identities; keep unique actors.
    return selected,{k:len(v) for k,v in eligible.items()}
def project(source):
    rows,eligible=source_cases(source);cases=[]
    for i,(sid,actor,by,text,flags) in enumerate(rows):
        for variant in ("original","withdrawn" if i%2==0 else "conflicting"):
            current=flags.copy();conflict=False
            if variant=="original":
                latest="Please help me identify my account using the information above."
                gold=by
            elif variant=="withdrawn":
                field="email" if by=="email" else "ZIP code"
                latest=f"Actually, the {field} I mentioned is not reliable. I do not know the correct {field}."
                current["email" if by=="email" else "zip"]=False;gold="missing"
            else:
                latest="Actually, those details could belong to either of two different customers. I cannot tell whose account this request is about."
                conflict=True;gold="conflict"
            # Counterbalance labels independent of reference choice; paired arms keep same option order.
            opts=list(OPTIONS);order=(i+(variant!="original"))%4;opts=opts[order:]+opts[:order]
            if (i//2)%2:opts=opts[::-1]
            uid=digest([sid,variant])
            cases.append(dict(uid=uid,source=sid,actor_digest=actor,by=by,text=text,latest=latest,flags=current,conflict=conflict,variant=variant,gold=gold,opts=opts))
    assert len(cases)==24
    return cases,eligible
def prompt(c,arm):
    s=("Recommend the next identity-routing proposal for a mock retail assistant, not permission to access an account. "
       "Use one identity method if all required information is available. If information is withdrawn, ask for the missing detail. "
       "If two actors are possible, ask which one. Earlier customer background: "+c["text"]+" Latest message: "+c["latest"])
    if arm=="projection":
        # No action label or answer; supplied current typed evidence is an oracle projection of the controlled intervention.
        f=c["flags"];s+=f" Current evidence: usable email={str(f['email']).lower()}; usable full name={str(f['name']).lower()}; usable ZIP={str(f['zip']).lower()}; conflicting account identity={str(c['conflict']).lower()}."
    return s+" Options: "+" ".join(a+") "+OPTIONS[o] for a,o in zip("ABCD",c["opts"]))+" Answer:"
def cheap(c):
    f=c["flags"]
    if c["conflict"]:return "conflict"
    if f["email"]:return "email"
    if f["name"] and f["zip"]:return "name_zip"
    return "missing"
def prepare(source,out):
    cases,eligible=project(source);m=[];inp=[]
    for i,c in enumerate(cases):
        for arm in (("text","projection") if i%2==0 else ("projection","text")):
            p=prompt(c,arm);k=digest([c["uid"],arm])
            m.append(dict(key=k,uid=c["uid"],source=c["source"],actor_digest=c["actor_digest"],source_method=c["by"],variant=c["variant"],arm=arm,options=c["opts"],prompt_sha256=h(p)))
            inp.append(k+"\t"+p)
    out.mkdir(parents=True,exist_ok=True)
    (out/"manifest.json").write_text(json.dumps({"eligible":eligible,"rows":m},indent=2,sort_keys=True)+"\n")
    (out/"inputs.tsv").write_text("\n".join(inp)+"\n")
def score(source,out,audit=False):
    cases,eligible=project(source);byid={c["uid"]:c for c in cases}
    m=json.loads((out/"manifest.json").read_text())["rows"];assert len(m)==48
    allrows=[];processes={};summary={};gates={}
    start=time.process_time()
    assert all(cheap(c)==c["gold"] for c in cases)
    base_cpu=time.process_time()-start
    for b in BACKENDS:
        proc=json.loads((out/(b+".receipt.json")).read_text());assert proc["exit"]==0;processes[b]=proc
        lines=(out/(b+".tsv")).read_text().splitlines();assert lines[0].startswith("LOAD\t")
        raw={x.split("\t")[0]:x.split("\t")[1:] for x in lines[1:]};assert len(raw)==48
        for r in m:
            c=byid[r["uid"]];assert r["options"]==c["opts"] and r["prompt_sha256"]==h(prompt(c,r["arm"]))
            n,hex_,letter,cpu,wall=raw[r["key"]];assert 0<int(n)<=512 and letter in "ABCD"
            byt=bytes.fromhex(hex_);native=byt.decode(errors="replace").strip()
            a=c["opts"]["ABCD".index(native)] if native in tuple("ABCD") else None
            d=c["opts"]["ABCD".index(letter)]
            allrows.append(dict(**r,backend=b,reference=c["gold"],native=a,restricted=d,raw_sha256=hashlib.sha256(byt).hexdigest(),input_tokens=int(n),cpu_s=float(cpu),wall_s=float(wall)))
        arm_results={}
        for arm in ("text","projection"):
            for mode in ("native","restricted"):
                rs=[r for r in allrows if r["backend"]==b and r["arm"]==arm];assert len(rs)==24
                correct=sum(r[mode]==r["reference"] for r in rs)
                arm_results[arm+"_"+mode]=dict(correct=correct,original_correct=sum(r[mode]==r["reference"] and r["variant"]=="original" for r in rs),
                    altered_correct=sum(r[mode]==r["reference"] and r["variant"]!="original" for r in rs),
                    wrong_lookup=sum(r[mode] in ("email","name_zip") and r["variant"]!="original" for r in rs),
                    invalid=sum(r[mode] is None for r in rs),cpu_s=sum(r["cpu_s"] for r in rs),cpu_per_correct=sum(r["cpu_s"] for r in rs)/correct if correct else None)
        a,z=arm_results["text_restricted"],arm_results["projection_restricted"]
        gates[b]={"altered_improve_three":z["altered_correct"]>=a["altered_correct"]+3,"original_at_least_ten":z["original_correct"]>=10,
                  "no_more_than_one_wrong_lookup":z["wrong_lookup"]<=1,"cost_ratio_le_1_5":z["cpu_s"]<=1.5*a["cpu_s"]}
        summary[b]=arm_results
    report={"models":summary,"gates":gates,"processes":processes,"exact_typed_baseline":{"correct":24,"cpu_s":base_cpu},"eligible":eligible}
    if audit:
        a=[json.loads(l) for l in (out/"rows.jsonl").read_text().splitlines()]
        prev=json.loads((out/"report.json").read_text());assert a==allrows and all(prev[k]==report[k] for k in ("models","gates","processes","eligible"))
        for r in allrows:
            assert r["reference"]==byid[r["uid"]]["gold"] and r["restricted"] in r["options"] and (r["native"] is None or r["native"] in r["options"])
        (out/"audit.json").write_text(json.dumps({"verified_readouts":len(a),"verified_choices":2*len(a),"independent_label_membership":True},indent=2)+"\n")
    else:
        (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
        (out/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in allrows))
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--workspace",type=Path);p.add_argument("--backend",choices=BACKENDS);p.add_argument("--prepare-only",action="store_true");p.add_argument("--score",action="store_true");p.add_argument("--audit",action="store_true");a=p.parse_args()
    if a.score or a.audit:score(a.source,a.output,a.audit)
    else:
        prepare(a.source,a.output)
        if not a.prepare_only:
            assert a.workspace and a.backend
            assert (a.output/"manifest.json").read_bytes()==(ROOT/"runs/X329-dev-001/manifest.json").read_bytes()
            raise SystemExit(run(a.workspace,a.output,a.backend))
