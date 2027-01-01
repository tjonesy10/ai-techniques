"""Two-pass fit/repair-only next-event counts, no exported records."""
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path
import resource
import tempfile
import time
import urllib.request
from urllib.parse import urlsplit
from xml.parsers import expat
from collections import Counter
from x611_cohorts import (parse, partition, classify, cuts, GroupCensus, NAMES)
from x610_xes_census import Census, Rejected, fingerprint, refuse, tag, now, IDENTITY, META
from x608_archive import ROOT, CHUNK, SameHost, digest

SELECTED = NAMES[:2]
OUT = ROOT / 'runs/X617-dev-001/receipt.json'


def empty_counts():
    return Counter(traces=0, events=0, labels=0, suffix1=0, suffix2=0, suffix3=0)


class PrefixCensus(Census):
    def __init__(self, selected):
        super().__init__()
        self.selected = selected
        self.sequence = []
        self.counted = {n: empty_counts() for n in SELECTED}
        self.members = {n: set() for n in SELECTED}
        self.reference = {n: Counter() for n in SELECTED}
        self.digests = {n: hashlib.sha256() for n in SELECTED}

    def membership(self):
        doc = self.trace['fields'].get('Purchasing Document')
        if not doc or doc[0] not in ('string', 'int') or not doc[1]:
            raise Rejected('document_not_known_before_event')
        key = fingerprint(doc[1])
        return key, self.selected.get(key)

    def end(self, name):
        t = tag(name)
        if t == 'event':
            key, cohort = self.membership()
            if cohort is not None:
                activity = self.record['fields'].get('concept:name')
                if not activity or activity[0] != 'string' or not activity[1]:
                    raise Rejected('invalid_selected_activity')
                self.sequence.append(fingerprint(activity[1]))
        elif t == 'trace':
            key, cohort = self.membership()
            if cohort is not None:
                seq = self.sequence
                n = len(seq)
                if n != self.trace['events'] or not n:
                    raise Rejected('selected_count_mismatch')
                c = self.counted[cohort]
                c.update(traces=1, events=n, labels=sum(1 for _ in zip(seq, seq[1:])))
                for i in range(1, n):
                    for k in (1,2,3):
                        if i >= k:
                            c['suffix'+str(k)] += 1
                self.reference[cohort].update({'suffix'+str(k): max(0,n-k) for k in (1,2,3)})
                self.members[cohort].add(key)
                self.digests[cohort].update(key + n.to_bytes(4,'big') + b''.join(seq))
            elif self.sequence:
                raise Rejected('nonselected_sequence')
            self.sequence = []
        super().end(name)


def scan(stream, c):
    parser = expat.ParserCreate(namespace_separator='|')
    parser.StartElementHandler, parser.EndElementHandler = c.start, c.end
    parser.CharacterDataHandler = c.text
    parser.StartDoctypeDeclHandler = parser.EntityDeclHandler = refuse
    parser.ExternalEntityRefHandler = parser.ProcessingInstructionHandler = refuse
    parser.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)
    total, sha = 0, hashlib.sha256()
    while block := stream.read(CHUNK):
        total += len(block)
        if total > 730000000:
            raise Rejected('expanded_cap')
        sha.update(block)
        parser.Parse(block, False)
    parser.Parse(b'', True)
    return c.finish(), {'bytes':total,'sha256':sha.hexdigest()}


def run():
    pin=json.loads(IDENTITY.read_text()); meta=json.loads(META.read_text())
    prior=json.loads((ROOT/'runs/X610-dev-001/census.json').read_text())
    split=json.loads((ROOT/'runs/X611-dev-001/cohorts.json').read_text())
    r={'started_at':now(),'gates':[False]*6,'published_raw_rows':0,'score_rows':0}
    start=time.monotonic()
    try:
        if not all(pin['gates']) or not all(split['gates']) or pin['url'] != meta['compressed_url']:
            raise Rejected('prior_admission_invalid')
        with tempfile.TemporaryDirectory(prefix='x617-') as td:
            path=Path(td)/'source.gz'
            req=urllib.request.Request(pin['url'],headers={'Accept-Encoding':'identity','User-Agent':'Research prefix admission'})
            with urllib.request.build_opener(SameHost()).open(req,timeout=30) as res:
                if res.status != 200 or urlsplit(res.geturl()).scheme != 'https' or urlsplit(res.geturl()).hostname != urlsplit(pin['url']).hostname:
                    raise Rejected('source_response')
                with path.open('wb') as f:
                    r['compressed']=digest(res,20000000,f)
            if r['compressed']!=pin['compressed']:
                raise Rejected('compressed_identity')
            with gzip.open(path,'rb') as f:
                c,census,replay=parse(f)
            expected={k:pin['expanded'][k] for k in ('bytes','sha256')}
            r['gates'][0]=replay==expected
            p=partition(c.groups)
            r['gates'][1]=census==prior['census'] and p['cohorts']==split['cohorts'] and p['utc_cut_days']==split['utc_cut_days'] and p['membership_replay'] and p['conserved'] and p['classification_agreement']
            if not all(r['gates'][:2]):
                raise Rejected('prior_replay_mismatch')
            a,b=cuts(c.groups)
            selected={key:n for key,g in c.groups.items() if (n:=classify(g,a,b)) in SELECTED}
            q=PrefixCensus(selected)
            with gzip.open(path,'rb') as f:
                census2,replay2=scan(f,q)
            r['gates'][0] &= replay2==expected
            r['gates'][2]=census2==census and all(q.members[n]=={k for k,v in selected.items() if v==n} for n in SELECTED)
            r['counts']={n:dict(q.counted[n],documents=len(q.members[n]),sequence_digest=q.digests[n].hexdigest()) for n in SELECTED}
            r['gates'][3]=all(q.counted[n]['traces']==split['cohorts'][n]['traces'] and q.counted[n]['events']==split['cohorts'][n]['events'] and q.counted[n]['labels']==q.counted[n]['events']-q.counted[n]['traces'] for n in SELECTED)
            r['gates'][4]=all(all(q.counted[n]['suffix'+str(k)]==q.reference[n]['suffix'+str(k)] for k in (1,2,3)) for n in SELECTED)
            r['gates'][5]=all(q.counted[n]['labels']>=1000 for n in SELECTED)
    except (Rejected, expat.ExpatError, OSError, ValueError) as exc:
        r['failure_code']=str(exc) if isinstance(exc,Rejected) else type(exc).__name__
    u=resource.getrusage(resource.RUSAGE_SELF)
    r.update(wall_s=time.monotonic()-start,cpu_s=u.ru_utime+u.ru_stime,peak_rss_kib=u.ru_maxrss,completed_at=now())
    r['verdict']='ADMIT_PREFIX_COUNTS' if all(r['gates']) and r['cpu_s']<=300 else 'HOLD'
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(r,indent=2)+'\n')

if __name__=='__main__':
    resource.setrlimit(resource.RLIMIT_CPU,(300,305))
    run()
