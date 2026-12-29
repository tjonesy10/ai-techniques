"""Synthetic source version fixtures; no numerical runtime imports."""
import random

SEEDS=(485041,485042,485043)
FAMILIES=("threshold","and","xor","negated")
def histories():
    for seed in SEEDS:
        for family in FAMILIES:
            rng=random.Random(f"{seed}/{family}")
            order=list(range(4));rng.shuffle(order)
            c,n,l,r=(order.index(i) for i in range(4))
            for rev in (1,2):
                if family=="threshold":pred=[["threshold",n,4+rev,False],["cat",c,"red",False]];logic="single"
                elif family=="and":pred=[["cat",c,("red","blue")[rev-1],False],["threshold",n,4+rev,False]];logic="and"
                elif family=="xor":pred=[["has",l,("-", "_")[rev-1],False],["suffix",r,("Q","Z")[rev-1],False]];logic="xor"
                else:pred=[["suffix",l,("Q","Z")[rev-1],True],["threshold",n,4+rev,False]];logic="and"
                branches=[["upper",l],["join",r,l]] if rev==1 else [["lower",r],["id",l]]
                spec={"types":["citt"[i] for i in order],"predicates":pred,"logic":logic,"branches":branches,"source_revision":rev}
                def raw(cat,num,a,b):
                    vals=(cat,num,a,b);return [vals[i] for i in order]
                rows=[]
                for j in range(36):
                    k=(0,1,8,31,64,128)[j%6]
                    m=(128,64,31,8,1,0)[j%6]
                    def word(length,marker):return "".join(rng.choices("aBZ09_-Qz\x00",k=length-1))+marker if length else ""
                    rows.append(raw(("red","tan","blue")[(j//6)%3],(j*7+rev)%16,word(k,("Q","Z","a","-")[j%4]),word(m,("a","Q","Z","_")[(j//3)%4])))
                rows.extend([raw("gold",2,"a","b"),raw("red",2,"é","b"),raw("red",2,"a"*129,"b"),raw("red",16,"a","b")])
                yield f"{seed}:{family}",spec,rows

