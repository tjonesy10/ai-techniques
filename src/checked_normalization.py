"""Narrow text normalization with an independently replayable transformation receipt."""
import hashlib,re

VERSION=1
FORBIDDEN={"some","most","probably","possibly","maybe","unless","except","or","may","might","could","usually","sometimes","necessarily"}
CONTRACTIONS={"isn't":"is not","aren't":"are not","doesn't":"does not","don't":"do not"}


def sha(text):return hashlib.sha256(text.encode()).hexdigest()


def segments(text):
    fields=" ".join(text.lower().replace("’","'").split()).split(" $query$ ")
    if len(fields)!=2:raise ValueError("delimiter")
    body,q=fields
    if any(token in FORBIDDEN for token in re.findall(r"[a-z]+",text.lower())):
        raise ValueError("unsupported operator")
    return [s.strip() for s in body.split(".") if s.strip()],q.rstrip(".").strip()


def normalize(text):
    sentences,query=segments(text)
    output=[];operations=[]
    for i,line in enumerate(sentences+[query],1):
        ops=[]
        expanded=re.sub(r"\b(?:isn't|aren't|doesn't|don't)\b",lambda m:CONTRACTIONS[m[0]],line)
        if expanded!=line:ops.append("contraction")
        line=expanded
        if i<=len(sentences):
            if line.startswith("whenever "):
                clauses=line.removeprefix("whenever ").split(", ")
                if len(clauses)!=2 or not all(clauses):raise ValueError("whenever syntax")
                line="if "+clauses[0]+" then "+clauses[1];ops.append("whenever")
            elif ", if " in line:
                clauses=line.split(", if ")
                if len(clauses)!=2 or not all(clauses):raise ValueError("postfix syntax")
                line="if "+clauses[1]+" then "+clauses[0];ops.append("postfix")
        output.append(line)
        operations.append([i if i<=len(sentences) else 0,ops])
    target=". ".join(output[:-1])+" $query$ "+output[-1]+"."
    receipt={"version":VERSION,"source_sha":sha(text),"target_sha":sha(target),"operations":operations}
    return target,receipt


def verify_normalization(source,target,receipt):
    """Replay the small transformations without using normalize() or its segment parser."""
    if type(receipt) is not dict or set(receipt)!={"version","source_sha","target_sha","operations"}:
        return False
    if type(receipt["version"]) is not int or receipt["version"]!=VERSION or receipt["source_sha"]!=sha(source) or receipt["target_sha"]!=sha(target):
        return False
    text=" ".join(source.casefold().replace("’","'").split())
    if set(re.findall(r"[a-z]+",text))&FORBIDDEN:return False
    boundary=text.split(" $query$ ")
    if len(boundary)!=2:return False
    body,q=boundary
    source_rows=[s.strip() for s in body.split(".") if s.strip()]+[q.rstrip(".").strip()]
    rebuilt=[];operations=[]
    for i,s in enumerate(source_rows,1):
        ops=[]
        words=s.split(" ");new=[]
        for word in words:
            # Contractions only become two tokens; punctuation may follow at the
            # end of a clause, not within an apostrophe token.
            tail="," if word.endswith(",") else ""
            core=word[:-1] if tail else word
            if core in CONTRACTIONS:
                new.append(CONTRACTIONS[core]+tail);ops=["contraction"]
            else:new.append(word)
        converted=" ".join(new)
        if i<len(source_rows):
            if converted.startswith("whenever "):
                a,sep,b=converted[9:].partition(", ")
                if not sep or not a or not b or ", " in b:return False
                converted=f"if {a} then {b}";ops.append("whenever")
            elif ", if " in converted:
                b,sep,a=converted.partition(", if ")
                if not sep or not a or not b or ", if " in a:return False
                converted=f"if {a} then {b}";ops.append("postfix")
        operations.append([i if i<len(source_rows) else 0,ops])
        rebuilt.append(converted)
    return receipt["operations"]==operations and target==". ".join(rebuilt[:-1])+" $query$ "+rebuilt[-1]+"."


def lossy_baseline(text):
    """Negative control: over-eager rewriting discards semantic operators."""
    t=text.lower()
    t=t.replace("probably, ","").replace("possibly, ","")
    t=t.replace(". some people are blue","").replace(". most people are blue","")
    q=t.split(" $query$ ")
    if len(q)==2:
        q[1]=q[1].split(" unless ")[0].split(" or ")[0]
        t=" $query$ ".join(q)
    # Reuse exact normalizer after the deliberately invalid deletion.
    return normalize(t)[0]
