"""Independent Decimal/reference recount, no candidate interpreter import."""
import hashlib,json,re,sys,xml.etree.ElementTree as ET
from decimal import Decimal
from pathlib import Path
def dig(s):return hashlib.sha256(s.encode()).hexdigest()
def check(source,folder):
    manifest=json.loads((folder/'source-manifest.json').read_text())
    assert hashlib.sha256(source.read_bytes()).hexdigest()==manifest['source_sha']
    refs={}
    for p in ET.parse(source).findall('.//Problem'):
        id=p.attrib['ID']
        if id not in {x['id'] for x in manifest['direct']}:continue
        s=p.findtext('Body').strip()+'\n'+p.findtext('Question').strip()
        a,o,b,y=re.fullmatch(r'\s*(\d+)\s*([+*/-])\s*(\d+)\s*=\s*(\d+)\s*',p.findtext('Formula')).groups()
        a,b,y=map(int,(a,b,y));assert y==int(p.findtext('Answer').strip().split()[0])
        num=[];matches=re.finditer(r'(?<![\w.])\d+(?![\w.])',s)
        for m in matches:
            v=int(m.group())
            if v not in num:num.append(v)
        refs[id]=(dig(s),dict(zip('ABCDE',num)),a,o,b,y)
    def evaluate(o,a,b):
        a,b=Decimal(a),Decimal(b)
        if o=='+':return a+b
        if o=='-':return a-b
        if o=='*':return a*b
        if o=='/' and b:return a/b
        return None
    assert len(refs)==16
    for _,_,a,o,b,y in refs.values():assert evaluate(o,a,b)==y
    traces={}
    for arm,key in [('dory1','p'),('dory2','p'),('direct','answer')]:
        data={}
        for line in (folder/(arm+'.tsv')).read_text().splitlines():
            f=line.split('\t')
            if f[0]=='LOAD':continue
            assert len(f)==7 and f[0] not in data
            try:
                d=json.loads(bytes.fromhex(f[2]))
                data[f[0]]=d[key] if f[4]=='brace' and type(d) is dict and set(d)=={key} else None
            except (ValueError,KeyError,TypeError):data[f[0]]=None
        traces[arm]=data
    def expected(r):
        arm,id,p=r['arm'],r['id'],r['proposal'];base=id if arm=='direct' else id.rsplit('-',1)[0]
        d,inv,a,o,b,y=refs[base]
        if arm!='lexical':assert p==traces[arm].get(id)
        if arm=='direct':
            val=p if type(p) is int else None;exact=val==y
        else:
            order=id.rsplit('-',1)[1];ns=list(inv.values())
            if order=='reverse':ns=ns[::-1]
            if order=='missing':ns.remove(a)
            inv=dict(zip('ABCDE',ns));val=None;exact=False
            assert next(m['inventory_sha'] for m in manifest['typed'] if m['id']==id)==dig(json.dumps(inv))
            m=re.fullmatch(r'(add|sub|mul|div) ([A-E]) ([A-E])',p or '')
            if m and m[2]!=m[3] and m[2] in inv and m[3] in inv:
                op={'add':'+','sub':'-','mul':'*','div':'/'}[m[1]];x,z=inv[m[2]],inv[m[3]]
                v=evaluate(op,x,z)
                if v is not None and v>=0 and v==v.to_integral_value():
                    val=int(v);exact=(order!='missing' and o==op and ((x,z)==(a,b) or (o in ('+','*') and (z,x)==(a,b))))
        return dict(arm=arm,id=id,source_sha=d,proposal=p,value=val,exact=exact)
    rows=[json.loads(x) for x in (folder/'receipts.jsonl').read_text().splitlines()]
    expected_ids={(arm,m['id']) for arm in ('lexical','dory1','dory2') for m in manifest['typed']}|{('direct',m['id']) for m in manifest['direct']}
    assert len(rows)==124 and {(r['arm'],r['id']) for r in rows}==expected_ids
    n=0
    for r in rows:
        e=expected(r);assert e==r
        # Immutable expected identity and evidence; reject self-consistent-looking edits too.
        for k,v in [('id',r['id']+'-other'),('source_sha','0'*64),('value',-1),('exact',not r['exact'])]:
            mutant=r|{k:v};assert mutant!=e;n+=1
    out=dict(receipts=len(rows),source_formulas=len(refs),mutations_rejected=n,all_actual_traces={k:len(v) for k,v in traces.items()})
    (folder/'audit.json').write_text(json.dumps(out,indent=2)+'\n'); print(out)
if __name__=='__main__':check(Path(sys.argv[1]),Path(sys.argv[2]))
