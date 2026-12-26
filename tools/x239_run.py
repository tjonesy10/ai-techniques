"""Frozen local NLI ranking over source-bound candidate amounts (development only)."""
import collections,gzip,hashlib,json,math,pathlib,re,resource,time
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
from tools.x238_extract import eligible,extract
P=pathlib.Path('runs/X239-dev-001')
UNIT=re.compile(r'\b(8A|3C|21D)\b',re.I)
MONEY=re.compile(r'\$\s*([\d,]+)(?:\.(\d{2}))?')
def amount(m):return int(m[0].replace(',',''))*100+int(m[1] or '0')
def fmt(x):return f'${x//100:,}.{x%100:02d}'
def spans(s):
    lines=s.splitlines();out=[]
    for i,line in enumerate(lines):
        units={u.upper() for u in UNIT.findall(line)}
        if len(units)!=1:continue
        end=min(len(lines),i+7)
        for j in range(i+1,end):
            if UNIT.search(lines[j]):end=j;break
        prev=lines[i-1] if i else ''
        header=prev+'\n' if 'july' in prev.lower() and 'august' in prev.lower() else ''
        text=(header+'\n'.join(lines[i:end]))[:700]
        # Amount pool from current segment only, not preceding context header.
        nums=[amount(v) for v in MONEY.findall(text[len(header):])]
        if len(nums)>=2:out.append((next(iter(units)),text,nums[:2],sorted(set(nums))[:8]))
    return out
def entropyfree_rank(rows):
    by=collections.defaultdict(dict)
    for r in rows:
        p=r['p_entail'];k=(r['run'],r['ordinal'],r['unit'],r['role']);d=by[k];d[r['amount']]=max(d.get(r['amount'],0),p)
    top={};gate={}
    for (run,i,u,role),v in by.items():
        ordered=sorted(v.items(),key=lambda x:(-x[1],x[0]));a,p=ordered[0];margin=p-(ordered[1][1] if len(ordered)>1 else 0)
        top[(run,i,u,role)]=a;gate[(run,i,u,role)]=a if p>=.90 and margin>=.10 else None
    def pair(d):
        vals=collections.defaultdict(set)
        for run,i,u,role in d:
            j=d.get((run,i,u,'july'));a=d.get((run,i,u,'august'))
            if j is not None and a is not None:vals[(run,i)].add((u,j,a))
        return vals
    return pair(top),pair(gate)
