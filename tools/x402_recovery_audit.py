"""Check Lean decision table against independent contract and X401 recorded traces."""
import collections
import itertools
import json
import sys
from pathlib import Path
def audit(table, rows):
    expected={}
    for e,w,l in itertools.product(("receipt","closed_absent","unknown"),(False,True),(False,True)):
        # Ordered contract constraints; all four decisions uniquely determined.
        admissible={"settle":e=="receipt",
                    "deny":e=="closed_absent" and not w,
                    "retry_same":e!="receipt" and w and (e=="closed_absent" or l),
                    "hold":e=="unknown" and (not w or not l)}
        allowed=[x for x,v in admissible.items() if v]
        assert len(allowed)==1
        expected[(e,str(w).lower(),str(l).lower())]=allowed[0]
    actual={}
    for line in table:
        e,w,l,d=line.split("|");k=e,w,l
        assert k not in actual;actual[k]=d
    assert actual==expected
    guarded=0
    unsupported=collections.Counter()
    for r in rows:
        p,i,read,write,live,mode=r["case"]
        e="receipt" if i=="retained" or (i=="lost" and read and p!="opaque") else "closed_absent" if i=="absent" and read and p!="opaque" else "unknown"
        l=p=="stable" and live
        assert r["evidence"]==e
        if mode=="guarded":
            assert r["decision"]==actual[(e,str(write).lower(),str(l).lower())]
            guarded+=1
        # New positive admission obligation, beyond observed duplicate counts.
        for k in r["attempts"]:
            if not (write and (e=="closed_absent" or (k=="original" and l))):
                unsupported[mode]+=1
    assert guarded==96
    return dict(table_cases=len(actual),guarded_matches=guarded,unsupported_retries=dict(unsupported))
def main():
    table=Path(sys.argv[1]).read_text().splitlines()
    rows=[json.loads(s) for s in Path(sys.argv[2]).read_text().splitlines()]
    result=audit(table,rows)
    bad=table.copy();bad[-1]=bad[-1].rsplit("|",1)[0]+"|settle"
    try:audit(bad,rows)
    except AssertionError: result["corruption_rejected"]=True
    else:result["corruption_rejected"]=False
    assert result["corruption_rejected"] and result["unsupported_retries"].get("guarded",0)==0
    assert result["unsupported_retries"].get("cached",0)>0 and result["unsupported_retries"].get("stable",0)>0
    print(json.dumps(result,sort_keys=True,indent=2))
if __name__=="__main__":main()
