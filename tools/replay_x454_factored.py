"""Retrospective X454 defect regression, NOT a fresh holdout or human study."""
import argparse
import hashlib
import heapq
import json
import sqlite3
import tempfile
import time
import zipfile
from pathlib import Path
from runtime import report_proposals as p, schema_reports as g, tabular_views as v
from runtime.persistent_worker import canon, hash_of
from tools.x454_spider_reports import SHA, PAT, ident, literal, project, candidate_pool, lexical


def replay(archive):
    receipts = json.loads(Path("runs/X454-heldout-001/receipts.json").read_text())
    records = []
    with zipfile.ZipFile(archive) as z, tempfile.TemporaryDirectory() as td:
        train = json.loads(z.read("spider_data/train_spider.json"))
        for receipt in receipts:
            i = receipt["id"]
            r = train[i]
            agg, measure, table, col, lit = PAT.fullmatch(r["query"]).groups()
            dbid = r["db_id"]
            source = Path(td) / (dbid+".sqlite")
            if not source.exists():
                source.write_bytes(z.read(f"spider_data/database/{dbid}/{dbid}.sqlite"))
            with sqlite3.connect(source.as_uri()+"?mode=ro", uri=True) as db:
                db.execute("PRAGMA query_only=ON")
                cols = [x[1] for x in db.execute("PRAGMA table_info("+ident(table)+")")]
                rows = [list(x) for x in db.execute("SELECT * FROM "+ident(table)+" LIMIT 10001")]
                expected = db.execute(r["query"]).fetchone()[0]
            headers = {f"c{j}":h for j,h in enumerate(cols)}
            s, pr = v.expand(dbid+":"+table, [[k,h] for k,h in headers.items()], project(rows))
            val = literal(lit)
            gold = dict(filter=v.view_id("c"+str([x.lower() for x in cols].index(col.lower())), "int" if type(val) is int else "raw"),
                        value=val, agg=agg.lower(),
                        measure=v.view_id("c"+str([x.lower() for x in cols].index(measure.lower())), "int") if agg.lower()=="sum" else None)
            q = r["question"]
            options, stats = p.shortlist(q, headers, s, pr)
            assert stats["finalists"] <= 25
            if receipt["supported"]:
                full = sorted(candidate_pool(s, pr), key=lambda plan:(lexical(q, headers, plan), canon(plan)), reverse=True)
                assert options == full[:5] and len(full) == stats["full_candidates"]
                assert (gold in options) == (receipt["rank"] <= 5)
            elif i == 6809:
                assert stats["full_candidates"] > 100000
                # Independent exhaustive ordering without retaining the entire
                # Cartesian pool. This is a one-off retrospective regression.
                exact = heapq.nlargest(5, candidate_pool(s, pr),
                                       key=lambda plan:(lexical(q, headers, plan), canon(plan)))
                assert options == exact
            elif i == 5209:
                assert gold not in options and expected == 0
                # The original reference supplies the explicit typed literal,
                # simulating a user's correction. No extraction gain is scored.
                options, updated = p.shortlist(q, headers, s, pr,
                                               explicit=[{k: gold[k] for k in ("filter","value")}])
                assert updated["explicit_unobserved"] == 1
            else:
                raise AssertionError("unexpected unsupported trace")
            rec = dict(id=i, stats=stats, shortlist=hash_of(options), top5=gold in options,
                       matched_original=receipt["supported"])
            if not receipt["supported"]:
                out = Path(td) / f"report-{i}.db"
                task = str(i)
                g.install(out, 1, s, pr)
                offer = g.open_offer(out, task, 1, q, options)
                assert offer["status"] == "opened"
                assert g.generate(out, task) == {"status":"held"}
                epoch = g.set_grant(out, task, True)
                body = dict(task=task, rev=1, offer=offer["digest"], epoch=epoch,
                            mode="select" if gold in options else "correct", plan=gold)
                assert g.approve(out, body, "invalid") == {"status":"held"}
                assert g.approve(out, body, g.sign(body)) == {"status":"accepted"}
                report = g.generate(out, task)["report"]
                assert report["value"] == expected == receipt["target"] and g.read(out, task, report)
                g.install(out, 2, s, pr)
                assert not g.read(out, task, report)
                revised = g.generate(out, task)["report"]
                assert revised["value"] == expected and g.read(out, task, revised)
                if i == 5209:
                    rec["after_explicit_stats"] = updated
                rec.update(explicit_fixture=i==5209, approval_mode=body["mode"],
                           value=report["value"], revised_value=revised["value"],
                           held_unsigned_and_stale=True)
            records.append(rec)
    return records


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("archive", type=Path)
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    assert hashlib.sha256(args.archive.read_bytes()).hexdigest() == SHA
    start = time.process_time()
    records = replay(args.archive)
    cpu = time.process_time() - start
    repeated = replay(args.archive)
    assert records == repeated
    out = dict(cases=len(records), matched_original=sum(r["matched_original"] for r in records),
               fixed=[r for r in records if not r["matched_original"]],
               digest=hash_of(records), cpu_seconds=cpu, repeated=True)
    args.output.write_text(json.dumps(out, indent=2, sort_keys=True)+"\n")
    print(json.dumps(out, sort_keys=True))

if __name__ == "__main__":
    main()
