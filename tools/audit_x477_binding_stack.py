"""Independent integer interpretation of typed frame streams and receipts."""
import hashlib
import json
import sys

def digest(x):
    return hashlib.sha256(json.dumps(x,separators=(",",":"),sort_keys=True).encode()).hexdigest()

def oracle(tape, cap, anchors, predicates, padding=0):
    stack=[]
    history=[]
    seen=set()
    roots=0
    for row in tape:
        if len(row)!=4 or any(type(v) is not int for v in row):
            return None
        op,ev,pr,arg=row
        out=[0]*6
        if op in (0,1):
            if len(stack)==cap or ev in seen or ev not in range(1,anchors+1) or pr not in range(1,predicates+1):
                return None
            if op==1:
                if not stack or arg!=0: return None
                subject=stack[-1][1]
            else:
                if arg not in range(1,anchors+1): return None
                subject=arg
            parent=stack[-1][0] if stack else 0
            roots += int(not stack)
            seen.add(ev)
            stack.append([ev,subject,set()])
            out=[ev,pr,subject,parent,0,0]
        elif op in (2,3):
            if not stack or ev or pr or arg not in range(1,anchors+1) or op in stack[-1][2]:
                return None
            stack[-1][2].add(op)
            out=[stack[-1][0],0,0,0,arg,op-1]
        elif op==4:
            if not stack or ev or pr or arg: return None
            stack.pop()
        else:
            return None
        history.append([len(stack),[[s[0],s[1]] for s in stack],out])
    if stack or roots!=1: return None
    history.extend([[0,[],[0]*6] for _ in range(padding)])
    return history

def audit(path):
    rows=json.load(open(path))
    n=bad=controls=0
    for r in rows:
        t=r["tape"]
        ref=oracle(t,r["cap"],r["anchors"],r["predicates"],r["padding"])
        assert (ref is not None)==r["admitted"]
        if ref is not None:
            want=digest(ref)
            for k,v in r["traces"].items():
                n+=1
                if v!=want: bad+=1
            for k,v in r.get("mutants",{}).items():
                assert v!=want, ("undetected",k)
                controls+=1
        else:
            assert not r["traces"]
    return {"rows":len(rows),"trace_checks":n,"wrong":bad,"mutant_checks":controls}

if __name__=="__main__":
    print(json.dumps(audit(sys.argv[1]),sort_keys=True))
