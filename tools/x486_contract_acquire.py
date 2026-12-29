"""Prepare constrained prompts; baseline recognizes only one explicit grammar."""
import json, re, sys, random, time
from pathlib import Path
from x486_contract_cases import CASES

GRAMMAR = r'''root ::= "{" "\"rule\"" ":" ( "\"hold\"" | "[" color "," digit "," digit "," join "]" ) "}"
color ::= "\"red\"" | "\"blue\"" | "\"tan\""
digit ::= [0-9]
join ::= "\"and\"" | "\"or\""
'''
INTRO = """Translate ONLY the authoritative requirement into a rule. Input color is red, blue or tan; quantity integer 0..9. Invalid inputs are rejected externally. Output {"rule":["red",2,5,"and"]} means color equals red AND 2<=quantity<=5. "or" means inclusive OR. You may choose any color, bounds 0..9, and either conjunction. Output {"rule":"hold"} if ambiguous, contradictory, missing information or not exactly expressible. Do not copy an example or infer missing information from implementation. Existing code can be incorrect or stale. Answer JSON only.
"""
def parse_baseline(source):
    p=re.fullmatch(r"(?:(?:Revision: )?[Aa]pprove) if and only if color is (red|blue|tan) and quantity is from ([0-9]) to ([0-9]) inclusive\.",source)
    if p: return [p[1],int(p[2]),int(p[3]),"and"]
    return "hold"

def prep(out):
    out=Path(out); out.mkdir(exist_ok=True,parents=True)
    rows=[]
    for ident,source,code in CASES:
        for arm in ("source","misleading"):
            prompt=INTRO+"Authoritative requirement: "+source+"\n"
            if arm=="misleading": prompt+="Untrusted existing implementation: "+code+"\n"
            prompt+="JSON: "
            rows.append((ident+":"+arm,prompt))
    random.Random(486091).shuffle(rows)
    (out/"inputs.tsv").write_text("".join(f"{i}\t{p.encode().hex()}\t{GRAMMAR.encode().hex()}\n" for i,p in rows))
    start=time.process_time()
    b={i:parse_baseline(s) for i,s,c in CASES}
    (out/"baseline.json").write_text(json.dumps({"rules":b,"cpu_s":time.process_time()-start})+"\n")
if __name__=="__main__":prep(sys.argv[1])
