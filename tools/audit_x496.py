"""Reconstruct the external Dyck trace independently from stored receipts."""
import gzip,hashlib,json,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]/'runs/X496-heldout-001'
def h(b):return hashlib.sha256(b).hexdigest()
def d(obj):return h(json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
def load(root,name,expected,size):
    raw=(root/(name+'.json')).read_bytes()
    assert h(raw)==expected
    source=json.loads(raw)['examples'];order=sorted(enumerate(source),key=lambda r:h((r[1]['input']+'\0'+str(r[0])).encode()))
    seen=set();chosen=[]
    for i,e in order:
        if e['input'] not in seen:chosen.append((i,e));seen.add(e['input'])
        if len(chosen)==size:return chosen
    raise ValueError('size')
def ref(x,cap):
    # String reduction by last symbol. State is a string, not a list or numerical bank.
    pairs={'(':')','[':']','{':'}','<':'>'}
    tokens=x.split()
    if not 1<=len(tokens)<=100 or any(t not in '()[]{}<>' or len(t)!=1 for t in tokens):return None,[]
    active='';fail=False;history=[(active,fail)]
    for ch in tokens:
        if not fail:
            if ch in pairs and len(active)<cap:active+=ch
            elif ch not in pairs and active and pairs[active[-1]]==ch:active=active[:-1]
            else:fail=True
        history.append((active,fail))
    ans=' '.join(pairs[c] for c in active[::-1]) if active and not fail else None
    return ans,history
def main():
    r=Path(sys.argv[1])
    dy=load(r,'dyck_languages','34ac9745545b1c7496e49a0c42fbc2859d25e04fe979e1894f63a83b0ae79500',256)
    words=load(r,'word_sorting','8633aac2c5e59b0580f17a702d78c3a8294092144c7bb1380192dd5bb4255f29',64)
    allrows={f'dy-{i}':(e['input'],{k for k,v in e['target_scores'].items() if v==1},True) for i,e in dy}
    for i,e in words:allrows[f'word-{i}']=(e['input'],None,False)
    for i,e in words[:16]:allrows[f'wrongkind-{i}']=(e['input'],None,True)
    invalid=['','foo','[ )',']','( ]','( [ )','( x','[ ] }','( '*101,'[ '*101,'([','< x >','( [ ] >','} {','[ ]','( )']
    for i,e in enumerate(invalid):allrows[f'invalid-{i}']=(e,None,True)
    expected={(rev,bits,k) for rev in (1,2,3) for bits in (16,32) for k in allrows}
    def audit(row):
        key=(row['revision'],row['bits'],row['id']);assert key in expected
        cap={1:8,2:32,3:4}[row['revision']];assert cap==row['capacity']
        x,g,isdy=allrows[key[2]];ans,tr=ref(x,cap) if isdy else (None,[])
        assert row['input_sha256']==h(x.encode())
        assert row['trace_sha256']==d(tr) and row['output_sha256']==d(ans)
        assert row['steps']==len(tr)
        assert row['gold_disagrees']==(g is not None and ans is not None and ans not in g)
        assert row['released']==(ans is not None and (g is None or ans in g))
        return key
    rows=[json.loads(x) for x in gzip.open(P/'receipts.jsonl.gz','rt')]
    assert len(rows)==len(expected) and {audit(x) for x in rows}==expected
    bad=0
    for row in rows[:8]:
        for field,value in [('output_sha256','0'*64),('trace_sha256','0'*64),('released',not row['released']),('capacity',99)]:
            m=dict(row);m[field]=value
            try:audit(m)
            except AssertionError:bad+=1
            else:raise AssertionError('mutation escaped')
    result={'rows':len(rows),'rejected_mutations':bad,'source_gold_all_256':all(ref(e['input'],100)[0] in {k for k,v in e['target_scores'].items() if v==1} for _,e in dy)}
    assert result['source_gold_all_256'] and bad==32
    (P/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':main()
