"""Read-only controlled text grammar for source-bound research claims."""
from __future__ import annotations
import argparse
import json
import re
from pathlib import Path
try:
    from .claim_expression import calculate, compile_claim, digest, scope, load_points
except ImportError:
    from claim_expression import calculate, compile_claim, digest, scope, load_points

REFERENCE = re.compile(r'\b(FP-[A-Za-z0-9_-]+)\b|\b(X\d+)\s*/\s*"([^"]+)"|"([^"]+)"\s*\((X\d+)\)', re.I)
FAMILY = re.compile(r'\bfamily\s+"([^"]+)"', re.I)
GRAMMAR = [
    (r'(?:what is the|report the|show) (quality|cost) (?:value )?(?:for|of) @', 'value'),
    (r'(?:what is the signed|report the signed) (quality|cost) (?:delta|difference): @ minus @', 'delta'),
    (r'(?:what is the|report the) (?:percent|percentage) cost change of @ relative to @', 'percent_cost_change'),
    (r'does @ dominate @(?: on the pareto frontier)?', 'dominates'),
]

def query(text, points, greedy=False):
    def hold(status, options=None):
        return dict(status=status, options=options or [], op=None, axis=None, point_ids=[], claim=None, receipt=None)
    refs, families = list(REFERENCE.finditer(text)), list(FAMILY.finditer(text))
    if len(families)>1:
        return hold('CLARIFY_OPERATION')
    family = families[0].group(1) if families else None
    matched=[]
    for ref in refs:
        if ref.group(1):
            candidates=[p for p in points.values() if p['id'].casefold()==ref.group(1).casefold()]
            if candidates and family and candidates[0]['family']!=family:
                return hold('SCOPE_MISMATCH')
        else:
            exp, label = (ref.group(2),ref.group(3)) if ref.group(2) else (ref.group(5),ref.group(4))
            candidates=[p for p in points.values() if p['experiment_id'].casefold()==exp.casefold() and p['label'].casefold()==label.casefold() and (family is None or p['family']==family)]
        candidates.sort(key=lambda p:p['id'])
        if not candidates:
            return hold('UNKNOWN_REFERENCE')
        if len(candidates)>1 and not greedy:
            return hold('CLARIFY_REFERENCE',[p['id'] for p in candidates])
        matched.append(candidates[0])
    if not matched:
        return hold('UNKNOWN_REFERENCE')
    # Replace only exact identified spans, to prevent reference labels supplying intent.
    syntax=text
    for start,end,replacement in sorted([(r.start(),r.end(),'@') for r in refs]+[(r.start(),r.end(),'#') for r in families],reverse=True):
        syntax=syntax[:start]+replacement+syntax[end:]
    syntax=' '.join(syntax.casefold().split()).rstrip('?.!')
    syntax=re.sub(r'^(?:in|for) #,?\s+','',syntax)
    syntax=re.sub(r'\s+in #$','',syntax)
    op=axis=None
    for pattern,operation in GRAMMAR:
        m=re.fullmatch(pattern,syntax)
        if m:
            op=operation
            axis=m.group(1) if m.lastindex else ('both' if op=='dominates' else 'cost')
            break
    if op is None or len(matched)!=(1 if op=='value' else 2):
        if not greedy:return hold('CLARIFY_OPERATION')
        op,axis,matched='value','cost',matched[:1]
    a,b=matched[0],matched[1] if len(matched)==2 else None
    if b is not None and scope(a)!=scope(b):
        return hold('INCOMPARABLE')
    try:value,unit=calculate(op,axis,a,b)
    except (TypeError,ValueError,KeyError,OverflowError):return hold('CLARIFY_OPERATION')
    claim=dict(op=op,axis=axis,a=a['id'],b=b['id'] if b else None,
               a_digest=digest(a),b_digest=digest(b) if b else None,scope_digest=digest(scope(a)),expected=value,unit=unit)
    receipt=compile_claim(claim,points)
    if receipt['status']!='VALID':return hold(receipt['status'])
    return dict(status='READY',options=[],op=op,axis=axis,point_ids=[p['id'] for p in matched],claim=claim,receipt=receipt)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path);parser.add_argument('question')
    args=parser.parse_args()
    print(json.dumps(query(args.question,load_points(args.source)),indent=2))

if __name__=='__main__':main()
