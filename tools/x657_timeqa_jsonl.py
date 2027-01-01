"""Separate source qualification without changing X656's failed array contract."""
import argparse
import json
from pathlib import Path
from tools.x656_timeqa_admission import SOURCES, verify, sha, project, census, strict_object

def parse_lines(raw):
    lines=raw.decode("utf-8").splitlines()
    if not lines or any(not line.strip() for line in lines):
        raise ValueError("missing or empty JSONL record")
    return [json.loads(line,object_pairs_hook=strict_object) for line in lines]

def run(directory):
    projections, identities = {}, {}
    for mode,(size,blob) in SOURCES.items():
        raw=(directory/f"{mode}.json").read_bytes()
        if not verify(raw,size,blob):
            raise ValueError("source identity")
        identities[mode]={"bytes":len(raw),"git_blob":blob,"sha256":sha(raw)}
        projections[mode]=project(parse_lines(raw))
    report=census(projections)
    report["sources"]=identities
    report["gates"]=[True,True,True,report["disjoint"],all(g["documents"]>=12 and min(g["rows"].values())>=12 for g in report["cohorts"])]
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("directory",type=Path)
    a=p.parse_args()
    print(json.dumps(run(a.directory),sort_keys=True,indent=2))
