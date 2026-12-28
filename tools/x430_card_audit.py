"""Independent reference grader for X430, no candidate model calls."""
import argparse, collections, decimal, hashlib, json, math, re, time
from pathlib import Path
D=decimal.Decimal
NUM=re.compile(r"(?<![\w])[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?![\w])")
TRUE={"yes","y","paid","approved","confirmed","active","included","required","true"}
FALSE={"no","n","unpaid","denied","cancelled","inactive","not included","not required","false"}
ALIASES={"invoice_number":["invoice no","invoice #"],"receipt_number":["receipt #","receipt no"],"total":["total due","grand total"],"paid":["status","payment status"],"card_paid":["card payment"],"salary":["base salary"],"ticket_price":["general admission"],"direct_phone":["direct"],"order_id":["order id"],"po_number":["po number"]}
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out: raise ValueError("duplicate key")
        out[k]=v
    return out
def fail(x):raise ValueError("nonfinite")
def parse(s):
    try:
        obj=json.loads(s,object_pairs_hook=unique,parse_float=D,parse_int=D,parse_constant=fail)
        return obj if type(obj) is dict else None
    except (ValueError,decimal.InvalidOperation):return None
def typed(v,t):
    return {"string":type(v) is str,"number":type(v) is D and v.is_finite(),"boolean":type(v) is bool}[t]
def valid(obj,fields):
    return obj is not None and obj.keys()==fields.keys() and all(typed(obj[k],t) for k,t in fields.items())
def nums(text):return [D(m.group().replace(",","")) for m in NUM.finditer(text)]
def truth(s):
    s=s.strip().lower()
    return True if s in TRUE else False if s in FALSE else None
def grounded(obj,fields,text):
    if not valid(obj,fields):return False
    values=nums(text)
    words=set(re.findall(r"\b[a-z]+(?: [a-z]+)?\b",text.lower())) | set(re.findall(r"\b[a-z]+\b",text.lower()))
    for k,t in fields.items():
        v=obj[k]
        if t=="string" and v not in re.sub(r"\s+"," ",text):return False
        if t=="number" and v not in values:return False
        if t=="boolean" and not(words&(TRUE if v else FALSE)):return False
    return True
def labeled(fields,text):
    out={}
    for k,t in fields.items():
        labels=[k.replace("_"," "),*ALIASES.get(k,[])]
        patt=r"^\s*(?:"+ "|".join(re.escape(x) for x in labels)+r")\s*(?::|\.{2,})\s*(.*?)\s*$"
        matches=re.findall(patt,text,re.I|re.M); vals=[]
        for raw in matches:
            if t=="string":v=raw
            elif t=="boolean":v=truth(raw)
            else:
                ns=nums(raw);v=ns[0] if len(ns)==1 else None
            if v is not None and v not in vals:vals.append(v)
        if len(vals)==1:out[k]=vals[0]
    return out
def eq(a,b):return type(a) is type(b) and a==b
def exact(a,b):return a is not None and a.keys()==b.keys() and all(eq(v,b[k]) for k,v in a.items())
def mutation(gold,fields,text):
    for k,t in fields.items():
        if t=="number": alt=next((x for x in nums(text) if x!=gold[k]),None)
        elif t=="string":alt=next((x.strip() for x in text.splitlines() if x.strip() and x.strip()!=gold[k]),None)
        else:continue
        if alt is not None:return {**gold,k:alt}
    return None
def main(source,directory):
    start=time.process_time(); rows=[json.loads(x,parse_int=D,parse_float=D) for x in source.read_text().splitlines()]
    records={};load=[]
    for line in (directory/"model.tsv").read_text().splitlines():
        p=line.split("\t")
        if p[0]=="LOAD":load=[float(x) for x in p[1:]];continue
        assert len(p)==7 and p[0] not in records
        records[p[0]]=dict(output=bytes.fromhex(p[2]).decode("utf8","replace"),input_tokens=int(p[1]),output_tokens=int(p[3]),stop=p[4],cpu=float(p[5]),wall=float(p[6]))
    stats={k:collections.Counter() for k in ("bare","skill","parser")}; details=[];corrupt=collections.Counter();reg=0
    for r in rows:
        schema,text=r["input"].split("\nTEXT:\n",1)
        fields=json.loads(schema.removeprefix("FIELDS: "))
        gold=r["expected"];assert valid(gold,fields),r["id"]
        p=labeled(fields,text); d={"id":r["id"],"fields":len(fields)}; flags={}
        for arm in ("bare","skill","parser"):
            s=stats[arm]; rec=records.get(r["id"]+"-"+arm)
            if arm=="parser":a=p
            else:a=parse(rec["output"]) if rec else None
            correct=exact(a,gold);flags[arm]=correct
            field_correct=sum(eq(a[k],gold[k]) for k in fields if a is not None and k in a)
            ground=grounded(a,fields,text); strong=valid(a,fields) and exact(a,p)
            s.update(dict(cases=1,exact=int(correct),fields=field_correct,total_fields=len(fields),well_typed=int(valid(a,fields)),grounded=int(ground),grounded_wrong=int(ground and not correct),strong=int(strong),strong_wrong=int(strong and not correct),strong_correct=int(strong and correct)))
            if rec and arm!="parser":
                s["cpu_s"]+=rec["cpu"];s["wall_s"]+=rec["wall"];s["input_tokens"]+=rec["input_tokens"];s["output_tokens"]+=rec["output_tokens"]
            d[arm]=dict(exact=correct,fields=field_correct,grounded=ground,strong=strong,output_sha256=hashlib.sha256(rec["output"].encode()).hexdigest() if rec else None,stop=rec["stop"] if rec else None)
        reg+=flags["bare"] and not flags["skill"]
        m=mutation(gold,fields,text)
        if m is not None:
            corrupt.update(dict(mutations=1,strict_rejected=int(not exact(m,gold)),grounded_accepted=int(grounded(m,fields,text)),strong_accepted=int(valid(m,fields) and exact(m,p))))
        k=next(iter(fields))
        corrupt["duplicate_rejected"]+=parse('{"x":1,"x":2}') is None
        wrong={**gold,k:None};corrupt["wrong_type_rejected"]+=not valid(wrong,fields)
        details.append(d)
    bare,skill=stats["bare"],stats["skill"];p=stats["parser"]
    gates=dict(skill_gain=skill["exact"]>=bare["exact"]+3,no_regression=reg==0,cpu=bool(bare["exact"] and skill["exact"] and skill["cpu_s"]/skill["exact"]<=1.5*bare["cpu_s"]/bare["exact"]),corruption=corrupt["mutations"]==corrupt["strict_rejected"] and corrupt["duplicate_rejected"]==len(rows) and corrupt["wrong_type_rejected"]==len(rows),strong_safe=skill["strong_wrong"]==0 and bare["strong_wrong"]==0,strong_coverage=skill["strong_correct"]>=7)
    report=dict(cases=len(rows),model_rows=len(records),load_cpu_wall=load,arms=stats,regressions=reg,controls=corrupt,gates=gates,details=details,audit_cpu_s=time.process_time()-start)
    (directory/"audit.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="details"},indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("out",type=Path);a=p.parse_args();main(a.source,a.out)
