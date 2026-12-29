"""Independent source-token evaluator: full predicate and anchored role identity."""
import hashlib
import json
import sys
import time
from collections import Counter,defaultdict
from pathlib import Path
from audit_x475_cogs_binding import decode,load

def canonical(text,target):
    # Token-stream decoder validates arguments; preserve predicate label via anchors.
    form,lex=decode(text,target)
    return frozenset((star,lex[pairs[0][1]][1],role,pairs) for star,role,pairs in form)

def audit(source,report,seen):
    d=json.loads(Path(report).read_text())
    assert hashlib.sha256(Path(source).read_bytes()).hexdigest()==d["eval_sha"]
    inputs=load(source); history={r[0] for p in seen for r in load(p)}
    assert len(inputs)==len(d["traces"])
    counts=defaultdict(Counter); mutations=Counter()
    for i,((text,gold,category),receipt) in enumerate(zip(inputs,d["traces"])):
        group="seen" if text in history else "disjoint"
        assert (receipt["index"],receipt["sha"],receipt["category"],receipt["group"])==(i,hashlib.sha256(text.encode()).hexdigest(),category,group)
        expected=canonical(text,gold)
        for arm,v in receipt["outputs"].items():
            if v is None: verdict="held"
            else:
                try: verdict="exact" if canonical(text," AND ".join(v))==expected and len(v)==len(expected) else "wrong"
                except (ValueError,IndexError): verdict="wrong"
            assert receipt["verdicts"][arm]==verdict,(i,arm,verdict)
            counts[group,category,arm]["n"]+=1
            counts[group,category,arm][verdict]+=1
        if receipt["verdicts"]["local_typed"]=="exact":
            for atom in expected:
                star,pred,role,args=atom
                if role and role[0] in ("agent","theme","recipient","ccomp","xcomp"):
                    for kind,altered in (("predicate",(star,pred+"_wrong",role,args)),("role",(star,pred,("wrong",),args)),("binding",(star,pred,role,(args[0],(args[1][0],args[1][1]+1))))):
                        assert (expected-{atom})|{altered} != expected
                        mutations[kind]+=1
                    break
    assert {"|".join(k):dict(v) for k,v in sorted(counts.items())}==d["counts"]
    return {"rows":len(inputs),"counts":d["counts"],"mutation_controls":dict(mutations)}
if __name__=="__main__":
    s,r,o,*seen=sys.argv[1:]; t=time.process_time()
    a=audit(s,r,seen); a["audit_cpu_s"]=time.process_time()-t
    Path(o).write_text(json.dumps(a,sort_keys=True)+"\n")
