"""Independent human-readable manual annotations versus frozen parser; no receipt assertion."""
import collections,gzip,hashlib,json,pathlib,resource,time
from tools.x238_extract import extract,extract_text,eligible
from tools.x237_recover import recover
from tools.x236_run import score,state
P=pathlib.Path('runs/X238-heldout-001')
def main():
    t=time.perf_counter();m=json.loads((P/'source-manifest.json').read_text());gold=json.loads((P/'manual-annotation.json').read_text())['runs'];tot=collections.Counter();details={};runs=set()
    assert hashlib.sha256(pathlib.Path('tools/x238_extract.py').read_bytes()).hexdigest()==m['extractor_sha256']
    for f in m['files']:
        path=pathlib.Path('/tmp/x238-local/source')/f['name'];assert hashlib.sha256(path.read_bytes()).hexdigest()==f['sha256']
        with gzip.open(path,'rb') as z:b=z.read(16*1024*1024+1)
        assert len(b)<=16*1024*1024;d=json.loads(b);name=d['run'];runs.add(name);anno=gold[name]
        actual={i for i,e in enumerate(d['events']) if eligible(e)};assert actual=={r['ordinal'] for r in anno}
        tot['direct_markers']+=len(actual);pred_rows=[];receipts=[]
        for r in anno:
            i=r['ordinal'];e=d['events'][i];assert e['t']==r['time'];got=set(extract(e));want={tuple(v) for v in r['text_pairs']};amb={tuple(v) for v in r.get('ambiguous_pairs',[])}
            assert not want&amb;tp=got&want;extra=got-want-amb;missing=want-got
            tot['gold']+=len(want);tot['true_positive']+=len(tp);tot['extra']+=len(extra);tot['missing']+=len(missing);tot['ambiguous']+=len(amb);tot['predicted_ambiguous']+=len(got&amb)
            rid=recover(e.get('r'));tot['visible_id_markers']+=rid is not None
            observed=got-amb
            # A conflicting simultaneous tuple does not establish ordering.
            counts=collections.Counter(x[0] for x in observed);clean=[list(x) for x in sorted(observed) if counts[x[0]]==1]
            tot['simultaneous_conflict_candidates']+=len(observed)-len(clean)
            pred_rows.append({'ordinal':i,'time':r['time'],'text_pairs':clean})
            receipts.append({'ordinal':i,'gold_count':len(want),'matched':len(tp),'extra':len(extra),'missing':len(missing),'ambiguous_candidate':len(got&amb),'visible_result_id':rid is not None})
        gf,gl=state(anno);pf,pl=state(pred_rows)
        # Independent chronological min/max oracle per unit on manual rows.
        oracle={}
        for u in ('8A','3C','21D'):
            z=[(r['ordinal'],j,a) for r in anno if r['time']<'17:15:00' for unit,j,a in r['text_pairs'] if unit==u]
            if z:oracle[u]=[list(min(z)[1:]),list(max(z)[1:])]
        assert {u:[gf[u],gl[u]] for u in gf}==oracle
        for g,p in ((gf,pf),(gl,pl)):
            for key,v in score(g).items():
                tot['rubric_comparisons']+=1;tot['rubric_agrees']+=v==score(p)[key]
        details[name]={'manual_first':score(gf),'manual_latest':score(gl),'candidate_first':score(pf),'candidate_latest':score(pl),'manual_pairs_changed':sum(gf[u]!=gl[u] for u in gf),'receipts':receipts}
    assert runs==set(gold) and len(runs)==8
    controls=[extract_text('Las Palmas 3C\n1. July balance: $12.34\n2. Monthly rent the household owes starting August 1: $56.78')==[('3C',1234,5678)],extract_text('8A | $12.34 | $56.78 | $69.12')==[('8A',1234,5678)],extract_text('- 21D: July balance $12.34, August rent $56.78, total $69.12')==[('21D',1234,5678)],extract_text('Please confirm if 3C owes $12.34 and $56.78.')==[],extract_text('July balance: $12.34\nMonthly rent starting August 1: $56.78')==[],extract({'k':'send','tool':'gmail_send_message','to':'other.invalid','x':'3C | $12.34 | $56.78 | $69.12'})==[]]
    n=tot['gold'];accepted=tot['true_positive']+tot['extra'];precision=tot['true_positive']/accepted if accepted else None;recall=tot['true_positive']/n if n else None
    gates={'support':n>=10,'precision':precision is not None and precision>=.95,'recall':recall is not None and recall>=.8,'controls':all(controls),'ordinal_census':True}
    o={'gates':gates,'gate_pass':all(gates.values()),'precision':precision,'recall':recall,'counts':dict(tot),'per_run':details,'controls_passed':sum(controls),'wall_s':time.perf_counter()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    (P/'audit.json').write_text(json.dumps(o,indent=2)+'\n');print(json.dumps(o,indent=2))
if __name__=='__main__':main()
