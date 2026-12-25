"""Pre-authored family profiles; variants change only ordering/identity."""
import random

def cases():
    for family in ("chain","shortcut","parallel","irrelevant_cycle","fork_join","given","unreachable"):
        for length in range(4,8):
            facts=["a"];rules=[]
            def add(p,h):rules.append((list(p) if isinstance(p,tuple) else [p],h))
            def chain(start,end,prefix,n):
                x=start
                for i in range(n):
                    y=end if i==n-1 else f"{prefix}{i}"
                    add(x,y);x=y
            if family=="fork_join":
                chain("a","p","c",length-3)
                add("p","u");add("p","v");add(("u","v"),"q")
                expected=[length-1,length,length,1,1]
            else:
                chain("a","q","c",length)
                expected=[length,length,length,1,1]
                if family=="shortcut":
                    add("a","q");expected=[1,1,0,1,2]
                elif family=="parallel":
                    chain("a","q","d",length);expected=[length,length,0,1,2]
                elif family=="irrelevant_cycle":
                    facts.append("x");add("x","y");add("y","x")
                elif family=="given":
                    facts.append("q");expected=[0,0,0,0,1]
                elif family=="unreachable":
                    facts=["x"];expected=[None,None,0,0,0]
            for seed in range(4):
                prefix=f"{family}-{length}-{seed}:"
                fs=[{"id":prefix+f"f{i}","literal":prefix+l} for i,l in enumerate(facts)]
                rs=[{"id":prefix+f"r{i}","premises":[prefix+p for p in ps],"head":prefix+h} for i,(ps,h) in enumerate(rules)]
                rng=random.Random(seed);rng.shuffle(fs);rng.shuffle(rs)
                yield {"id":prefix,"family":family,"nominal":length,"facts":fs,"rules":rs,"query":prefix+"q",
                       "gold":{"depth":expected[0],"size":expected[1],"mandatory_rule_count":expected[2],
                               "mandatory_fact_count":expected[3],"minimal_rule_sets":expected[4]}}
