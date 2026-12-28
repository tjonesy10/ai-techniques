"""X430 candidate generation. Never reads reference fields."""
import argparse, hashlib, json, subprocess, sys, time, resource
from pathlib import Path
from tools.x271_model_probe import STATES
ROOT=Path(__file__).resolve().parents[1]
SOURCE="bd1369897c0ddf4098da979db01153b3745caff08f748ad547844f9a58de313b"
BARE="Extract the requested fields from TEXT. Return exactly one JSON object with the named keys and requested JSON types. Do not guess."
SKILL=(" Read the field map first. Copy strings literally, preserving punctuation and capitalization; collapse internal repeated whitespace. "
       "For numbers remove currency signs and thousands separators, keep decimal and minus signs. "
       "Map yes, y, paid, approved, confirmed, active, included, required to true; no, n, unpaid, denied, cancelled, inactive, not included, not required to false. "
       "Use the most specific label, never confuse vendor with buyer or recipient, total with subtotal, tax or unit price. Later explicit corrections supersede earlier values. "
       "No prose, markdown, extra keys, or labels as values.")
def read(path):
    b=path.read_bytes()
    assert hashlib.sha256(b).hexdigest()==SOURCE
    return [(r["id"], r["input"]) for r in map(json.loads,b.splitlines())]
def run(source,workspace,out):
    family,name,rev,sha,loops=STATES["dory1"]; rt=workspace/family/"llama.cpp"; weights=workspace/family/name
    assert subprocess.check_output(["git","-C",str(rt),"rev-parse","HEAD"],text=True).strip()==rev
    with weights.open("rb") as f: assert hashlib.file_digest(f,"sha256").hexdigest()==sha
    out.mkdir(parents=True,exist_ok=True); exe=out/"probe"; lib=rt/"build/bin"
    subprocess.run(["g++","-O2","-std=c++17","-I",str(rt/"include"),"-I",str(rt/"ggml/include"),str(ROOT/"tools/x310_json_probe.cpp"),"-L",str(lib),"-Wl,-rpath,"+str(lib),"-lllama","-lggml","-lggml-base","-pthread","-o",str(exe)],check=True)
    rows=read(source)
    with (out/"inputs.tsv").open("w") as f:
        for i,(k,inp) in enumerate(rows):
            for arm in (("bare","skill") if i%2==0 else ("skill","bare")):
                prompt=BARE+(SKILL if arm=="skill" else "")+"\n\n"+inp+"\nOutput:"
                f.write(k+"-"+arm+"\t"+prompt.encode().hex()+"\n")
    start=time.perf_counter()
    with (out/"inputs.tsv").open() as i,(out/"model.tsv").open("w") as o,(out/"model.log").open("w") as l:
        try: status=subprocess.run([str(exe),str(weights),str(loops)],stdin=i,stdout=o,stderr=l,timeout=720).returncode
        except subprocess.TimeoutExpired: status=124
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    (out/"receipt.json").write_text(json.dumps(dict(exit=status,wall_s=time.perf_counter()-start,child_cpu_s=r.ru_utime+r.ru_stime,child_peak_rss_kib=r.ru_maxrss))+"\n")
    print((out/"receipt.json").read_text())
    return status
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("workspace",type=Path);p.add_argument("out",type=Path);a=p.parse_args();sys.exit(run(a.source,a.workspace,a.out))
