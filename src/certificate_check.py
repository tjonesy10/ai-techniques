"""Certificate checker: no SAT search; independently check each local proof obligation."""
from src.source_certificates import formula

class InvalidCertificate(ValueError): pass


def require(condition,message):
    if not condition:raise InvalidCertificate(message)


def check(problem,side,certificate,limit=100000):
    require(type(certificate) is dict,"certificate shape")
    clauses,origins=formula(problem,side)
    require(certificate.get("version")==1 and type(certificate.get("version")) is int,"version")
    require(certificate.get("context_sha")==problem.digest,"context binding")
    require(certificate.get("side")==side,"query polarity")
    kind=certificate.get("kind")
    if kind=="sat":
        require(set(certificate)=={"version","context_sha","side","kind","bits"},"SAT schema")
        bits=certificate["bits"]
        require(isinstance(bits,str) and len(bits)==len(problem.atoms) and set(bits)<={"0","1"},"assignment")
        require(all(any((bits[abs(lit)-1]=="1")== (lit>0) for lit in c) for c in clauses),"unsatisfied clause")
        return {"sat":True,"nodes":0,"unit_steps":0,"cited_sentences":[]}
    require(kind=="unsat","kind")
    require(set(certificate)=={"version","context_sha","side","kind","proof","cites"},"UNSAT schema")
    used=set();visited=0;units=0
    def get(idx):
        require(type(idx) is int and 0<=idx<len(clauses),"clause index")
        used.add(idx)
        return clauses[idx]
    def verify_node(node,initial,depth=0):
        nonlocal visited,units
        visited+=1
        require(visited<=limit and depth<=len(problem.atoms),"proof budget")
        require(type(node) is dict and type(node.get("u")) is list,"node schema")
        a=dict(initial)
        for step in node["u"]:
            require(type(step) is list and len(step)==2,"unit step shape")
            lit,idx=step
            require(type(lit) is int and 0<abs(lit)<=len(problem.atoms) and abs(lit) not in a,"unassigned unit")
            c=get(idx)
            require(lit in c and all(abs(z) in a and a[abs(z)]!=(z>0) for z in c if z!=lit),"unit not implied by cited clause")
            a[abs(lit)]=lit>0;units+=1
        if "conflict" in node:
            require(set(node)=={"u","conflict"},"conflict schema")
            c=get(node["conflict"])
            require(all(abs(z) in a and a[abs(z)]!=(z>0) for z in c),"nonempty conflict")
            return
        require(set(node)=={"u","split","false","true"},"branch schema")
        v=node["split"]
        require(type(v) is int and 1<=v<=len(problem.atoms) and v not in a,"invalid branch")
        verify_node(node["false"],a|{v:False},depth+1)
        verify_node(node["true"],a|{v:True},depth+1)
    verify_node(certificate["proof"],{})
    expected=[[i,*origins[i]] for i in sorted(used)]
    require(certificate["cites"]==expected,"sentence citations")
    return {"sat":False,"nodes":visited,"unit_steps":units,"cited_sentences":sorted({origins[i][0] for i in used if origins[i][0]!=0})}
