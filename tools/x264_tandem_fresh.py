"""Only new selection and audit glue; X262/X263 search algorithms unchanged."""
import hashlib,json,sys,time,resource
from collections import defaultdict
from pathlib import Path
from tools import x260_tandem_short as b
from tools import x262_tandem_search as search
from tools import x262_tandem_audit as audit
from tools import x263_tandem_astar as astar
from tools import x263_tandem_audit as astar_audit

def selected(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=search.INPUT_SHA:raise ValueError("input digest")
    groups=defaultdict(list)
    for line in raw.splitlines():
        r=json.loads(line)
        if b.SHORT in r["prompt"]:
            k=hashlib.sha256(r["prompt"].split("[Options]",1)[0].encode()).hexdigest()
            groups[k].append(r)
    if len(groups)!=200 or any(len(v)!=8 for v in groups.values()):raise ValueError("context census")
    keys=sorted(groups)
    return [(k,sorted(groups[k],key=lambda x:x["id"])) for k in keys[12:24]]

def main():
    mode=sys.argv.pop(1)
    search.selected=selected
    if mode=="bfs":search.main()
    elif mode=="astar":astar.main()
    elif mode=="audit-bfs":
        started=time.process_time()
        r=audit.audit(sys.argv[1],sys.argv[2],json.loads(Path(sys.argv[3]).read_bytes()))
        print(json.dumps({**r,"audit_cpu_s":time.process_time()-started,"audit_peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},sort_keys=True))
    elif mode=="audit-astar":
        prior_digest=sys.argv.pop()
        astar_audit.PRIOR=prior_digest
        astar_audit.main()
    else:raise ValueError("mode")
if __name__=="__main__":main()
