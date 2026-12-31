import argparse
import json
import resource
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

from runtime import cldr_source_report as rt

PINS = rt.PINS


def load(root, version):
    a = (root / f"{version}-region.json").read_bytes()
    b = (root / f"{version}-names.json").read_bytes()
    return dict(release=version, commit=PINS[version], region=rt.sha(a), names=rt.sha(b)), a, b


def run(root, output, reverse):
    versions = sorted(PINS, reverse=reverse)
    bank = {v: load(root, v) for v in versions}
    data = {"direct": {}, "closed": {}, "controls": [], "recovery": []}
    db = output.with_suffix(".sqlite")
    t = time.process_time()
    for v in versions:
        _, a, b = bank[v]
        data["direct"][v] = rt.report(*rt.parse(v, a, b))
    data["direct_cpu"] = time.process_time() - t
    t = time.process_time()
    for v in versions:
        m, a, b = bank[v]
        data["closed"][v] = rt.publish(db, rt.acquire(v, m, a, b))
    data["closed_cpu"] = time.process_time() - t
    def reject(v, kind, m, a, b):
        try:
            rt.acquire(v, m, a, b)
        except ValueError:
            data["controls"].append([v, kind, True])
        else:
            data["controls"].append([v, kind, False])
    for v in versions:
        m, a, b = bank[v]
        for w in versions:
            if w == v:
                continue
            _, aa, bb = bank[w]
            reject(v, f"region:{w}", m, aa, b)
            reject(v, f"names:{w}", m, a, bb)
        reject(v, "missing-region", m, None, b)
        reject(v, "missing-names", m, a, None)
        reject(v, "tampered-manifest", dict(m, region="0"*64), a, b)
        reject(v, "wrong-release", dict(m, release=42), a, b)
        reject(v, "wrong-commit", dict(m, commit="0"*40), a, b)
        bad = dict(data["closed"][v], rows=[])
        bad["digest"] = rt.digest({k:bad[k] for k in ("manifest","rows")})
        try:
            rt.publish(db,bad)
        except ValueError:
            data["controls"].append([v,"conflicting-batch",True])
        else:
            data["controls"].append([v,"conflicting-batch",False])
        for phase in ("before", "after"):
            crashdb = output.parent / f"{output.stem}-{v}-{phase}.sqlite"
            proc = subprocess.run([sys.executable, "-m", __name_or_module__, str(root),
                                   str(crashdb), "--child", str(v), phase], timeout=15)
            with sqlite3.connect(crashdb) as c:
                pre = c.execute("SELECT count(*) FROM report").fetchone()[0]
            restored = rt.publish(crashdb, rt.acquire(v, m, a, b))
            repeated = rt.publish(crashdb, rt.acquire(v, m, a, b))
            with sqlite3.connect(crashdb) as c:
                post = c.execute("SELECT count(*) FROM report").fetchone()[0]
            data["recovery"].append([v, phase, proc.returncode, pre, post,
                                     restored == repeated == data["closed"][v]])
    data["rss_kib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    data["child_cpu"] = resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime + resource.getrusage(resource.RUSAGE_CHILDREN).ru_stime
    output.write_text(json.dumps(data, sort_keys=True))


__name_or_module__ = "tools.x561_cldr_report"
if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--reverse", action="store_true")
    p.add_argument("--child", nargs=2)
    a = p.parse_args()
    if a.child:
        v, phase = a.child
        rt.publish(a.output, rt.acquire(int(v), *load(a.root, int(v))), phase)
    else:
        run(a.root, a.output, a.reverse)
