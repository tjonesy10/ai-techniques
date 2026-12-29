"""Frozen factual and arithmetic continuation fixtures; no model outcomes."""
import argparse,hashlib,json
from pathlib import Path
from tokenizers import Tokenizer

SOURCE_SHA="fac84340c1de7247670d91597a39bce05c82771efd93399581f83a825d1e3cda"
SOURCE_REV="9e13b8122d6cff388ad8419ca546e91e8ebc6aaf"
def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()
def ordered(seq,key,salt):
    return sorted(seq,key=lambda x:sha(salt+"|"+key(x)))
def cases(source_path, token_path):
    raw=source_path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA:raise ValueError("source changed")
    t=Tokenizer.from_file(str(token_path))
    def enc(s):return t.encode(s,add_special_tokens=False).ids
    def add(group,domain,kind,split,prefix,answers,gold,variant="clean"):
        ids=enc(prefix)
        opts=[]
        for ans in answers:
            joined=enc(prefix+ans)
            if joined[:-1]!=ids or len(joined)!=len(ids)+1:raise ValueError("not exact one-token extension")
            opts.append(joined[-1])
        if len(set(opts))!=len(opts) or gold not in answers:raise ValueError("invalid answer")
        if len(ids)>48:raise ValueError("token cap")
        return {"id":sha(group+"|"+variant)[:24],"group":group,"domain":domain,"kind":kind,
                "split":split,"variant":variant,"input_ids":ids,"candidate_ids":opts,
                "gold":opts[answers.index(gold)],"prefix":prefix,"answer":gold}
    d=json.loads(raw)
    d=[x for x in d if x["independent"] is True]
    caps=[x for x in d if len(x["capital"])==1 and len(enc(" "+x["capital"][0]))==1]
    caps=ordered(caps,lambda x:x["cca2"],"X504-capital")
    if len(caps)<40:raise ValueError("capital source groups")
    caps=caps[:40]; used={r["cca2"] for r in caps}
    cap_pool=sorted(set(" "+x["capital"][0] for x in d if len(x["capital"])==1 and len(enc(" "+x["capital"][0]))==1))
    regions=[" Africa"," Americas"," Asia"," Europe"]
    reg=[x for x in d if x["cca2"] not in used and " "+x["region"] in regions]
    reg=ordered(reg,lambda x:x["cca2"],"X504-region")[:40]
    result=[]
    for kind,cohort in [("capital",caps),("region",reg)]:
        if len(cohort)!=40:raise ValueError("factual source groups")
        for i,c in enumerate(cohort):
            group="country:"+c["cca2"]
            if kind=="capital":
                gold=" "+c["capital"][0]
                distractors=ordered([x for x in cap_pool if x!=gold],str,"X504-decoy|"+group)[:3]
                answers=ordered(distractors+[gold],str,"X504-order|"+group)
                prefix=f"The capital of {c['name']['common']} is"
            else:
                gold=" "+c["region"];answers=regions
                prefix=f"The geographic region of {c['name']['common']} is"
            result.append(add(group,"fact",kind,"dev" if i<16 else "heldout",prefix,answers,gold))
    for kind,op,pairs in [
      ("addition","+",[(a,b) for a in range(10) for b in range(a,10) if a+b<10]),
      ("subtraction","-",[(a,b) for b in range(10,40) for a in range(b,min(40,b+10))])]:
        # Addition unique unordered pairs; separate subtraction operands >=10.
        # Include reversed forms of pairs only if a new canonical group.
        if kind=="addition":
            # Add nonnegative 0..9 pairs, 30 canonical sums; need 40: use signed first operand for disjoint new pairs.
            pairs += [(-a,b) for a in range(1,10) for b in range(a,10)]
        pairs=ordered(pairs,lambda x:str(x),"X504-"+kind)[:40]
        if len(pairs)!=40:raise ValueError("math group count")
        for i,(a,b) in enumerate(pairs):
            gold=a+b if op=="+" else a-b
            if not 0<=gold<=9:raise ValueError("math gold")
            group=f"arith:{kind}:{a}:{b}"
            result.append(add(group,"math",kind,"dev" if i<16 else "heldout",f"{a} {op} {b} = ",list("0123456789"),str(gold)))
    # Context-interference controls: same held-out target with irrelevant known fact/arithmetic.
    # Not a separate independent group or claim of joint causal reasoning.
    for domain in ("fact","math"):
        subset=ordered([r for r in result if r["split"]=="heldout" and r["domain"]==domain],lambda r:r["group"],"X504-cross")[:12]
        for r in subset:
            prefix=("2 + 2 = 4. " if domain=="fact" else "The capital of France is Paris. ")+r["prefix"]
            ids=enc(prefix)
            for ans in r["candidate_ids"]:
                # Verify actual concatenation of answer token text.
                s=t.decode([ans],skip_special_tokens=False)
                if enc(prefix+s)!=ids+[ans]:raise ValueError("crossed token boundary")
            if len(ids)>48:raise ValueError("crossed token cap")
            result.append({**r,"id":sha(r["group"]+"|crossed")[:24],"prefix":prefix,"input_ids":ids,"variant":"crossed"})
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("countries",type=Path);p.add_argument("tokenizer",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    x=cases(a.countries,a.tokenizer)
    a.output.write_text(json.dumps(x,separators=(",",":"))+"\n")
    from collections import Counter
    print(Counter((r["split"],r["domain"],r["variant"],r["kind"]) for r in x))
