"""Independent COGS source/role evaluator using token-stream parser and template index."""
import argparse
import collections
import hashlib
import json
from pathlib import Path


def load(path):
    return [line.split("\t") for line in Path(path).read_text().splitlines()]


def decode(sentence, logical):
    words = sentence.split()
    result = []
    anchors = {}
    for atom in logical.replace(" ; ", " AND ").split(" AND "):
        tokens = atom.split()
        star = tokens[0] == "*"
        if star:
            tokens.pop(0)
        i = tokens.index("(")
        labels = tuple(tokens[:i:2])
        if tokens[i+1:i+3] != ["x","_"]:
            raise ValueError
        head = int(tokens[i+3])
        if not 0 <= head < len(words):
            raise ValueError
        role = labels[1:]
        if not role and tokens[i+4:] != [")"]:
            raise ValueError
        kind = "V" if len(role)==1 and role[0] in ("agent","theme","recipient","xcomp","ccomp") else "N"
        pos = [(False,head)]
        bindings = [(head,(kind,labels[0]))]
        if role:
            if tokens[i+4] != ",":
                raise ValueError
            rest = tokens[i+5:-1]
            if len(rest)==3 and rest[:2]==["x","_"]:
                j = int(rest[2])
                if not 0 <= j < len(words):
                    raise ValueError
                pos.append((False,j))
            elif len(rest)==1 and words.count(rest[0])==1:
                j=words.index(rest[0])
                pos.append((True,j))
                bindings.append((j,("C",rest[0])))
            else:
                raise ValueError
        for j,val in bindings:
            if j in anchors and anchors[j]!=val:
                raise ValueError
            anchors[j]=val
        result.append((star,role,tuple(pos)))
    return frozenset(result), anchors


def make_index(train):
    labels=collections.defaultdict(set)
    decoded=[]
    for text,target,_ in train:
        try:
            form, anchors=decode(text,target)
        except (ValueError,IndexError):
            continue
        words=text.split()
        for j,pair in anchors.items():
            labels[words[j]].add(pair)
        decoded.append((words,form,anchors))
    lex={k:next(iter(v)) for k,v in labels.items() if len(v)==1}
    maps=[collections.defaultdict(set),collections.defaultdict(set)]
    def keys(words):
        return tuple(lex[w][0] if w in lex else w for w in words), tuple(lex[w][1] if w in lex and lex[w][0]=="V" else lex[w][0] if w in lex else w for w in words)
    for words,form,anchors in decoded:
        if anchors!={i:lex[w] for i,w in enumerate(words) if w in lex}:
            continue
        for mapping,key in zip(maps,keys(words)):
            mapping[key].add(form)
    return lex,maps,keys


def render(words,lex,forms):
    if len(forms)!=1:
        return None
    out=[]
    for star,role,pairs in next(iter(forms)):
        p=lex.get(words[pairs[0][1]])
        if p is None:
            return None
        if any(c and (lex.get(words[j], ("",))[0]!="C" or words.count(words[j])!=1) for c,j in pairs):
            return None
        args=[words[j] if c else f"x _ {j}" for c,j in pairs]
        out.append(("* " if star else "")+" . ".join((p[1],*role))+" ( "+" , ".join(args)+" )")
    return sorted(out)


def audit(train_path,eval_path,report):
    lex,maps,keys=make_index(load(train_path))
    assert (len(lex),len(maps[0]),len(maps[1]))==(report["lexicon"],report["pooled"],report["specific"])
    counts=collections.defaultdict(collections.Counter)
    mutations=collections.Counter()
    assert len(report["traces"])==len(load(eval_path))
    for index,((text,target,category),receipt) in enumerate(zip(load(eval_path),report["traces"])):
        assert receipt["index"]==index and receipt["category"]==category
        assert receipt["sha"]==hashlib.sha256(text.encode()).hexdigest()
        words=text.split()
        a,b=keys(words)
        pooled,specific=maps[0].get(a,set()),maps[1].get(b,set())
        expected={"pooled":render(words,lex,pooled),"specific":render(words,lex,specific),"cascade":render(words,lex,specific or pooled)}
        gold=sorted(target.replace(" ; "," AND ").split(" AND "))
        for name,value in expected.items():
            match="held" if value is None else "exact" if value==gold else "wrong"
            assert receipt["matches"][name]==match
            assert receipt["candidate_digest"][name]==hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
            counts[category,name]["n"]+=1
            counts[category,name][match]+=1
        # Contrastive edits preserve anonymous structure but change meaning.
        # Disjoint lexical substitutions and argument swaps, not invented gold readings.
        if expected["cascade"]==gold:
            for j,atom in enumerate(gold):
                t=atom.split()
                if "." in t and any(r in t for r in ("agent","theme","recipient")):
                    altered=list(gold)
                    altered[j]=atom.replace(" . ","_WRONG . ",1)
                    assert sorted(altered)!=gold
                    mutations["predicate"]+=1
                    # Role label change (may duplicate a role but never counts as exact).
                    altered[j]=atom.replace(" . agent ", " . theme ") if " . agent " in atom else atom.replace(" . theme ", " . agent ") if " . theme " in atom else atom.replace(" . recipient ", " . agent ")
                    assert sorted(altered)!=gold
                    mutations["role"]+=1
                    break
            role_atoms=[(j,x) for j,x in enumerate(gold) if " . agent " in x or " . theme " in x]
            for j,x in role_atoms:
                for k,y in role_atoms:
                    if j>=k or x.split(" , ")[0]==y.split(" , ")[0] or x.split(" , ")[-1]==y.split(" , ")[-1]:
                        continue
                    if x.split(" ( ")[-1].split(" , ")[0]!=y.split(" ( ")[-1].split(" , ")[0]:
                        continue
                    altered=list(gold)
                    altered[j]=x.split(" , ")[0]+" , "+y.split(" , ")[-1]
                    altered[k]=y.split(" , ")[0]+" , "+x.split(" , ")[-1]
                    assert sorted(altered)!=gold
                    mutations["binding"]+=1
                    break
                else:
                    continue
                break
    assert {f"{k[0]}:{k[1]}":dict(v) for k,v in sorted(counts.items())}==report["counts"]
    return {"verified":len(report["traces"]),"mutations_rejected":dict(mutations),"all_match":True}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("train");p.add_argument("eval");p.add_argument("report");p.add_argument("output")
    a=p.parse_args()
    r=json.loads(Path(a.report).read_text())
    Path(a.output).write_text(json.dumps(audit(a.train,a.eval,r),sort_keys=True)+"\n")
