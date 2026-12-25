"""Small auditable Boolean solver and restricted single-entity RuleTaker compiler."""
from collections import Counter
import re


def dimacs(text):
    lines=text.strip().splitlines()
    h=lines[0].split()
    if len(h)!=4 or h[:2]!=["p","cnf"]:
        raise ValueError("header")
    n,k=map(int,h[2:])
    clauses=[]
    for line in lines[1:]:
        tokens=list(map(int,line.split()))
        if not tokens or tokens[-1]!=0 or any(not x or abs(x)>n for x in tokens[:-1]):
            raise ValueError("literal")
        clauses.append(tuple(dict.fromkeys(tokens[:-1])))
    if len(clauses)!=k or not clauses or len(clauses[-1])!=1:
        raise ValueError("clause count/query")
    return n,tuple(clauses[:-1]),clauses[-1][0]


def simplify(clauses, assignment):
    out=[]
    for c in clauses:
        if any(assignment.get(abs(x)) == (x>0) for x in c):
            continue
        out.append(tuple(x for x in c if abs(x) not in assignment))
    return tuple(out)


def propagate(clauses, assignment):
    assignment=dict(assignment)
    while True:
        remaining=simplify(clauses,assignment)
        if () in remaining:
            return remaining,assignment,False
        units=[c[0] for c in remaining if len(c)==1]
        if not units:
            return remaining,assignment,True
        for lit in units:
            if abs(lit) in assignment and assignment[abs(lit)]!=(lit>0):
                return ((),),assignment,False
            assignment[abs(lit)]=lit>0


def witness(clauses, assignment):
    return all(any(assignment.get(abs(x))==(x>0) for x in c) for c in clauses)


def cheap(n,clauses):
    """Return certified SAT assignment, unit contradiction, or unresolved."""
    _,assignment,ok=propagate(clauses,{})
    if not ok:
        return False,None
    for default in (False,True):
        full={v:assignment.get(v,default) for v in range(1,n+1)}
        if witness(clauses,full):
            return True,full
    return None,None


def solve(n,clauses,limit=100000):
    nodes=0
    def visit(assignment):
        nonlocal nodes
        nodes+=1
        if nodes>limit:
            raise TimeoutError("DPLL node cap")
        remaining,assign,ok=propagate(clauses,assignment)
        if not ok:
            return None
        if not remaining:
            return {v:assign.get(v,False) for v in range(1,n+1)}
        count=Counter(abs(lit) for c in remaining for lit in c)
        v=min(count,key=lambda v:(-count[v],v))
        for val in (False,True):
            ans=visit(dict(assign,**{})|{v:val})
            if ans is not None:
                return ans
        return None
    ans=visit({})
    return ans is not None,ans,nodes


def classification(pair):
    if pair==(False,True):
        return "true"  # pair is (theory + not query, theory + query)
    if pair==(True,False):
        return "false"
    if pair==(True,True):
        return "unknown"
    return "inconsistent"


def compile_single_entity(context):
    """Strict grammar for the unary single-entity challenge, not unrestricted English.

    Some rules are quantified; with one named constant, all universal clauses must
    hold on it, and any model on it supplies a singleton model of the theory.
    Reject other entity/predicate syntax rather than treating it as propositional.
    """
    fields=context.lower().strip().split(" $query$ ")
    if len(fields)!=2:
        raise ValueError("delimiter")
    body, query=fields
    q=re.fullmatch(r"(?:the )?([a-z_]+) is (not )?([a-z]+)\.?"," ".join(query.split()))
    if not q:
        raise ValueError("query grammar")
    person=q[1]
    names={}
    def lit(not_,pred):
        if pred not in names:
            names[pred]=len(names)+1
        return (-1 if not_ else 1)*names[pred]
    query_lit=lit(q[2],q[3])
    # Accept only that entity, 'something' as universally quantified single subject,
    # and 'it' as its consequent pronoun. Bare repeated adjectives use same subject.
    entity=rf"(?:the {re.escape(person)}|{re.escape(person)})"
    left=rf"(?:{entity}|something)"
    right=rf"(?:{entity}|it)"
    clause=[]
    for sentence in body.split("."):
        s=" ".join(sentence.split())
        if not s:
            continue
        a=re.fullmatch(rf"if ({left}) is (not )?([a-z]+)(?: and (?:(?:{left}) is )?(not )?([a-z]+))? then ({right}) is (not )?([a-z]+)",s)
        if a:
            if a[1]=="something" and a[6]!="it" or a[1]!="something" and a[6]=="it":
                raise ValueError("mixed scope")
            c=[-lit(a[2],a[3])]
            if a[5]:
                c.append(-lit(a[4],a[5]))
            c.append(lit(a[7],a[8]))
            clause.append(tuple(c))
            continue
        # 'All cold things...', 'Blue, white things...'
        a=re.fullmatch(r"(?:all )?(not )?([a-z]+)(?:, (not )?([a-z]+))? things are (not )?([a-z]+)",s)
        if a:
            c=[-lit(a[1],a[2])]
            if a[4]:
                c.append(-lit(a[3],a[4]))
            c.append(lit(a[5],a[6]))
            clause.append(tuple(c))
            continue
        a=re.fullmatch(rf"{entity} is (not )?([a-z]+)",s)
        if a:
            clause.append((lit(a[1],a[2]),))
            continue
        raise ValueError("unsupported sentence: "+s[:100])
    return len(names),tuple(clause),query_lit
