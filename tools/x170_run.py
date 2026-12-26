"""Frozen numeric-membership diagnostic. No source values in receipts."""
import argparse, hashlib, json, re, time, resource, gzip
from pathlib import Path
from fractions import Fraction as F

OUT=Path(__file__).resolve().parents[1]/'runs/X170-heldout-001'
NUMBER=r'[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:\s*%)?'
LITERAL=re.compile(r'^'+NUMBER+r'$')
SCAN=re.compile(r'(?<![\w.])'+NUMBER+r'(?![\w.])')
STEP=re.compile(r'(add|subtract|multiply|divide)\(([^,]+),\s*([^,]+)\)')
OPS={'add':lambda a,b:a+b,'subtract':lambda a,b:a-b,'multiply':lambda a,b:a*b,'divide':lambda a,b:a/b}
def number(s):
    s=s.strip().replace(',','').replace(' ','')
    return F(s[:-1])/100 if s.endswith('%') else F(s)
def source_texts(x):
    q=x['qa']
    question=q['question']; gold='\n'.join(q['gold_inds'].values())
    rest='\n'.join(x['pre_text']+x['post_text']+[str(c) for row in x['table'] for c in row])
    return (question,question+'\n'+gold,question+'\n'+gold+'\n'+rest)
def scan(s):
    return {number(m.group()) for m in SCAN.finditer(s)}
def parse(s):
    # Program operands in upstream format contain no thousands separators.
    steps=[]
    for raw in s.split('),'):
        raw=raw.strip()
        if not raw.endswith(')'):raw+=')'
        m=STEP.fullmatch(raw)
        if not m:raise ValueError('unsupported_step')
        op=m[1];args=[]
        for tok in (m[2].strip(),m[3].strip()):
            if tok.startswith('#') and tok[1:].isdigit() and int(tok[1:])<len(steps):args.append(('ref',int(tok[1:])))
            elif tok.startswith('const_') and LITERAL.fullmatch(tok[6:]):args.append(('const',number(tok[6:])))
            elif LITERAL.fullmatch(tok):args.append(('literal',number(tok)))
            else:raise ValueError('unsupported_operand')
        steps.append((op,*args))
    if not 1<=len(steps)<=8:raise ValueError('step_count')
    return steps
def evaluate(steps):
    out=[]
    for op,a,b in steps:
        a,b=[out[v] if k=='ref' else v for k,v in (a,b)]
        out.append(OPS[op](a,b))
    return out[-1]
def literals(steps):
    return {v for step in steps for k,v in step[1:] if k=='literal'}
def replace(steps,i,j,v):
    out=list(steps);step=list(out[i]);step[j]=('literal',v);out[i]=tuple(step);return out
def variant(steps,values,expected):
    for i,step in enumerate(steps):
        for j,(kind,old) in enumerate(step[1:],start=1):
            if kind!='literal':continue
            for v in values:
                if v==old:continue
                candidate=replace(steps,i,j,v)
                try:result=evaluate(candidate)
                except ZeroDivisionError:continue
                if result!=expected:return candidate,result
            # Only first eligible plain literal.
            return None
    return None
def assess(steps,claim,sets):
    math=abs(evaluate(steps)-claim)<=F(1,100000)
    return [math]+[math and literals(steps)<=s for s in sets]
def record(x):
    q=x['qa'];row={'id':x['id']}
    try:steps=parse(q['program'])
    except ValueError as ex:return dict(row,excluded=str(ex))
    try:claim=number(str(q['exe_ans']))
    except (ValueError,ZeroDivisionError):return dict(row,excluded='nonnumeric_answer')
    try:expected=evaluate(steps)
    except ZeroDivisionError:return dict(row,excluded='undefined_arithmetic')
    if abs(expected-claim)>F(1,100000):return dict(row,excluded='reference_mismatch')
    sets=list(map(scan,source_texts(x)))
    outcomes={'reference':assess(steps,claim,sets),'wrong_answer':assess(steps,expected+1,sets)}
    absent=variant(steps,[F(i) for i in range(1000000007,1000000015) if F(i) not in sets[-1]],expected)
    present=variant(steps,sorted(sets[1])[:32],expected)
    for k,v in [('absent_literal',absent),('present_distractor',present)]:
        outcomes[k]=None if v is None else assess(*v,sets)
    return dict(row,steps=len(steps),literal_count=len(literals(steps)),candidate_counts=list(map(len,sets)),outcomes=outcomes)
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--repeat',action='store_true');a=p.parse_args()
    start=time.monotonic();source=a.source/'test.json'
    assert hashlib.sha256(source.read_bytes()).hexdigest()==json.loads((OUT/'source-manifest.json').read_text())['hashes']['test.json']
    rows=json.loads(source.read_text());assert len(rows)==1147 and len({x['id'] for x in rows})==1147
    records=[record(x) for x in rows]
    output=json.dumps(records,sort_keys=True,separators=(',',':')).encode()
    prefix='repeat' if a.repeat else 'receipts'
    (OUT/(prefix+'.json.gz')).write_bytes(gzip.compress(output,mtime=0))
    (OUT/('repeat-timing.json' if a.repeat else 'timing.json')).write_text(json.dumps({'total_s':time.monotonic()-start,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'receipt_bytes':len(output)},indent=2)+'\n')
if __name__=='__main__':main()
