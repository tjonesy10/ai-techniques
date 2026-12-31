"""Verifier uses physical factor assignments, not proposer bit addressing."""
from fractions import Fraction
from math import prod

def support(source,query):
    kind,axes,fixed=query
    relevant=[]
    for i,row in source.items():
        factors=row[0]
        if kind=="local" and any(factors[int(j)]!=v for j,v in fixed):continue
        relevant.append((i,prod(factors[j] for j in axes)))
    den=len(relevant)//2
    return dict((i,Fraction(s,den)) for i,s in relevant)

def exact(source,query):
    return sum((w*source[i][1] for i,w in support(source,query).items()),Fraction())

def accept(source,query,allowed,revision,digest,receipt):
    if receipt is None:return not set(support(source,query))<=allowed
    if set(receipt)!={"revision","digest","query","allowed","cells","value"}:return False
    if receipt["revision"]!=revision or receipt["digest"]!=digest or receipt["query"]!=query or receipt["allowed"]!=sorted(allowed):return False
    weights=support(source,query)
    cells=receipt["cells"]
    if len(cells)!=len(weights) or set(i for i,_ in cells)!=set(weights) or len(set(i for i,_ in cells))!=len(cells):return False
    if any(i not in allowed or v!=source[i][1] for i,v in cells):return False
    result=sum((weights[i]*v for i,v in cells),Fraction())
    return receipt["value"]==[result.numerator,result.denominator]
