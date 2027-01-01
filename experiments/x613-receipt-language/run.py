"""Developmental finite receipt matrix, independent oracle, paired mutation cycles."""
import argparse, hashlib, json, os, pathlib, resource, shutil, statistics, subprocess, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def total_children():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime + r.ru_stime

def golden():
    # Build categorical oracle directly by fault category, independent of release function.
    out = []
    for flags in range(4096):
        for state in ("absent", "identical", "different"):
            if any((flags >> bit) & 1 for bit in range(6)):
                out.append("0")
            elif any((flags >> bit) & 1 for bit in range(6, 12)):
                out.append("1")
            else:
                out.append({"absent": "2", "identical": "3", "different": "4"}[state])
    return ("\n".join(out)+"\n").encode()

MUT = [
    ("allowed", "!grant.allowed || ", ""),
    ("nonzero_revision", "revision == 0 || ", ""),
    ("revision_match", "grant.revision != revision ||", ""),
    ("actor", "grant.actor != actor || ", ""),
    ("scope", "grant.scope != expected.scope || ", ""),
    ("key", " || grant.key != expected.key", ""),
    ("authentication", "!authenticated || ", ""),
    ("binding", "observed.binding != expected || ", ""),
    ("effect", " || observed.effect == 0", ""),
]
class Arm:
    def __init__(self, lang, root, home, args):
        self.lang, self.root, self.home = lang, root, home
        self.home.mkdir(exist_ok=True,parents=True)
        self.env = {"HOME":str(home), "PATH":args.rust.parent.as_posix()+":"+args.clang.parent.as_posix()+":/usr/bin:/bin",
                    "LD_LIBRARY_PATH":str(args.clang_lib), "LANG":"C", "BLOOD_JOBS":"1",
                    "BLOOD_CPU":"generic", "CARGO_BUILD_JOBS":"1","CARGO_NET_OFFLINE":"true"}
        if lang == "rust":
            self.commands = {"check":[str(args.rust),"check","--offline"],
                             "test":[str(args.rust),"test","--offline"],
                             "build":[str(args.rust),"build","--offline"]}
            self.src = root/"src/receipt.rs"; self.binary = root/"target/debug/receipt-language"
        else:
            self.commands = {"check":[str(args.blood),"check"],
                             "test":[str(args.blood),"test","--engine","native","--dev"],
                             "build":[str(args.blood),"build","--dev","--offline","-o","receipt_language"]}
            self.src = root/"receipt.blood"; self.binary = root/"receipt_language"
    def run(self, name, failure=False):
        t=time.perf_counter(); c=total_children()
        cmd = self.commands[name] if name != "output" else [str(self.binary)]
        p=subprocess.run(cmd,cwd=self.root,env=self.env,capture_output=True,timeout=90)
        row=dict(operation=name,wall_s=time.perf_counter()-t,cpu_s=total_children()-c,returncode=p.returncode,
                 stdout_sha256=hashlib.sha256(p.stdout).hexdigest(),stderr_tail=p.stderr.decode(errors="replace")[-400:])
        if failure:
            log=p.stdout+p.stderr
            if p.returncode==0 or (self.lang=="rust" and b"test result: FAILED." not in log) or (self.lang=="blood" and b"failed=1" not in log):
                raise RuntimeError(f"{self.lang} mutation not detected by actual test: {log[-2000:]!r}")
        elif p.returncode:
            raise RuntimeError(f"{self.lang} {cmd} failed: {(p.stdout+p.stderr)[-2000:]!r}")
        if name=="output":
            if p.stdout!=golden():
                raise RuntimeError(f"{self.lang} oracle mismatch")
            row["exact_rows"]=12288
        return row
    def mutation(self, name, before, after):
        original=self.src.read_text()
        if original.count(before)!=1:
            raise RuntimeError(f"{name}: occurrence count {original.count(before)}")
        self.src.write_text(original.replace(before,after))
        try:
            check=self.run("check")
            bad=self.run("test",failure=True)
        finally:
            self.src.write_text(original)
        good=self.run("test")
        # Include actual edit/restore overhead in cycle timing at caller.
        return [check,bad,good]
    def footprint(self):
        files=(p for d in (self.root,self.home) for p in d.rglob("*") if p.is_file() and not p.is_symlink())
        return {"binary_bytes":self.binary.stat().st_size,"workspace_home_bytes":sum(p.stat().st_size for p in files)}

