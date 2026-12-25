"""Run each cache policy on identical generated workloads."""
import time,json,sys
from pathlib import Path
from derived_memory import DerivedMemory,canonical,digest
from fixture import workload,POLICIES
def main():
    report={"cases":[]}
    for seed,width in [(6401,1),(6402,8)]:
        initial,views,steps=workload(seed,width);fixture_sha=digest([initial,[[v.group,v.op] for v in views],steps])
        for policy in POLICIES:
            t=time.perf_counter();mem=DerivedMemory(initial,views,policy);rows=[]
            for changes,requests in steps:
                mem.apply(changes)
                rows.extend(mem.read(i) for i in requests)
            elapsed=time.perf_counter()-t
            report["cases"].append({"seed":seed,"width":width,"fixture_sha":fixture_sha,"policy":policy,"rows":rows,"metrics":{"hits":mem.hits,"misses":mem.misses,"source_rows_examined":mem.scans,"dependency_checks":mem.checks,"cache_bytes":mem.storage(),"elapsed_seconds":elapsed}})
    Path("report.json").write_text(canonical(report))
    print([(c["seed"],c["policy"],c["metrics"]) for c in report["cases"]])
if __name__=="__main__":main()
