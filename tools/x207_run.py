"""Fixed risk policies on actual QUINT8 and FP32 full-census receipts."""
import argparse,gzip,hashlib,json,math,pathlib,time
from tools.x197_run import ROOT,sha,blob

def risk(row,policy):
    z=sorted(row['logits'],reverse=True);margin=z[0]-z[1];p=row['probability']
    dist=math.inf if row['stance']=='NEI' or p>=1 else abs(math.log(p/(1-p))-math.log(9))
    if policy=='margin':return margin
    if policy=='gate':return dist
    if policy=='combined':return min(.5*margin,.5*dist)
    raise ValueError(policy)

def policies(rows):
    ids=sorted(rows)
    rankings={p:sorted(ids,key=lambda k:(risk(rows[k],p),k)) for p in ('margin','gate','combined')}
    rankings.update({f'random{i}':sorted(ids,key=lambda k:(sha(f'X207/random/{i}/{k}'.encode()),k)) for i in range(8)})
    yield 'all_quant',0,set()
    yield 'all_fp32',len(ids),set(ids)
    for p,r in rankings.items():
        for pct in (10,25,50,75):
            n=(len(ids)*pct+99)//100
            yield p,pct,set(r[:n])

def make_receipts(quant,fp):
    assert set(quant)==set(fp)
    ids=sorted(quant);cases=[]
    for policy,budget,usefp in policies(quant):
        rows=[]
        for k in ids:
            q=fp[k] if k in usefp else quant[k]
            rows.append([k,k in usefp,q['stance'],q['gate'],sha(blob(q['logits']))])
        chosen=sorted(usefp,key=lambda k:(quant[k]['effective_tokens'],k))
        pad=sum(len(b)*max(quant[k]['effective_tokens'] for k in b) for i in range(0,len(chosen),8) for b in [chosen[i:i+8]])
        cases.append(dict(policy=policy,budget=budget,fp32_count=len(chosen),fp32_effective=sum(quant[k]['effective_tokens'] for k in chosen),fp32_padded=pad,rows=rows))
    return cases

def main():
    p=argparse.ArgumentParser()
    for key in ('quant_runs','fp32_runs','output'):p.add_argument(key,type=pathlib.Path)
    a=p.parse_args();start=time.perf_counter()
    pin=json.loads((ROOT/'runs/X207-heldout-001/source-manifest.json').read_text())
    audit=(a.fp32_runs/'audit.json').read_bytes();assert sha(audit)==pin['x205_audit_sha256'] and json.loads(audit)['gates']['transparent']
    vals=[]
    for d,k in ((a.quant_runs,'quant'),(a.fp32_runs,'fp32')):
        r=gzip.decompress((d/'global-1/receipts.json.gz').read_bytes());assert sha(r)==pin[k+'_receipt_sha256']
        vals.append({x['id']:x for x in json.loads(r)})
    q,f=vals;assert len(q)==len(f)==1873 and q.keys()==f.keys()
    for k in q:
        assert all(q[k][x]==f[k][x] for x in ('input_sha256','token_sha256','effective_tokens','claim_id','doc_id','mode','indices'))
    cases=make_receipts(q,f);assert len(cases)==46
    a.output.mkdir(parents=True,exist_ok=True);raw=blob(cases);(a.output/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    result=dict(pairs=len(q),cases=len(cases),rows=len(q)*len(cases),sha256=sha(raw),replay_s=time.perf_counter()-start)
    (a.output/'timing.json').write_text(json.dumps(result,indent=2)+'\n');print(result,flush=True)
if __name__=='__main__':main()