def make(root, parent, lang, args):
    dest=root/lang
    shutil.copytree(HERE/lang,dest,ignore=shutil.ignore_patterns("target","receipt_language","Cargo.lock",".blood",".cache"))
    return Arm(lang,dest,parent/lang,args)
def main():
    ap=argparse.ArgumentParser()
    for x in ("rust","blood","clang","clang-lib"):
        ap.add_argument("--"+x,required=True,type=pathlib.Path)
    ap.add_argument("--out",required=True,type=pathlib.Path)
    a=ap.parse_args()
    timings={"warm":{},"clean":{},"mutations":{},"initial":{},"footprint":{}}
    langs=("rust","blood")
    with tempfile.TemporaryDirectory(prefix="x613-",dir="/tmp") as path:
        root=pathlib.Path(path)
        work=root/"warm"; work.mkdir()
        arms={l:make(work,root/"homes",l,a) for l in langs}
        for l,arm in arms.items():
            timings["initial"][l]=[arm.run(x) for x in ("check","test","build","output")]
        for rep in range(5):
            for l in (langs if rep%2==0 else langs[::-1]):
                for cmd in ("check","test","build","output"):
                    timings["warm"].setdefault(l,[]).append(arms[l].run(cmd))
        for rep in range(3):
            p=root/f"clean{rep}";p.mkdir()
            for l in (langs if rep%2==0 else langs[::-1]):
                arm=make(p,p/"home",l,a)
                timings["clean"].setdefault(l,[]).append([arm.run("build"),arm.run("output")])
        for i,name in enumerate([x[0] for x in MUT]+["prior_equality","none","conflict"]):
            for l in (langs if i%2==0 else langs[::-1]):
                if i < len(MUT):
                    _,old,new=MUT[i]
                elif name=="prior_equality":
                    old,new=("if p == observed","if p != observed")
                elif name=="none":
                    old,new=("None => Decision::First","None => Decision::Replay") if l=="rust" else (".None => .First",".None => .Replay")
                else:
                    old,new=("Some(_) => Decision::Conflict","Some(_) => Decision::Replay") if l=="rust" else (".Some(_) => .Conflict",".Some(_) => .Replay")
                # Removing the pattern guard makes later branch unreachable but still valid;
                # see compiler result and require actual failing test.
                t=time.perf_counter(); cpu=total_children()
                result=arms[l].mutation(name,old,new)
                row={"name":name,"wall_s":time.perf_counter()-t,"cpu_s":total_children()-cpu,"steps":result}
                timings["mutations"].setdefault(l,[]).append(row)
                print(l,name,round(row["wall_s"],3),flush=True)
        for l,arm in arms.items():
            timings["restored_"+l]=[arm.run("build"),arm.run("output")]
            timings["footprint"][l]=arm.footprint()
            timings["source_sha_"+l]=digest(arm.src)
    summary={}
    for l in langs:
        summary[l]={"warm_median_s":{cmd:statistics.median(r["wall_s"] for r in timings["warm"][l] if r["operation"]==cmd) for cmd in ("check","test","build")},
                    "clean_median_s":statistics.median(r[0]["wall_s"] for r in timings["clean"][l]),
                    "mutation_median_s":statistics.median(r["wall_s"] for r in timings["mutations"][l]),
                    "caught":len(timings["mutations"][l]),"correct_native_rows_per_output":12288,
                    **timings["footprint"][l]}
    a.out.write_text(json.dumps({"summary":summary,"measurements":timings},indent=2)+"\n")
    print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
