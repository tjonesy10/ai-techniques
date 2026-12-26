"""Independent X99 selection, ranking, and qrel scorer. No candidate imports."""
import argparse
import copy
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

ARMS = ('bm25','tfidf','mini','modern','hybrid_mini','hybrid_modern')


def independently_select(asset_dir):
    documents = set(pq.read_table(asset_dir/'corpus.parquet', columns=['_id'])['_id'].to_pylist())
    queries = set(pq.read_table(asset_dir/'queries.parquet', columns=['_id'])['_id'].to_pylist())
    rel = {}
    with (asset_dir/'test.tsv').open() as f:
        next(f)
        for line in f:
            q,d,r=line.rstrip('\r\n').split('\t')
            if int(r)>0:
                rel.setdefault(q,set()).add(d)
    qids=sorted(sorted(rel,key=lambda q:(hashlib.sha256(f'X99-q:{q}'.encode('utf8')).hexdigest(),q))[:80])
    assert set(qids)<=queries
    relevant={d for q in qids for d in rel[q]}
    dsel=sorted(documents-relevant,key=lambda d:(hashlib.sha256(f'X99-d:{d}'.encode('utf8')).hexdigest(),d))[:512]
    assert relevant<=documents and len(dsel)==512
    return qids, sorted(relevant|set(dsel)), {q:sorted(rel[q]) for q in qids}


def independent_positions(row, ds):
    return sorted(range(len(ds)),key=lambda i:(-float(row[i]),ds[i]))


def check(receipt, arrays, selection):
    qs,ds,rel=selection
    assert receipt['query_ids']==qs and receipt['doc_ids']==ds and receipt['judged_positive']==rel
    assert set(receipt['arms'])==set(ARMS) and set(arrays)==set(ARMS)
    for arm in ARMS:
        assert arrays[arm].shape==(len(qs),len(ds)) and np.isfinite(arrays[arm]).all()
    totals={}
    for arm in ARMS:
        measures=[[],[],[],[]]
        for j,q in enumerate(qs):
            chosen=independent_positions(arrays[arm][j],ds)
            if arm.startswith('hybrid_'):
                first=independent_positions(arrays['bm25'][j],ds)
                second=independent_positions(arrays[arm[7:]][j],ds)
                ranks1={d:i+1 for i,d in enumerate(first)}
                ranks2={d:i+1 for i,d in enumerate(second)}
                np.testing.assert_allclose(arrays[arm][j], [1/(60+ranks1[d])+1/(60+ranks2[d]) for d in range(len(ds))],rtol=0,atol=1e-16)
            order=[ds[i] for i in chosen[:10]]
            assert receipt['arms'][arm]['top10'][q]==order
            hits=[i+1 for i,d in enumerate(order) if d in rel[q]]
            ideal=math.fsum(1/math.log2(i+1) for i in range(1,min(10,len(rel[q]))+1))
            ndcg=math.fsum(1/math.log2(i+1) for i in hits)/ideal
            for values,value in zip(measures,[ndcg,len(hits)/len(rel[q]),1/hits[0] if hits else 0,int(bool(hits))]):
                values.append(value)
        computed={k:math.fsum(v)/len(qs) for k,v in zip(('ndcg10','recall10','mrr10','hit10'),measures)}
        assert set(receipt['arms'][arm]['top10'])==set(qs)
        for k,v in computed.items():
            assert math.isclose(v,receipt['arms'][arm]['metrics'][k],abs_tol=1e-12,rel_tol=0)
        totals[arm]=computed
    return totals


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--assets',type=Path,required=True)
    p.add_argument('--result',type=Path,required=True)
    args=p.parse_args()
    receipt=json.loads((args.result/'receipt.json').read_text())
    with np.load(args.result/'scores.npz',allow_pickle=False) as f:
        arrays={k:f[k] for k in f.files}
    sel=independently_select(args.assets)
    totals=check(receipt,arrays,sel)
    rejected=[]
    for case in ('id','rank','metric','missing','qrel','fusion'):
        r=copy.deepcopy(receipt)
        a=arrays
        q=r['query_ids'][0]
        if case=='id':r['doc_ids'][0]='invalid'
        elif case=='rank':r['arms']['mini']['top10'][q][0]='invalid'
        elif case=='metric':r['arms']['bm25']['metrics']['ndcg10']+=.05
        elif case=='missing':del r['arms']['modern']['top10'][q]
        elif case=='qrel':r['judged_positive'][q].append('invalid')
        elif case=='fusion':
            a=dict(arrays);a['hybrid_modern']=a['hybrid_modern'].copy();a['hybrid_modern'][0,0]+=1
        try:check(r,a,sel)
        except (AssertionError,KeyError):rejected.append(case)
        else:raise AssertionError('corruption accepted: '+case)
    print(json.dumps({'ranked_scores':len(ARMS)*len(sel[0])*len(sel[1]),'query_arm_outcomes':len(ARMS)*len(sel[0]),'top10_entries':len(ARMS)*len(sel[0])*10,'rejected':rejected,'metrics':totals},indent=2))


if __name__=='__main__':main()
