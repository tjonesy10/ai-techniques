"""New synthetic source fixtures; not visible to candidate except via authority."""
import hashlib, json, random
COLORS=("red","blue","tan")
ROWS=tuple((c,n) for c in COLORS for n in range(10))
DOMAIN="colors:red,blue,tan;integer:0..9:v1"
SEEDS=(487031,487032,487033)
def digest(o):
    return hashlib.sha256(json.dumps(o,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def ordinary_set(rule):
    c,a,b,j=rule
    x={(c,n) for n in range(10)}
    y={(q,n) for q in COLORS for n in range(a,b+1)}
    return x&y if j=="and" else x|y
def sources():
    family=set(frozenset(ordinary_set((c,a,b,j))) for c in COLORS for a in range(10) for b in range(a,10) for j in ("and","or"))
    for seed in SEEDS:
        rng=random.Random(seed)
        for h in range(40):
            typ=("ordinary" if h<16 else "exception" if h<24 else "xor" if h<32 else "unknown" if h<36 else "conflict")
            prior=None
            for rev in (1,2):
                while True:
                    c=rng.choice(COLORS);a=rng.randrange(0,9);b=rng.randrange(a,10)
                    j=rng.choice(("and","or"))
                    rule=(c,a,b,j)
                    if (a,b)==(0,9) or rule==prior:continue
                    if prior is not None and ordinary_set(rule)==ordinary_set(prior):continue
                    if typ=="exception":
                        possible=[row for row in ROWS if frozenset(ordinary_set(rule)^{row}) not in family]
                        if not possible:continue
                        flip=rng.choice(possible)
                    else:flip=None
                    if typ=="xor" and frozenset({(c,n) for n in range(10)} ^ {(q,n) for q in COLORS for n in range(a,b+1)}) in family:continue
                    break
                s=dict(id=f"{seed}:{h}:{rev}",type=typ,revision=rev,base=rule,flip=flip)
                source_hash=digest(s)
                if prior is None:
                    hint=((COLORS[(COLORS.index(c)+1)%3]),a,b,j)
                else:hint=prior
                yield s,source_hash,hint
                prior=rule
