"""Actual prior plans + independently reconstructed next case epoch."""
import bisect,collections,json,pathlib,sys
from tools.x218_prepare import blob,sha
def run(ref,outbox,manifest,out):
    m=json.loads(manifest.read_bytes());rr=(ref/'visible.json').read_bytes();tr=(ref/'expected.json').read_bytes();ob=outbox.read_bytes()
    assert sha(rr)==m['visible_sha256'] and sha(tr)==m['reference_sha256'] and sha(ob)==m['outbox_sha256']
    rows=json.loads(rr);truth=json.loads(tr);plans=json.loads(ob)
    epochs=collections.defaultdict(list);count=collections.Counter()
    for i,(row,y) in enumerate(zip(rows,truth,strict=True)):
        seed=row['seed']
        if row['class']!='report_cutoff':
            k=(seed,y['case']);count[k]+=1;epochs[k].append((i,count[k]))
            if y['action'] is not None:assert y['action']['epoch']==count[k]
        else:
            for case,a in y['followups'].items():
                k=(seed,case);count[k]+=1;epochs[k].append((i,count[k]));assert a['epoch']==count[k]
    by=collections.defaultdict(list)
    for p in plans:
        x=p['payload'];k=(x['seed'],x['case']);seq=epochs[k];pos=bisect.bisect_right(seq,(x['position'],10**9));assert seq[pos-1]==(x['position'],x['intent']['epoch'])
        if pos<len(seq):
            nxt,ep=seq[pos];by[x['intent']['operation']].append((sha(blob(['X228',p['id']])),{'plan':p,'next_position':nxt,'next_epoch':ep}))
    assert len(by)==7 and all(len(v)>=16 for v in by.values())
    chosen=[r for _,vals in sorted(by.items()) for _,r in sorted(vals,key=lambda x:x[0])[:16]]
    out.mkdir(parents=True,exist_ok=False);(out/'origins.json').write_bytes(blob(chosen)+b'\n')
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
