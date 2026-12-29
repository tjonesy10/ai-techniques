"""Create source-bound nested-CP stress variants from untouched COGS test rows."""
import re
import sys
from pathlib import Path
from audit_x475_cogs_binding import decode
NAMES=("Liam","Emma","James","Olivia","Ava","Sophia","Noah","Mila","Hazel","Charlotte","Lucas","Evelyn")
DEPTHS=(1,4,8)

def variants(text,target):
    src=text.split()
    try:
        _,anchors=decode(text,target)
        root=min(i for i,(kind,_) in anchors.items() if kind=="V")
    except (ValueError,IndexError):
        return
    names=[n for n in NAMES if n not in src]
    if len(names)<max(DEPTHS): return
    for depth in DEPTHS:
        prefix=[]; atoms=[]
        # Prefix event is separately constructed from a known sentential-complement frame.
        for j,n in enumerate(names[:depth]):
            prefix.extend([n,"liked","that"])
            h=3*j+1
            child=h+3 if j+1<depth else 3*depth+root
            atoms.extend([f"like . agent ( x _ {h} , {n} )",f"like . ccomp ( x _ {h} , x _ {child} )"])
        shifted=re.sub(r"x _ (\d+)",lambda m:f"x _ {int(m[1])+3*depth}",target)
        yield " ".join(prefix+src)," AND ".join(atoms)+" AND "+shifted,f"nested_cp_{depth}"

if __name__=="__main__":
    from x475_cogs_binding import rows
    source,output,*seen=sys.argv[1:]
    excluded={r[0] for p in seen for r in rows(p)}
    initial=rows(source)
    from collections import Counter
    excluded.update(k for k,v in Counter(r[0] for r in initial).items() if v>1)
    out=[]
    for text,target,_ in initial:
        if text in excluded: continue
        for v in variants(text,target):
            if v[0] in excluded: continue
            excluded.add(v[0]); out.append(v)
    Path(output).write_text("".join("\t".join(v)+"\n" for v in out))
