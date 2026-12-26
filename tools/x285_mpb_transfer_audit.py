"""Reconstruct UMWP pair groups and validate score, threshold and metric receipts."""
import argparse,base64,gzip,hashlib,json,math,re
from collections import Counter
from copy import deepcopy
from pathlib import Path

import pyarrow.parquet as pq
from tools.x271_model_probe import ROOT
from tools.x283_mpb_detector_audit import reconstruct,tally

PIN='e8840e8383357238a08e9c5028e4758ceceb369e1db31c64678b0f851c9c9e73'


def source_rows(mpb,source):
    reconstruct(mpb)
    def normal(t):return ''.join(c for c in t.casefold() if c in 'abcdefghijklmnopqrstuvwxyz0123456789')
    mpb_text={normal(r['extra_info'][k]) for r in pq.read_table(mpb).to_pylist() for k in ('original_problem','problem')}
    raw=[json.loads(l) for l in source.read_text().splitlines() if l.strip()]
    assert hashlib.sha256(source.read_bytes()).hexdigest()==PIN
    ids={r['id']:r for r in raw};assert len(ids)==len(raw)==5200
    original={r['id'] for r in raw if r['answerable']};assert len(original)==2600
    links=Counter();expected={};excluded=0
    for r in raw:
        if r['answerable']:continue
        ref,=r['relevant_ids'];links[ref]+=1
        o=ids[ref];assert ref in original and o['source']==r['source'] and 1<=r['category']<=5
        if normal(o['question']) in mpb_text or normal(r['question']) in mpb_text:excluded+=1;continue
        for label,row in enumerate((o,r)):
            assert row['id'] not in expected
            expected[row['id']]=dict(pair=str(ref),id=row['id'],label=label,source=row['source'],category=r['category'],text_sha=hashlib.sha256(row['question'].strip().encode()).hexdigest())
    assert set(links)==original and set(links.values())=={1}
    return expected,dict(raw=len(raw),pairs=len(original),overlap_excluded=excluded,duplicates=len(raw)-len({r['question'].strip() for r in raw}))


def audit_report(r,expected,counts):
    assert r['source_sha']==PIN and r['counts']==counts
    archive=(ROOT/'runs/X283-heldout-001/report.json.gz.b64').read_bytes()
    assert hashlib.sha256(archive).hexdigest()=='a70cedb6bd52d9d50289f262b1ca806b2d77d50aa0b2ec6cd4e315c48d2f4ea0'
    frozen=json.loads(gzip.decompress(base64.b64decode(archive)))
    assert r['sklearn']==frozen['sklearn'] and set(r['reports'])=={'style','lexical'}
    n=0
    for name,m in r['reports'].items():
        assert m['threshold']==frozen['reports'][name]['threshold'] and m['frozen_scores_matched']==226 and m['max_score_delta']<=1e-10
        assert m['model_bytes']==frozen['reports'][name]['model_bytes']
        assert {x['id']:x['score'] for x in m['arms']['fixed']['decisions']}=={x['id']:x['score'] for x in m['arms']['calibrated']['decisions']}
        for arm,threshold in [('fixed',.5),('calibrated',m['threshold'])]:
            rec=m['arms'][arm];ds=rec['decisions'];keys={x['id'] for x in ds}
            assert len(keys)==len(ds) and keys==set(expected)
            for x in ds:
                e=expected[x['id']]
                assert {k:x[k] for k in e}==e
                s=x['score'];assert math.isfinite(s) and 0<=s<=1 and x['prediction']==int(s>=threshold)
            summary=dict(overall=tally(ds),sources={s:tally([x for x in ds if x['source']==s]) for s in {x['source'] for x in ds}},categories={str(c):tally([x for x in ds if x['category']==c]) for c in {x['category'] for x in ds}},missing_or_ambiguous=tally([x for x in ds if x['category'] in (1,2)]))
            assert rec['metrics']==summary;n+=len(ds)
    a,b=(r['reports'][k]['arms']['calibrated']['metrics']['overall'] for k in ('style','lexical'))
    p=b['pairs'];g=dict(pair_gain=10*(b['correct_pairs']-a['correct_pairs'])>=p,no_extra_false_answer=b['false_answer']<=a['false_answer'],hold_rate=10*b['true_hold']>=9*p,allow_rate=5*b['true_allow']>=4*p)
    assert g==r['gates'] and r['passed']==all(g.values())
    return n


def audit(mpb,source,out):
    expected,counts=source_rows(mpb,source);r=json.loads((out/'report.json').read_text());n=audit_report(r,expected,counts)
    controls=0
    for field in ('label','source','pair','duplicate','missing','score'):
        bad=deepcopy(r);ds=bad['reports']['style']['arms']['calibrated']['decisions']
        if field=='label':ds[0]['label']=1-ds[0]['label']
        elif field in ('source','pair'):ds[0][field]='bogus'
        elif field=='duplicate':ds.append(ds[0])
        elif field=='missing':ds.pop()
        elif field=='score':ds[0]['score']=-1
        try:audit_report(bad,expected,counts)
        except AssertionError:controls+=1
        else:raise AssertionError(field+' corruption undetected')
    result=dict(source_pairs=counts['pairs'],receipt_count=n,controls=controls,passed=True)
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--mpb',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();audit(a.mpb,a.source,a.output)
