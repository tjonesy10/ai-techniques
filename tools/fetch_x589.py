"""Bounded read-only acquisition of pinned publication metadata."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.parse import quote
from tools.x589_identity import digest,paths,REV,HASH

BASE=f'https://huggingface.co/datasets/syrgkanislab/CausalReasoningBenchmark/resolve/{REV}/'
CROSS='https://api.crossref.org/works/'

def fetch(url,target):
    # curl treats input as a URL only; no shell execution.
    for attempt in range(2):
        p=subprocess.run(['curl','--globoff','-fsSL','--max-time','15','-A','AI-techniques-public-metadata-audit/1.0','-w','%{http_code}','-o',str(target),url],capture_output=True,text=True)
        code=p.stdout.strip()
        if p.returncode==0:return {'status':code,'attempts':attempt+1,'sha256':digest(target.read_bytes())}
        target.unlink(missing_ok=True)
        if code not in ('000','429','500','502','503','504'):break
    return {'status':code,'attempts':attempt+1,'sha256':None}

def main(prior,dir):
    dir.mkdir(exist_ok=True)
    t=time.monotonic()
    catalog=dir/'catalog.csv'
    receipt=fetch(BASE+'causal_queries.csv',catalog)
    assert receipt['sha256']==HASH
    sources=paths(catalog)
    by={r['study']:r for r in prior['receipts']}
    assert {digest(s) for s in sources}==set(by)
    dois=sorted({r['doi'] for r in by.values() if r['doi']})
    assert len(dois)==69 and all(re.fullmatch(r'10\.[^\s]+',d) for d in dois)
    def bib(path):
        h=digest(path)
        return h,fetch(BASE+quote(path,safe='/')+'/paper.bib',dir/(h+'.bib'))
    def registry(doi):
        return doi,fetch(CROSS+quote(doi,safe=''),dir/(digest(doi)+'.json'))
    with ThreadPoolExecutor(max_workers=4) as pool:
        bs=dict(pool.map(bib,sources))
        ds=dict(pool.map(registry,dois))
    out={'catalog':receipt,'bibliographies':bs,'registry':ds,'wall_s':time.monotonic()-t}
    (dir/'acquisition.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
    print('bib success',sum(x['sha256'] is not None for x in bs.values()),'registry success',sum(x['sha256'] is not None for x in ds.values()),'wall',out['wall_s'])

if __name__=='__main__':main(json.loads(Path(sys.argv[1]).read_text()),Path(sys.argv[2]))
