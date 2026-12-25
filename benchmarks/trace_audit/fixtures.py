"""Pre-authored traces; step tuple is (claim, cites, gold verdict)."""
import random

# Shared world per fixture unless overridden: a, b, explicit not z; a -> p, p & b -> q.
STANDARD=({"fa":"a","fb":"b","fz":"~z"},{"rp":(["a"],"p"),"rq":(["p","b"],"q")})
TEMPLATES=[
 ("correct",STANDARD,[("p",["fa","rp"],"accepted"),("q",["s0","fb","rq"],"accepted")],"q"),
 ("jump",STANDARD,[("p",["fb","rp"],"jump"),("q",["fa","rp","fb","rq"],"accepted")],"q"),
 ("missing_conjunct",STANDARD,[("p",["fa","rp"],"accepted"),("q",["s0","rq"],"jump")],"q"),
 ("wrong_then_correct",STANDARD,[("x",["fa"],"unknown"),("q",["fa","rp","fb","rq"],"accepted")],"q"),
 ("refutation",STANDARD,[("z",["fz"],"refuted"),("~z",["fz"],"accepted")],"~z"),
 ("conflict",({"fa":"a","fx":"~a"},{}),[("a",["fa"],"conflict")],"a"),
 ("future",STANDARD,[("q",["s1","fb","rq"],"invalid_reference"),("p",["fa","rp"],"accepted"),("q",["s1","fb","rq"],"accepted")],"q"),
 ("rejected_prior",STANDARD,[("p",["fb"],"jump"),("q",["s0","fb","rq"],"invalid_reference")],"q"),
 ("recover",STANDARD,[("p",["fb"],"jump"),("p",["fa","rp"],"accepted"),("q",["s1","fb","rq"],"accepted")],"q"),
 ("irrelevant_rule",STANDARD,[("q",["fa","fb","rp"],"jump")],"q"),
 ("cycle",({"fa":"a"},{"rx":(["y"],"x"),"ry":(["x"],"y")}),[("x",["rx","ry"],"unknown")],"x"),
 ("negative_fact",STANDARD,[("~z",["fz"],"accepted")],"~z"),
]
def cases():
    for name,(facts,rules),steps,query in TEMPLATES:
        for seed in range(8):
            prefix=f"{name}-{seed}:"
            rename=lambda lit: ("~" if lit.startswith("~") else "")+prefix+lit.removeprefix("~")
            fs=[{"id":prefix+k,"literal":rename(v)} for k,v in facts.items()]
            rs=[{"id":prefix+k,"premises":[rename(p) for p in ps],"head":rename(h)} for k,(ps,h) in rules.items()]
            rng=random.Random(seed);rng.shuffle(fs);rng.shuffle(rs)
            trace=[{"id":prefix+f"s{i}","claim":rename(claim),"cites":[prefix+c for c in cites]} for i,(claim,cites,_) in enumerate(steps)]
            yield {"id":prefix,"facts":fs,"rules":rs,"trace":trace,"query":rename(query),"gold":[v for _,_,v in steps]}
