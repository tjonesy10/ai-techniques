"""Independent source/receipt audit; does not use scorer or its features."""
import collections, hashlib, json, operator, re, sys, xml.etree.ElementTree as ET
from pathlib import Path
from fractions import Fraction
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'runs/X507-heldout-001'
def digest(t):return hashlib.sha256(t.encode()).hexdigest()
def gold_source(file):
    assert hashlib.sha256(file.read_bytes()).hexdigest()=='ef8904068482919ac48c8eeaaf6df344b8a308ba66d048c2d4d87eab82dc4929'
    records={}
    seen=set()
    manifest=json.loads((OUT/'source-manifest.json').read_text())
    idx={p.attrib['ID']:p for p in ET.parse(file).iter('Problem')}
    for row in manifest:
        p=idx[row['id']];body=p.findtext('Body').strip();q=p.findtext('Question').strip();txt=body+' '+q
        assert digest(body+'\n'+q)==row['source']
        assert digest(re.sub('[0-9]+','#',' '.join(txt.lower().split())))==row['template']
        assert row['template'] not in seen;seen.add(row['template'])
        src=p.attrib['Source'];n=int(digest('X507:'+row['id']),16)%10
        assert row['publisher']==src and row['split']==('test' if src in ('http://www.commoncoresheets.com','http://www.mathplayground.com') else 'fit' if n<=6 else 'tune' if n==7 else 'cal')
        if row['split']!='test':continue
        vals=[]
        for m in re.finditer('[0-9]+',txt):
            lo,hi=m.span()
            if lo>0 and (txt[lo-1].isalnum() or txt[lo-1] in '_.') or hi<len(txt) and (txt[hi].isalnum() or txt[hi] in '_.'):continue
            v=int(m.group());vals.append(v) if v not in vals else None
        f=p.findtext('Formula').replace(' ','');m=re.fullmatch(r'(\d+)([+*/-])(\d+)=(\d+)',f);assert m
        a,b,y=map(int,(m[1],m[3],m[4]));op={'+':'add','-':'sub','*':'mul','/':'div'}[m[2]]
        i,j=vals.index(a),vals.index(b)
        if op in ('add','mul'):i,j=sorted((i,j))
        assert int(p.findtext('Answer').split()[0])==y
        assert result((op,i,j),vals)==y
        records[row['id']]=(row,vals,(op,i,j),y)
    return records
def result(c,vals):
    if c is None:return None
    op,i,j=c
    if type(i)is not int or type(j)is not int or i==j or not 0<=i<len(vals) or not 0<=j<len(vals):return None
    a,b=vals[i],vals[j]
    try:v={'add':operator.add,'sub':operator.sub,'mul':operator.mul,'div':operator.truediv}[op](Fraction(a),Fraction(b))
    except (ZeroDivisionError,KeyError):return None
    return int(v) if v>=0 and v.denominator==1 else None
def decode(s,vals,reverse):
    if s=='hold':return None
    match=re.fullmatch(r'(add|sub|mul|div) ([A-E]) ([A-E])',s);assert match
    op=match[1]; i,j=ord(match[2])-65,ord(match[3])-65
    assert i<len(vals) and j<len(vals) and i!=j
    if reverse:i,j=len(vals)-1-i,len(vals)-1-j
    if op in ('add','mul'):i,j=sorted((i,j))
    return op,i,j
def check(r,record):
    row,vals,g,y=record
    assert r['id']==row['id'] and r['source']==row['source'] and r['publisher']==row['publisher'] and r['n']==len(vals)
    assert set(r['arms'])=={'lexical','base','full'}
    for a in r['arms'].values():
        c=decode(a['forward'],vals,False);assert c==decode(a['reverse'],vals,True)
        v=result(c,vals);assert a['value']==v and a['exact']==(c==g and v is not None)
    top=list(map(tuple,r['top3']));selected=list(map(tuple,r['set']))
    assert len(top)==len(set(top)) and 1<=len(top)<=3 and len(selected)==len(set(selected))
    assert all(result(c,vals)is not None for c in top+selected)
    assert top[0]==decode(r['arms']['full']['forward'],vals,False)
    assert r['singleton_correct']==(len(selected)==1 and selected[0]==g)
    assert r['singleton_wrong']==(len(selected)==1 and selected[0]!=g)
    assert r['choice_correct']==(2<=len(selected)<=3 and g in selected)
    assert r['top3_correct']==(g in top)
    assert r['missing_hold']==(True if len(vals)>2 else None)
def audit(file):
    records=gold_source(file);rows=[json.loads(s) for s in (OUT/'receipts.jsonl').read_text().splitlines()]
    assert len(rows)==len(records) and {r['id'] for r in rows}==set(records)
    n=0
    for r in rows:
        gt=records[r['id']];check(r,gt)
        for f in ('id','source','program','exact'):
            m=deepcopy(r)
            if f in ('id','source'):m[f]='bad'
            elif f=='program':m['arms']['full']['forward']='mul A A'
            else:m['arms']['full']['exact']=not m['arms']['full']['exact']
            try:check(m,gt)
            except AssertionError:n+=1
            else:raise AssertionError(f)
    o={'rows':len(rows),'paired_programs':len(rows)*3,'mutants_rejected':n}
    print(o);(OUT/'audit.json').write_text(json.dumps(o,indent=2)+'\n')
if __name__=='__main__':audit(Path(sys.argv[1]))
