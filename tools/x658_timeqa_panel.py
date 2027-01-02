"""Freeze a label-blind, source-bound TimeQA development panel."""
import argparse
import json
import re
from pathlib import Path
from tools.x656_timeqa_admission import SOURCES, verify, sha, project, census
from tools.x657_timeqa_jsonl import parse_lines

YEAR = re.compile(r"\b[12][0-9]{3}\b")

def select(projections, years):
    report = census(projections)
    used = set()
    selected = []
    for mode in ("easy", "hard"):
        count = 0
        for rid, doc, question, words, qwords, has_year in sorted(projections[mode], key=lambda r:(r[1],r[2],r[0])):
            if int(doc[:8],16)%2 or doc in used or not has_year or words>1200 or qwords>40:
                continue
            used.add(doc)
            selected.append(dict(mode=mode,id_sha256=rid,document_sha256=doc,question_sha256=question,context_words=words,question_words=qwords,years=years[mode][rid]))
            count += 1
            if count == 6:
                break
    counts = {m:sum(s["mode"]==m for s in selected) for m in projections}
    return dict(rows=selected,counts=counts,cohorts=report["cohorts"],disjoint=report["disjoint"])

def run(directory, previous):
    projections, years = {}, {}
    for mode,(size,blob) in SOURCES.items():
        raw=(directory/f"{mode}.json").read_bytes()
        if not verify(raw,size,blob):
            raise ValueError("source identity")
        rows = parse_lines(raw)
        projections[mode] = project(rows)
        years[mode] = {sha(str(r["idx"]).encode()):YEAR.findall(r["question"]) for r in rows}
    p = select(projections,years)
    entries=p["rows"]
    p["gates"]=[True,p["cohorts"]==previous["cohorts"] and p["disjoint"],p["counts"]=={"easy":6,"hard":6},len({s["document_sha256"] for s in entries})==len(entries),all(s["context_words"]<=1200 and s["question_words"]<=40 and s["years"] for s in entries),all(int(s["document_sha256"][:8],16)%2==0 for s in entries)]
    return p

if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("directory",type=Path)
    a.add_argument("--previous",type=Path,default=Path("runs/X657-dev-001/receipt.json"))
    p=a.parse_args()
    print(json.dumps(run(p.directory,json.loads(p.previous.read_text())),sort_keys=True,indent=2))
