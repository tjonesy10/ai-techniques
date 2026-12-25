import random
# Facts, ordered literal conjunction -> head, fixed gold for q.
TEMPLATES=[
 ("fact",["q"],[],"supported"),
 ("refuted",["~q"],[],"refuted"),
 ("both",["q","~q"],[],"conflict"),
 ("unknown",["a"],[],"unknown"),
 ("chain",["a"],[("a","b"),("b","q")],"supported"),
 ("missing_conjunct",["a"],[(("a","b"),"q")],"unknown"),
 ("full_conjunction",["a","b"],[(("a","b"),"q")],"supported"),
 ("alternative",["a"],[("b","q"),("a","q")],"supported"),
 ("cycle",[],[("q","a"),("a","q")],"unknown"),
 ("seeded_cycle",["a"],[("q","a"),("a","q")],"supported"),
 ("derived_conflict",["a","b"],[("a","q"),("b","~q")],"conflict"),
 ("irrelevant_conflict",["a","~a"],[],"unknown"),
 ("no_closed_world",["a"],[("~b","q")],"unknown"),
 ("explicit_negative",["~b"],[("~b","q")],"supported"),
 ("negative_conjunction",["~a"],[(("~a","~b"),"~q")],"unknown"),
 ("mixed_evidence",["a","~b","~q"],[(("a","~b"),"q")],"conflict"),
]
def cases():
    for name,facts,rules,gold in TEMPLATES:
        for seed in range(8):
            prefix=f"{name}-{seed}-"
            def rename(lit):
                return ("~" if lit.startswith("~") else "")+prefix+lit.lstrip("~")
            fs=[dict(id=prefix+f"f{i}",literal=rename(l)) for i,l in enumerate([*facts,"d"])]
            rs=[dict(id=prefix+f"r{i}",premises=[rename(l) for l in (p if isinstance(p,tuple) else (p,))],head=rename(h))
                for i,(p,h) in enumerate([*rules,("d","e")])]
            rng=random.Random(seed)
            rng.shuffle(fs);rng.shuffle(rs)
            yield dict(id=f"{name}-{seed}",template=name,facts=fs,rules=rs,query=rename("q"),expected=gold)
