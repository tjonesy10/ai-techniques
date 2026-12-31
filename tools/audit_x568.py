"""Independent SQLite extraction and prefix/receipt audit; no runtime import."""
import hashlib,json,re,sqlite3,struct,sys,time
from pathlib import Path

def encode(x):
    return json.dumps(x,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(',',':')).encode()
def h(x): return hashlib.sha256(encode(x)).hexdigest()
def digest(b):return hashlib.sha256(b).hexdigest()
def pack(a):return struct.pack('<'+'i'*len(a),*a)
def extract(root):
    pins=[('3.27.0','8970ea00c761a7bd7c9f63a6a9572b2d09b8d930',318777),('3.28.0','4b7c3d5537191f08dc9771cb0ec5f59fe9c3f9ff',332451),('3.29.0','79ca1b1f6792d599d4fc680782e1f81f5923b636',339359)]
    db=sqlite3.connect(':memory:');maps={};metas=[]
    for v,blob,n in pins:
        raw=(root/(v+'.json')).read_bytes()
        assert len(raw)==n and hashlib.sha1(b'blob '+str(n).encode()+b'\0'+raw).hexdigest()==blob
        assert db.execute("SELECT json_extract(?, '$.licenseListVersion')",(raw.decode(),)).fetchone()==(v,)
        result=db.execute("""SELECT json_extract(value,'$.licenseId'),json_extract(value,'$.name'),
            json_type(value,'$.isDeprecatedLicenseId') FROM json_each(?, '$.licenses')""",(raw.decode(),)).fetchall()
        assert all(isinstance(k,str) and k and k.isascii() and isinstance(name,str) and b in ('true','false') for k,name,b in result)
        rows={k:[name,b=='true'] for k,name,b in result};assert len(rows)==len(result)
        maps[v]=rows;ids=sorted(rows);prefixes=sorted({k[:i] for k in ids for i in range(len(k)+1)})
        ix={s:i for i,s in enumerate(prefixes)};edges=sorted([p[:-1],p[-1],p] for p in prefixes if p)
        src=digest(raw);bank=hashlib.sha256(encode([v,src,prefixes,ids,[rows[k] for k in ids]]))
        terminal=[-1]*len(prefixes)
        for i,k in enumerate(ids):terminal[ix[k]]=i
        size=4*len(terminal)
        for c in sorted({e[1] for e in edges}):
            by_row={ix[end]:ix[start] for start,ch,end in edges if ch==c}
            indptr=[0];indices=[]
            for j in range(len(prefixes)):
                if j in by_row:indices.append(by_row[j])
                indptr.append(len(indices))
            data=struct.pack('<'+'f'*len(indices),*([1]*len(indices)))
            bank.update(c.encode())
            for a in (pack(indptr),pack(indices),data):bank.update(a);size+=len(a)
        bank.update(pack(terminal))
        metas.append(dict(version=v,source=src,bank=bank.hexdigest(),structure=h([prefixes,edges,[[k,i] for i,k in enumerate(ids)]]),prefixes=len(prefixes),rows=len(ids),weight_array_bytes=size))
    return maps,metas
def audit(root,files):
    start=time.process_time();maps,metas=extract(root);vs=list(maps);union=set().union(*[set(rows) for rows in maps.values()])
    qs=sorted(union|{q[:-1] for q in union}|{q+'!' for q in union}|{re.sub('[A-Za-z]',lambda m:m[0].swapcase(),q,count=1) for q in union})
    expected=[];history=[];controls=[];wrong=0
    def proposal(m,req,q,a):return dict(binding=[m['version'],m['source'],m['bank']],request=req,query=q,answer=a)
    def receipt(p):return h(dict(proposal=p,digest=h(p)))
    for i,m in enumerate(metas):
        v=m['version'];rows=maps[v]
        for q in qs:
            a=rows.get(q);s=maps[vs[0]].get(q);wrong+=a!=s
            p=proposal(m,'query:'+q,q,a);expected.append([v,q,h(a),h(a),h(s),receipt(p)])
        if i:
            old=maps[vs[i-1]]
            for kind,keys in [('same',sorted(k for k in set(old)&set(rows) if old[k]==rows[k])[:16]),('change',sorted(k for k in set(old)|set(rows) if old.get(k)!=rows.get(k))[:16])]:
                for q in keys:history.append([vs[i-1],v,kind,q,'stale',h(old.get(q)),h(rows.get(q))])
        q=sorted(rows)[0]
        for phase,code,status in [('before',71,'first'),('after',72,'replay')]:
            controls.append([v,phase,code,status,receipt(proposal(m,'crash:'+phase,q,rows[q]))])
        for label in ('conflict','current-version','current-source','current-bank','bitflip','other-source','wrong-version'):controls.append([v,label,True])
        for label,value in [('version','bad'),('source','0'*64),('bank','f'*64),('query','!'),('answer',None),('request','else')]:
            p=proposal(m,'query:'+q,q,rows[q])
            if label in ('version','source','bank'):p['binding'][['version','source','bank'].index(label)]=value
            else:p[label]=value
            controls.append([v,label,True,h(p)])
    stats=dict(wrong_stale=wrong,queries=len(expected),exits=6,mutants=len(controls)-6,stale=len(history),unchanged=sum(r[2]=='same' for r in history),changed=sum(r[2]=='change' for r in history))
    canon=dict(records=sorted(expected),controls=sorted(controls),history=sorted(history),metadata=metas,stats=stats,stored=len(expected)+6)
    pass_economics=[];runs=[]
    for path in files:
        r=json.loads(path.read_text());assert r['canonical']==canon and r['digest']==h(canon)
        t=r['timings'];direct=sum(a['direct_build_cpu']+a['direct_query_cpu'] for a in t.values());recurrent=sum(a['bank_build_cpu']+a['bank_query_cpu'] for a in t.values())
        pass_economics.append(recurrent<=direct)
        runs.append(dict(timings=t,direct_total_cpu=direct,recurrent_total_cpu=recurrent,cpu=r['cpu'],child_cpu=r['child_cpu'],wall=r['wall'],rss_kib=r['rss']))
    gates=[len(metas)==3 and bool(qs),len(expected)==len(qs)*3,stats['stale']==len(history) and stats['unchanged']==32 and stats['changed']>0,len(controls)==45,stats['exits']==6 and len(files)==2,max(r['wall'] for r in runs)<=180]
    return dict(gates=gates,economic_eligible=all(pass_economics),canonical_sha256=h(canon),stats=stats,stored=canon['stored'],sources=metas,queries_per_release=len(qs),runs=runs,audit_cpu=time.process_time()-start)
if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1]),[Path(x) for x in sys.argv[2:]]),indent=2))
