"""Build a static lab site from the ledgers. Stdlib only."""
from __future__ import annotations

import argparse
import html
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.evidence import grade_finding, grade_label, linked_replication_run
from tools.lab_io import load_jsonl

CSS = """
:root { --ink:#1c1915; --muted:#5c564c; --paper:#f7f3ea; --card:#fffdf8; --line:#ddd4c4; --accent:#1f6f4a; }
* { box-sizing:border-box; }
body { margin:0; font:16px/1.5 Georgia, serif; color:var(--ink); background:var(--paper); }
header, main, footer { max-width:980px; margin:0 auto; padding:1.2rem; }
header { border-bottom:1px solid var(--line); }
nav a { margin-right:1rem; color:var(--accent); }
h1,h2,h3 { font-weight:normal; }
.muted { color:var(--muted); }
.card { background:var(--card); border:1px solid var(--line); padding:1rem; margin:1rem 0; }
table { width:100%; border-collapse:collapse; font-family:ui-sans-serif, sans-serif; font-size:14px; }
th, td { border-bottom:1px solid var(--line); text-align:left; padding:.4rem; vertical-align:top; }
.grade { font-family:ui-sans-serif, sans-serif; font-weight:700; }
svg { max-width:100%; height:auto; background:white; border:1px solid var(--line); }
code { font-family:ui-monospace, monospace; font-size:.9em; }
"""


def esc(value) -> str:
    return html.escape("" if value is None else str(value))


