"""Independent raw archive inspection, source digest checks and replay."""
import argparse,base64,collections,hashlib,json,pathlib,resource,sqlite3,time,zlib
from runtime import evidence_archive,async_review

def sha(x):return hashlib.sha256(x).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()

def audit(assets,prior,summary,out):
    t=time.perf_counter()
    p=out/"archive.db";receipt=json.loads((out/"receipt.json").read_text())
    expected_summary=json.loads(summary.read_text());raw=prior.read_bytes();assert sha(raw)==expected_summary["receipt_sha256"]
    proof={(r["case"],r["stage"]):r for r in json.loads(raw)["rows"] if r["policy"]=="proof"}
    cases=[i for i in range(216) if i%8<2]
    conn=sqlite3.connect(p)
    objects={k:b for k,b in conn.execute("SELECT digest,data FROM objects")}
    assert all(sha(b)==k for k,b in objects.items())
    bundle_hash=receipt["bundle_hash"];files=json.loads(zlib.decompress(objects[bundle_hash]))
    bytes_count=0
    for name,x in files.items():
        actual=base64.b64decode(x,validate=True);assert actual==(assets/name).read_bytes();bytes_count+=len(actual)
    assert len(files)==59 and bytes_count==receipt["source_bytes"]
    snaps={(c,g,r):(ch,ex,ob,av) for c,g,r,ch,ex,ob,av in conn.execute("SELECT * FROM snapshots")}
    pubs={(c,g,r):(ex,v) for c,g,r,ex,v in conn.execute("SELECT * FROM publications")}
    reviews={(c,g,r):(ex,st,v,reviewer) for c,g,r,ex,st,v,reviewer in conn.execute("SELECT * FROM reviews")}
    tickets={(c,g,r):(t,ex,group,status,v) for t,c,g,r,ex,group,status,v in conn.execute("SELECT * FROM tickets")}
    requests={(c,g,r):ex for c,g,r,ex in conn.execute("SELECT * FROM requests")}
    assert len(snaps)==432
    expected_pubs={};expected_reviews={};expected_tickets={};expected_requests={};state_counts=collections.Counter();cur_counts=collections.Counter()
    for pos,case in enumerate(cases):
        c=f"repair-{case:03d}"
        for st in range(1,9):
            g=1 if st<7 else 2;k=(c,g,st);plan=proof[case,st]
            claim={"audited_receipt":sha(raw),"catalog_bundle":bundle_hash,"proof":plan}
            ch,ex,ob,av=snaps[k]
            # Archived plan is byte exact, independently validated in prior run.
            assert objects[ch]==canon(claim) and ex==bundle_hash
            missing=st==8 and pos%5==0
            available=not missing or pos%2==0
            assert ob==(bundle_hash if available else None) and bool(av)==available
            if missing:expected_requests[k]=ex
            if not available:state="source-unavailable"
            else:
                delayed=st<8 and pos%7==0
                v=int(plan["result"]["plan"] is not None)
                expected_tickets[k]=(f"{case}-{st}-ticket",ex,"A","stale" if delayed else "resolved",v)
                if delayed:state="historical-stale"
                else:
                    state="published-advisory" if v else "published-infeasible"
                    expected_pubs[k]=(ex,v);expected_reviews[k]=(ex,st,v,"A")
            state_counts[state]+=1
            if st==8:
                cur_counts[state]+=1
                live=conn.execute("SELECT case_id,goal,revision,claim,expected,observed,available FROM cases WHERE case_id=?",(c,)).fetchone()
                assert live==(c,g,st,ch,ex,ob,av)
    assert pubs==expected_pubs and reviews==expected_reviews and tickets==expected_tickets and requests==expected_requests
    budgets=list(conn.execute("SELECT stage,cap,used,required FROM dispatch_budget ORDER BY stage"))
    assert budgets==[(i,54,54 if i<8 else 49,1) for i in range(1,9)]
    journal=list(conn.execute("SELECT seq,event_id,envelope,outcome,replay FROM journal ORDER BY seq"))
    outcomes=collections.Counter(row[3] for row in journal)
    # After-commit child exit has no caller acknowledgment; the committed event
    # appears in the journal in addition to its counted retry acknowledgment.
    assert outcomes==collections.Counter(receipt["outcomes"])+collections.Counter({"observed-verified":1})
    assert [(r[3],r[4]) for r in journal if r[1]=="1-1-observe"]==[("observed-verified",0),("observed-verified",1)]
    assert len(journal)==receipt["journal_attempts"]
    assert sum(row[4] for row in journal)==17 # one recovered after-commit observation, 8 repeated assign + result
    assert sum(v[3]=="stale" for v in tickets.values())==56
    conn.close()
    z=time.perf_counter();evidence_archive.replay(p,out/"restored.db");replay_s=time.perf_counter()-z
    restored=async_review.snapshot(out/"restored.db")
    assert sha(canon(restored))==receipt["authority_sha256"]
    assert sha(canon(evidence_archive.archive_manifest(out/"restored.db")))==receipt["archive_manifest_sha256"]
    assert receipt["exit_codes"]==[73,74] and all(receipt["controls"].values()) and all(receipt["cli"].values())
    result=dict(scopes=432,source_files=len(files),raw_bytes=bytes_count,states=dict(state_counts),current=dict(cur_counts),tickets=len(tickets),requests=len(requests),publications=len(pubs),stale=56,journal=len(journal),cached_ack=17,budgets=budgets,gates=dict(scopes=True,source_replay=True,delayed=True,controls=True,crashes=True),timing=dict(wall_s=time.perf_counter()-t,replay_s=replay_s,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    (out/"audit.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("assets",type=pathlib.Path);p.add_argument("prior",type=pathlib.Path);p.add_argument("summary",type=pathlib.Path);p.add_argument("out",type=pathlib.Path);a=p.parse_args();audit(a.assets,a.prior,a.summary,a.out)
