"""Source-bound blind projection, deliberately excludes publisher labels."""
import argparse
import json
from pathlib import Path
from tools.x656_timeqa_admission import SOURCES, verify, sha, normalize, project
from tools.x657_timeqa_jsonl import parse_lines

def extract(panel, rows):
    selected=[]
    for item in panel["rows"]:
        matches=[r for r in rows[item["mode"]] if sha(str(r["idx"]).encode())==item["id_sha256"]]
        if len(matches)!=1:
            raise ValueError("nonunique selected ID")
        r=matches[0]
        if (sha(normalize(r["context"]).encode())!=item["document_sha256"] or
            sha(normalize(r["question"]).encode())!=item["question_sha256"] or
            int(item["document_sha256"][:8],16)%2!=0):
            raise ValueError("source binding or split")
        selected.append({"id_sha256":item["id_sha256"],"mode":item["mode"],"context":r["context"],"question":r["question"]})
    return selected

def run(directory,panel):
    rows={}
    for mode,(size,blob) in SOURCES.items():
        raw=(directory/f"{mode}.json").read_bytes()
        if not verify(raw,size,blob):
            raise ValueError("source identity")
        rows[mode]=parse_lines(raw)
        project(rows[mode])
    return extract(panel, rows)

if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("directory",type=Path)
    a.add_argument("--panel",type=Path,default=Path("runs/X658-dev-001/panel.json"))
    z=a.parse_args()
    print(json.dumps(run(z.directory,json.loads(z.panel.read_text())),ensure_ascii=False,indent=2))
