"""Label-blind repair and finite grounding of a bounded RuleTaker grammar."""
from dataclasses import dataclass
import re
from src.external_logic import dimacs

MAX_VARIABLES = 512
VERBS = {"chase","eat","like","need","see","visit"}
VARIABLE = "@x"


def repair_final_query_header(text):
    """Strictly allow a newly introduced final unit variable beyond the header.

    Preserve every clause and sign. Reject any malformed base-theory literal,
    query shape, size or count instead of guessing corrections.
    """
    lines=text.strip().splitlines()
    if not lines:
        raise ValueError("empty DIMACS")
    h=lines[0].split()
    if len(h)!=4 or h[:2]!=["p","cnf"]:
        raise ValueError("header")
    n,k=map(int,h[2:])
    if not 0<=n<=MAX_VARIABLES or k!=len(lines)-1 or k<1:
        raise ValueError("header size/count")
    q=lines[-1].split()
    if len(q)!=2 or q[-1]!="0":
        raise ValueError("query shape")
    literal=int(q[0])
    if not 0<abs(literal)<=MAX_VARIABLES:
        raise ValueError("query bound")
    # Reuse strict validator for base clauses by giving them a synthetic
    # in-range final unit, then repair only the original header.
    for line in lines[1:-1]:
        toks=list(map(int,line.split()))
        if not toks or toks[-1]!=0 or any(not x or abs(x)>n for x in toks[:-1]):
            raise ValueError("base literal bound")
    effective=max(n,abs(literal))
    fixed="\n".join([f"p cnf {effective} {k}",*lines[1:]])
    nn,cs,q=dimacs(fixed)
    return nn,cs,q,n


@dataclass(frozen=True)
class Atom:
    predicate: str
    args: tuple[str,...]
    positive: bool


def subject(raw):
    raw=raw.removeprefix("the ")
    if raw in {"someone","something","they","it"}:
        return VARIABLE
    if not re.fullmatch(r"[a-z_]+",raw):
        raise ValueError("subject")
    return raw


def predicate_verb(raw):
    for v in VERBS:
        if raw in {v,v+"s",v+"es"}:
            return v
    raise ValueError("verb")


def parse_atom(text, previous=None):
    text=text.strip()
    a=re.fullmatch(r"((?:the )?[a-z_]+) (?:is|are) (not )?([a-z]+)",text)
    if a:
        return Atom(a[3],(subject(a[1]),),not bool(a[2]))
    a=re.fullmatch(r"((?:the )?[a-z_]+) (does not |do not )?([a-z]+) ((?:the )?[a-z_]+)",text)
    if a:
        obj=subject(a[4])
        if obj==VARIABLE:
            raise ValueError("variable object unsupported")
        return Atom(predicate_verb(a[3]),(subject(a[1]),obj),not bool(a[2]))
    a=re.fullmatch(r"(not )?([a-z]+)",text)
    if a and previous and len(previous.args)==1:
        return Atom(a[2],previous.args,not bool(a[1]))
    raise ValueError("atom syntax")


def parse_context(context):
    fields=context.lower().strip().split(" $query$ ")
    if len(fields)!=2:
        raise ValueError("query delimiter")
    body,qtext=fields
    query=parse_atom(qtext.rstrip("."))
    if VARIABLE in query.args:
        raise ValueError("non-ground query")
    rules=[]
    for text in body.split("."):
        s=" ".join(text.split())
        if not s:
            continue
        if s.startswith("if "):
            halves=s[3:].split(" then ")
            if len(halves)!=2:
                raise ValueError("conditional")
            a=[]
            for part in halves[0].split(" and "):
                a.append(parse_atom(part,a[-1] if a else None))
            if not 1<=len(a)<=2:
                raise ValueError("antecedent count")
            head=parse_atom(halves[1])
            universal=halves[0].startswith(("someone ","something "))
            atoms=(*a,head)
            if (any(VARIABLE in x.args for x in atoms))!=universal:
                raise ValueError("unbound variable")
            rules.append((tuple(a),head,universal))
            continue
        a=re.fullmatch(r"(?:all )?(not )?([a-z]+)(?:, (not )?([a-z]+))? (?:people|things) are (not )?([a-z]+)",s)
        if a:
            premises=[Atom(a[2],(VARIABLE,),not bool(a[1]))]
            if a[4]:
                premises.append(Atom(a[4],(VARIABLE,),not bool(a[3])))
            rules.append((tuple(premises),Atom(a[6],(VARIABLE,),not bool(a[5])),True))
            continue
        head=parse_atom(s)
        if VARIABLE in head.args:
            raise ValueError("unbound fact")
        rules.append(((),head,False))
    constants=sorted({a for pre,head,_ in rules for x in (*pre,head) for a in x.args if a!=VARIABLE}|set(query.args))
    if not constants:
        raise ValueError("empty domain")
    return tuple(rules),query,tuple(constants)


def compile_rule_context(context):
    """No identity, functions, existential quantifiers, or variable object.

    For this universal relational/unary fragment, grounding every named constant
    suffices: a satisfying assignment extends to a finite model on those constants.
    Distinct-name model suffices for existence; no equality constraints are present.
    """
    rules,query,constants=parse_context(context)
    ids={}
    def lit(atom,constant=None):
        key=(atom.predicate,tuple(constant if a==VARIABLE else a for a in atom.args))
        if key not in ids: ids[key]=len(ids)+1
        return ids[key] if atom.positive else -ids[key]
    clauses=[]
    for pre,head,universal in rules:
        for c in constants if universal else (None,):
            clauses.append(tuple(-lit(a,c) for a in pre)+(lit(head,c),))
    q=lit(query)
    if len(ids)>MAX_VARIABLES:
        raise ValueError("ground variable bound")
    return len(ids),tuple(clauses),q