def page(title: str, body: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{esc(title)}</title>
<link rel="stylesheet" href="{{css}}"/>
</head>
<body>
<header>
  <p class="muted">ai-techniques laboratory</p>
  <h1>{esc(title)}</h1>
  <nav>
    <a href="{{root}}index.html">Home</a>
    <a href="{{root}}findings.html">Findings</a>
    <a href="{{root}}frontier.html">Frontier</a>
    <a href="{{root}}replications.html">Replications</a>
    <a href="{{root}}experiments.html">Experiments</a>
  </nav>
</header>
<main>
{body}
</main>
<footer class="muted">Generated from the JSONL ledgers. Not an independent scientific review. Wall power remains unmeasured.</footer>
</body>
</html>
"""


def latest_run(experiment, runs_by_id):
    chosen = None
    for run_id in experiment.get("run_ids") or []:
        run = runs_by_id.get(run_id)
        if run and run.get("status") != "aborted":
            chosen = run
    return chosen


def build(root: Path, dest: Path) -> dict[str, str]:
    experiments = load_jsonl(root / "data" / "experiments.jsonl")
    runs = {row["id"]: row for row in load_jsonl(root / "data" / "runs.jsonl")}
    replications = load_jsonl(root / "data" / "replications.jsonl") if (root / "data" / "replications.jsonl").exists() else []
    papers = load_jsonl(root / "data" / "papers.jsonl")
    questions = {row["id"]: row for row in load_jsonl(root / "data" / "questions.jsonl")}
    frontier_md = (root / "docs" / "frontier.md").read_text(encoding="utf-8") if (root / "docs" / "frontier.md").exists() else ""
    repl_by_original = {row["original_experiment_id"]: row for row in replications}

    experiments_by_id = {row["id"]: row for row in experiments}
    files = {"style.css": CSS}

    finding_rows = []
    for experiment in experiments:
        run = latest_run(experiment, runs)
        grade = grade_finding(experiment, run, repl_by_original.get(experiment["id"]), linked_replication_run(repl_by_original.get(experiment["id"]), experiments_by_id, runs))
        finding_rows.append((experiment, run, grade))

    home = [
        "<p>This is a public record of a research lab that tests capable AI under tight compute. Numbers on this site come from ledger rows and run artifacts.</p>",
        '<div class="card"><h2>Ledger counts</h2><ul>',
        f"<li>Experiments: {len(experiments)}</li>",
        f"<li>Runs: {len(runs)}</li>",
        f"<li>Papers: {len(papers)}</li>",
        f"<li>Replications: {len(replications)}</li>",
        "</ul></div>",
        '<div class="card"><h2>How to read a finding</h2><p>Evidence grades run from A (replicated held-out with intervals or multiple seeds) to D (single development run) and F (failed replication). Source-reported paper numbers are not local reproductions.</p></div>',
    ]
    files["index.html"] = page("Laboratory notebook", "\n".join(home)).replace("{css}", "style.css").replace("{root}", "")

    rows = ["<table><tr><th>ID</th><th>Grade</th><th>Status</th><th>Verdict</th></tr>"]
    for experiment, run, grade in finding_rows:
        verdict = (run or {}).get("verdict") or experiment.get("status")
        rows.append(
            f"<tr><td><a href='experiments/{esc(experiment['id'])}.html'>{esc(experiment['id'])}</a></td>"
            f"<td class='grade'>{esc(grade)}</td><td>{esc(experiment.get('status'))}</td><td>{esc(verdict)}</td></tr>"
        )
    rows.append("</table>")
    files["findings.html"] = page("Findings and evidence grades", "\n".join(rows)).replace("{css}", "style.css").replace("{root}", "")

    frontier_body = ["<p>Quality versus cost charts are generated from <code>data/frontier_points.jsonl</code>. Dominated points are those with another point at least as good on both axes.</p>"]
    point_scope = {p["family"]: p["boundary"] for p in load_jsonl(root / "data" / "frontier_points.jsonl")}
    chart_dir = root / "docs" / "frontier"
    if chart_dir.exists():
        for svg in sorted(chart_dir.glob("*.svg")):
            files[f"frontier/{svg.name}"] = svg.read_text(encoding="utf-8")
            frontier_body.append(f"<h2>{esc(svg.stem)}</h2>")
            frontier_body.append(svg.read_text(encoding="utf-8"))
            frontier_body.append(f"<p>{esc(point_scope.get(svg.stem, ''))}</p>")
    files["frontier.html"] = page("Quality versus cost", "\n".join(frontier_body)).replace("{css}", "style.css").replace("{root}", "")

    repl_rows = ["<table><tr><th>Audit</th><th>Original</th><th>Verdict</th><th>Notes</th></tr>"]
    for row in replications:
        repl_rows.append(
            f"<tr><td>{esc(row['experiment_id'])}</td><td>{esc(row['original_experiment_id'])}</td>"
            f"<td>{esc(row['verdict'])}</td><td>{esc(row.get('notes'))}</td></tr>"
        )
    repl_rows.append("</table>")
    files["replications.html"] = page("Replication audits", "\n".join(repl_rows)).replace("{css}", "style.css").replace("{root}", "")

    exp_index = ["<ul>"]
    for experiment, run, grade in finding_rows:
        exp_index.append(f"<li><a href='experiments/{esc(experiment['id'])}.html'>{esc(experiment['id'])}</a> — {esc(experiment.get('title'))}</li>")
        qbits = []
        for qid in experiment.get("question_ids") or []:
            question = questions.get(qid)
            qbits.append(f"{qid}: {question.get('question') if question else ''}")
        body = [
            f"<p class='muted'>Grade {esc(grade)} — {esc(grade_label(grade))}</p>",
            f"<div class='card'><h2>Hypothesis</h2><p>{esc(experiment.get('hypothesis'))}</p>",
            f"<p><strong>Baseline.</strong> {esc(experiment.get('baseline'))}</p>",
            f"<p><strong>Acceptance.</strong> {esc(experiment.get('acceptance'))}</p></div>",
            "<div class='card'><h2>Questions</h2><ul>" + "".join(f"<li>{esc(bit)}</li>" for bit in qbits) + "</ul></div>",
        ]
        if run:
            body.append(
                "<div class='card'><h2>Latest run</h2>"
                f"<p><code>{esc(run['id'])}</code></p>"
                f"<p>{esc(run.get('verdict'))}</p>"
                f"<p class='muted'>Report: {esc(run.get('report'))}</p>"
                f"<p class='muted'>Protocol: {esc(run.get('protocol'))}</p>"
                f"<p>Wall power: {esc(run.get('wall_power_w'))}; energy joules: {esc(run.get('total_energy_j'))}</p></div>"
            )
        files[f"experiments/{experiment['id']}.html"] = (
            page(f"{experiment['id']}: {experiment.get('title')}", "\n".join(body))
            .replace("{css}", "../style.css")
            .replace("{root}", "../")
        )
    exp_index.append("</ul>")
    files["experiments.html"] = page("Experiments", "\n".join(exp_index)).replace("{css}", "style.css").replace("{root}", "")
    files["frontier-source.md"] = frontier_md
    return files


def write_site(root: Path, dest: Path) -> None:
    files = build(root, dest)
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    for relative, content in files.items():
        path = dest / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def check_site(root: Path, dest: Path) -> list[str]:
    files = build(root, dest)
    errors = []
    for relative, content in files.items():
        path = dest / relative
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            errors.append(f"site/{relative} is stale or missing")
    return errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=ROOT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    dest = root / "site"
    if args.check:
        errors = check_site(root, dest)
        if errors:
            print("\n".join(errors[:20]), file=sys.stderr)
            print("Run: python3 tools/build_site.py", file=sys.stderr)
            return 1
        print("VALID: site matches the ledgers")
        return 0
    write_site(root, dest)
    print(f"WROTE: {dest.relative_to(root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
