"""Check resource registry structure; does not verify source claims or licenses."""
import datetime
import json
from pathlib import Path

def main():
    root=Path(__file__).resolve().parents[1]
    qs={json.loads(line)["id"] for line in (root/"data/questions.jsonl").read_text().splitlines()}
    rows=[json.loads(line) for line in (root/"resources/huggingface.jsonl").read_text().splitlines()]
    fields={"dataset_id","revision","url","card_url","metadata_checked","gated","declared_license","role","question_ids","priority","scope","proposed_use","constraints","status"}
    ids=set()
    for row in rows:
        assert fields<=row.keys()
        ident=row["dataset_id"]
        assert ident not in ids and ident.count("/")==1
        ids.add(ident)
        revision=row["revision"]
        assert len(revision)==40 and all(c in "0123456789abcdef" for c in revision)
        assert row["card_url"]=="https://huggingface.co/datasets/"+ident
        assert row["url"]==row["card_url"]+"/tree/"+revision
        datetime.date.fromisoformat(row["metadata_checked"])
        assert row["question_ids"] and set(row["question_ids"])<=qs
        assert row["priority"] in ("A","B","C")
        assert not row["gated"] or row["priority"]=="C"
        assert row["scope"] and row["proposed_use"] and row["constraints"]
    print(f"VALID: {len(rows)} distinct pinned dataset resources")

if __name__=="__main__":
    main()
