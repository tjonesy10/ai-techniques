"""Frozen source-only cohort and identical compact tool-plan prompts at two depths."""
import hashlib, json, subprocess, time, resource, argparse
from pathlib import Path
from tools.x271_model_probe import STATES

SOURCE="e7c9999e2eaaa2bea87776bc55e2b0913a0cf089f4b6817c7644554547df22c1"
OPS=frozenset("add subtract multiply divide inverse negate power sqrt factorial choose permutation floor log gcd lcm remainder reminder speed rectangle_area rectangle_perimeter circle_area circumface square_area square_perimeter square_edge_by_area square_edge_by_perimeter triangle_area rhombus_area diagonal volume_cylinder volume_cube volume_cone volume_sphere cube_edge_by_volume surface_cube surface_cylinder surface_sphere negate_prob".split())
def cohort(path):
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==SOURCE
    eligible=[]
    for i,line in enumerate(raw.splitlines()):
        row=json.loads(line)
        if i==0:continue  # one format example inspected before freezing
        tools=row["tools"]
        if not {"add","subtract","multiply","divide","inverse"} <= {t["name"] for t in tools}:continue
        if len(row["input"])>400 or len(tools)>11:continue
        if any(t["name"] not in OPS or set(t["output_parameters"])!={"result"} or set(t["parameters"])!={f"arg_{j}" for j in range(len(t["parameters"]))} or not 1<=len(t["parameters"])<=2 for t in tools):continue
        eligible.append(row)
    return sorted(eligible,key=lambda r:hashlib.sha256(("x432:"+r["sample_id"]).encode()).digest())[:12]

def prompt(row):
    signatures=[]
    for t in row["tools"]:
        fields=", ".join(v["description"] for _,v in sorted(t["parameters"].items()))
        signatures.append(f'{t["name"]}({fields})')
    return ("Solve using only the following tools. Return JSON {\"steps\":[[\"tool\",argument1,argument2],...]}. "
            "Use numbers or strings \"r1\", \"r2\", etc. to reference the result of a previous step (1-based). "
            "No forward references. Last step is the answer. Use a sequence of operations, not just an answer number. "
            "Example for 2 times (3 plus 4): {\"steps\":[[\"add\",3,4],[\"multiply\",2,\"r1\"]]}. "
            "At most six steps. Return only JSON.\nTools:\n"+"\n".join(signatures)+"\nQuestion: "+row["input"]+"\nJSON:")
def grammar(row):
    def lit(s):return json.dumps(s)
    g=['root ::= "{" ws "\\"steps\\"" ws ":" ws "[" ws step (ws "," ws step){0,5} ws "]" ws "}"',r'ws ::= [ \t\n\r]*',
       'step ::= '+" | ".join(" ".join([lit("["),"ws",lit(json.dumps(t["name"])), "ws"]+sum(([lit(","),"ws","arg","ws"] for _ in t["parameters"]),[])+[lit("]")]) for t in row["tools"]),
       r'arg ::= number | "\"" "r" [1-6] "\""',r'number ::= "-"? ("0" | [1-9] [0-9]{0,11}) ("." [0-9]{1,10})?']
    return "\n".join(g)+"\n"
def main():
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("workspace",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
    family,name,rev,sha,_=STATES["dory1"];rt=a.workspace/family/"llama.cpp";weights=a.workspace/family/name;lib=rt/"build/bin"
    assert subprocess.check_output(["git","-C",str(rt),"rev-parse","HEAD"],text=True).strip()==rev
    with weights.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==sha
    a.out.mkdir(parents=True,exist_ok=True); exe=a.out/"probe";start=time.perf_counter()
    subprocess.run(["g++","-O2","-std=c++17","-I",str(rt/"include"),"-I",str(rt/"ggml/include"),str(Path(__file__).with_name("x431_grammar_probe.cpp")),"-L",str(lib),"-Wl,-rpath,"+str(lib),"-lllama","-lggml","-lggml-base","-pthread","-o",str(exe)],check=True)
    s=time.process_time();rows=cohort(a.source)
    assert len(rows)==12
    (a.out/"inputs.tsv").write_text("".join("\t".join([r["sample_id"],prompt(r).encode().hex(),grammar(r).encode().hex()])+"\n" for r in rows))
    source_cpu=time.process_time()-s
    for depth in (1,4):
        with (a.out/"inputs.tsv").open() as i,(a.out/f"model-{depth}.tsv").open("w") as o,(a.out/f"model-{depth}.log").open("w") as l:
            try: status=subprocess.run([str(exe),str(weights),str(depth)],stdin=i,stdout=o,stderr=l,timeout=900).returncode
            except subprocess.TimeoutExpired:status=124
        if status!=0:raise RuntimeError(f"depth {depth} exit {status}")
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    receipt=dict(exit=0,wall_s=time.perf_counter()-start,child_cpu_s=r.ru_utime+r.ru_stime,child_peak_rss_kib=r.ru_maxrss,source_cpu_s=source_cpu)
    (a.out/"receipt.json").write_text(json.dumps(receipt)+"\n");print(receipt)
if __name__=="__main__":main()
