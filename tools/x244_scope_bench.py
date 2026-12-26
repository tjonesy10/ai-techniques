"""Fresh-process matched benchmark, audit and cost accounting."""
import argparse,json,statistics,subprocess,sys,time
from pathlib import Path

def run(args):
    t=time.perf_counter();p=subprocess.run([sys.executable,"-m",*map(str,args)],check=True,capture_output=True,text=True)
    r=json.loads(p.stdout);r["subprocess_wall_s"]=time.perf_counter()-t;return r
def main(a):
    common=[a.data,a.bundle,a.registry]
    b=run(["tools.x244_scope_projection","build",*common])
    audit=run(["tools.x244_scope_projection_audit",*common,b["root_sha256"],a.receipts])
    results={"full":[],"projected":[]}
    for rep in range(5):
        # Counterbalanced sequential fresh subprocesses, not concurrent resource competition.
        for mode in (("full","projected") if rep%2==0 else ("projected","full")):
            r=run(["tools.x244_scope_projection",mode,*common,"--root",b["root_sha256"],"--receipts",a.receipts,"--repeats","100"])
            results[mode].append(r)
    median=lambda mode,field:statistics.median(r["seconds"][field] for r in results[mode])
    med={mode:{**{field:median(mode,field) for field in ("setup_wall","score_wall","setup_cpu","score_cpu")},
               "peak_rss_kib":statistics.median(r["peak_rss_kib"] for r in results[mode]),
               "subprocess_wall_s":statistics.median(r["subprocess_wall_s"] for r in results[mode])} for mode in results}
    storage=(b["bundle_bytes"]+b["registry_bytes"])/b["source_bytes"]
    rss=med["projected"]["peak_rss_kib"]/med["full"]["peak_rss_kib"]
    equivalence=all(r["all_equal"] and r["decisions"]==38400 and r["accepted"]==3100 for rs in results.values() for r in rs)
    digests={r["decision_digest"] for rs in results.values() for r in rs}
    gates={"exact":equivalence and len(digests)==1,"independent_census":audit["independent_projected_rows"]==b["projected_rows"] and audit["requests"]==b["requests"] and audit["receipt_decisions_checked"]==384,
           "controls":audit["artifact_controls_rejected"]==8,"storage":storage<=.05,"rss":rss<=.5}
    # Simple serial amortization comparison: source builder + independently attested one-time cost plus warm workers,
    # versus full-source setup each worker. Include measured full repeated scoring difference per worker.
    worker_savings=(med["full"]["setup_wall"]+med["full"]["score_wall"])-(med["projected"]["setup_wall"]+med["projected"]["score_wall"])
    build_audit=b["subprocess_wall_s"]+audit["subprocess_wall_s"]
    return {"builder":b,"audit":audit,"runs":results,"median":med,"scope_payload_fraction":storage,"worker_rss_fraction":rss,
            "amortization":{"builder_and_audit_wall_s":build_audit,"worker_savings_wall_s_per_100_passes":worker_savings,
                            "break_even_workers_continuous_estimate":build_audit/worker_savings if worker_savings>0 else None},
            "gates":gates,"gate_pass":all(gates.values())}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("data",type=Path);p.add_argument("bundle",type=Path);p.add_argument("registry",type=Path);p.add_argument("receipts",type=Path);a=p.parse_args()
    print(json.dumps(main(a),sort_keys=True,indent=2))