def main():
    begin=time.perf_counter();manifest=json.loads((P/'source-manifest.json').read_text());src=pathlib.Path(manifest['source_manifest']);goldp=pathlib.Path(manifest['annotation'])
    assert hashlib.sha256(src.read_bytes()).hexdigest()==manifest['source_sha256'] and hashlib.sha256(goldp.read_bytes()).hexdigest()==manifest['annotation_sha256']
    gold=json.loads(goldp.read_text())['runs']; expected={};base={};cheap={};pool=collections.defaultdict(lambda:collections.defaultdict(set));jobs=[];parser_s=pool_s=0.;start=time.perf_counter()
    for f in json.loads(src.read_text())['files']:
        raw=(pathlib.Path('/tmp/x238-local/source')/f['name']).read_bytes();assert hashlib.sha256(raw).hexdigest()==f['sha256'];d=json.loads(gzip.decompress(raw));name=d['run'];assert {i for i,e in enumerate(d['events']) if eligible(e)}=={r['ordinal'] for r in gold[name]}
        for a in gold[name]:
            i=a['ordinal'];e=d['events'][i];k=(name,i);expected[k]={tuple(x) for x in a['text_pairs']};t0=time.perf_counter();base[k]=set(extract(e));parser_s+=time.perf_counter()-t0;chosen={};t0=time.perf_counter()
            for n,(u,source,first,values) in enumerate(spans(e.get('x',''))):
                chosen.setdefault(u,(u,*first));pool[k][u].update(values)
                for v in values:
                    for role in ('july','august'):
                        claim=f"The stated July balance for unit {u} is {fmt(v)}." if role=='july' else f"The stated monthly rent starting August 1 for unit {u} is {fmt(v)}."
                        jobs.append({'run':name,'ordinal':i,'span':n,'unit':u,'amount':v,'role':role,'source':source,'claim':claim})
            cheap[k]=set(chosen.values());pool_s+=time.perf_counter()-t0
    prep=time.perf_counter()-start
    model=pathlib.Path('/tmp/x197-model')
    for fn,h in manifest['model_hashes'].items():assert hashlib.sha256((model/fn).read_bytes()).hexdigest()==h
    start=time.perf_counter();opts=ort.SessionOptions();opts.intra_op_num_threads=2;opts.inter_op_num_threads=1
    session=ort.InferenceSession(str(model/'model.onnx'),sess_options=opts,providers=['CPUExecutionProvider'])
    tok=Tokenizer.from_file(str(model/'tokenizer.json'));rawtok=Tokenizer.from_file(str(model/'tokenizer.json'));rawtok.no_truncation();rawtok.no_padding();tok.enable_truncation(max_length=256,strategy='only_first');tok.enable_padding(pad_id=1,pad_token='<pad>');load=time.perf_counter()-start
    rows=[];token_s=infer_s=0;tokens=0;truncated=0
    for i in range(0,len(jobs),8):
        batch=jobs[i:i+8];t=time.perf_counter();pairs=[(j['source'],j['claim']) for j in batch];rawenc=rawtok.encode_batch(pairs);ep=tok.encode_batch(pairs);truncated+=sum(sum(e.attention_mask)<len(r.ids) for e,r in zip(ep,rawenc));ids=np.array([e.ids for e in ep],dtype=np.int64);mask=np.array([e.attention_mask for e in ep],dtype=np.int64);token_s+=time.perf_counter()-t;t=time.perf_counter();z=session.run(None,{'input_ids':ids,'attention_mask':mask})[0];infer_s+=time.perf_counter()-t;tokens+=int(mask.sum());assert z.shape==(len(batch),3) and np.isfinite(z).all()
        for j,v in zip(batch,z):
            a=[float(x) for x in v];f=[math.exp(x-max(a)) for x in a];p=f[1]/sum(f)
            r={k:v for k,v in j.items() if k not in ('source','claim')};r.update(logits=a,p_entail=p,input_sha256=hashlib.sha256(json.dumps([j['source'],j['claim']],ensure_ascii=False).encode()).hexdigest());rows.append(r)
    top,gated=entropyfree_rank(rows);stats={};predictions=[]
    for label,values in [('x238',base),('first_two',cheap),('nli_top',top),('nli_gated',gated)]:
        c=collections.Counter()
        for key,want in expected.items():
            got=values.get(key,set());c['gold']+=len(want);c['tp']+=len(got&want);c['extra']+=len(got-want);c['missing']+=len(want-got)
            predictions.append({'policy':label,'run':key[0],'ordinal':key[1],'tuples':sorted(got)})
        stats[label]=dict(c,precision=c['tp']/(c['tp']+c['extra']) if c['tp']+c['extra'] else None,recall=c['tp']/c['gold'] if c['gold'] else None)
    poolhits=sum(j in pool[k][u] and a in pool[k][u] for k,w in expected.items() for u,j,a in w)
    controls=[spans('3C\nJuly balance: $12.34\nAugust rent: $56.78')[0][2]==[1234,5678],spans('July balance: $12.34\nAugust rent: $56.78')==[],spans('3C July $12.34 August $12.34')[0][3]==[1234],spans('3C $12.34')==[],len(rows)==len(jobs),all(math.isfinite(v) for r in rows for v in r['logits'])]
    n=stats['nli_gated'];z=stats['nli_top'];b=stats['x238'];gates={'support':b['gold']>=10,'ungated_recall_gain':z['recall']-b['recall']>=.10,'gated_precision':n['precision'] is not None and n['precision']>=.95,'gated_coverage':n['recall']>=.5,'controls':all(controls)}
    out={'gates':gates,'gate_pass':all(gates.values()),'stats':stats,'pool_hits':poolhits,'model_jobs':len(jobs),'effective_tokens':tokens,'controls_passed':sum(controls),'prep_s':prep,'parser_s':parser_s,'pool_and_jobs_s':pool_s,'truncated_model_jobs':truncated,'model_load_s':load,'token_s':token_s,'infer_s':infer_s,'wall_s':time.perf_counter()-begin,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'model_bytes':(model/'model.onnx').stat().st_size}
    (P/'audit.json').write_text(json.dumps(out,indent=2)+'\n');(P/'logits.json').write_text(json.dumps(rows,indent=2)+'\n');(P/'predictions.json').write_text(json.dumps(predictions,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
