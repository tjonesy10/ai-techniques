"""Lossless logical restoration of compact X285 score receipt (not scorer)."""
import argparse,base64,gzip,json
from pathlib import Path
from tools.x285_mpb_transfer_audit import source_rows

def restore(mpb,source,archive,out):
    expected,_=source_rows(mpb,source)
    r=json.loads((archive/'summary.json').read_text())
    scores={}
    for line in gzip.decompress(base64.b64decode((archive/'scores.tsv.gz.b64').read_bytes())).decode().splitlines():
        id_,s,l=line.split('\t');i=int(id_);assert i not in scores
        scores[i]={'style':float(s),'lexical':float(l)}
    assert set(scores)==set(expected)
    for name,rec in r['reports'].items():
        for arm,t in [('fixed',.5),('calibrated',rec['threshold'])]:
            rec['arms'][arm]['decisions']=[dict(**expected[i],score=s[name],prediction=int(s[name]>=t)) for i,s in scores.items()]
    out.mkdir(parents=True,exist_ok=True);(out/'report.json').write_text(json.dumps(r)+'\n')
    return r

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--mpb',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--archive',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();restore(a.mpb,a.source,a.archive,a.output)
