"""Build docs/frontier.md and SVG charts from frontier_points.jsonl. Stdlib only."""
from __future__ import annotations

import argparse
import json
import math
import re
from xml.sax.saxutils import escape
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.lab_io import load_jsonl


def comparison_signature(point: dict) -> tuple:
    return tuple(point.get(k) for k in
                 ("family","quality_metric","quality_direction","cost_metric","cost_unit","cost_kind","boundary"))


def usable(point: dict) -> bool:
    return (all(isinstance(x,str) and bool(x.strip()) for x in comparison_signature(point))
            and point["quality_direction"] in {"higher","lower"}
            and point["cost_kind"] in {"measured","estimated"}
            and all(type(point.get(k)) in (int,float) and math.isfinite(point[k]) for k in ("quality_value","cost_value"))
            and point["cost_value"] >= 0)


def dominates(a: dict, b: dict) -> bool:
    if not usable(a) or not usable(b) or comparison_signature(a) != comparison_signature(b):
        return False
    aq = a["quality_value"] if a["quality_direction"] == "higher" else -a["quality_value"]
    bq = b["quality_value"] if b["quality_direction"] == "higher" else -b["quality_value"]
    return aq >= bq and a["cost_value"] <= b["cost_value"] and (aq > bq or a["cost_value"] < b["cost_value"])


def mark_frontier(points: list[dict]) -> list[dict]:
    marked = []
    for point in points:
        dominated_by = [other["id"] for other in points if other["id"] != point["id"] and dominates(other, point)]
        row = dict(point)
        row["on_frontier"] = not dominated_by and usable(point)
        row["dominated_by"] = dominated_by
        marked.append(row)
    return marked


def svg_chart(family: str, points: list[dict]) -> str:
    width, height = 720, 420
    pad_l, pad_r, pad_t, pad_b = 70, 30, 40, 60
    valid = [p for p in points if usable(p)]
    if not valid:
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"><text x="20" y="40">No comparable points for {escape(family)}</text></svg>\n'
    xs = [p["cost_value"] for p in valid]
    ys = [p["quality_value"] if p["quality_direction"] == "higher" else -p["quality_value"] for p in valid]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    if min_x == max_x:
        max_x = min_x + 1
    if min_y == max_y:
        max_y = min_y + 1
    span_x = max_x - min_x
    span_y = max_y - min_y

    def sx(value):
        return pad_l + (value - min_x) / span_x * (width - pad_l - pad_r)

    def sy(value):
        return height - pad_b - (value - min_y) / span_y * (height - pad_t - pad_b)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fbfaf7"/>',
        f'<text x="{pad_l}" y="24" font-family="Georgia, serif" font-size="16">{escape(family)}: quality vs cost</text>',
        f'<line x1="{pad_l}" y1="{height-pad_b}" x2="{width-pad_r}" y2="{height-pad_b}" stroke="#333"/>',
        f'<line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{height-pad_b}" stroke="#333"/>',
        f'<text x="{width/2}" y="{height-18}" text-anchor="middle" font-size="12" font-family="sans-serif">cost ({escape(valid[0]["cost_metric"])}, {escape(valid[0]["cost_unit"])})</text>',
        f'<text x="18" y="{height/2}" transform="rotate(-90 18 {height/2})" text-anchor="middle" font-size="12" font-family="sans-serif">quality ({escape(valid[0]["quality_metric"])})</text>',
    ]
    frontier = [p for p in valid if p.get("on_frontier")]
    frontier.sort(key=lambda p: p["cost_value"])
    if len(frontier) >= 2:
        path = " ".join(
            f"{'M' if i == 0 else 'L'}{sx(p['cost_value']):.1f},{sy(p['quality_value'] if p['quality_direction']=='higher' else -p['quality_value']):.1f}"
            for i, p in enumerate(frontier)
        )
        parts.append(f'<path d="{path}" fill="none" stroke="#1f6f4a" stroke-width="2"/>')
    for point in valid:
        x = sx(point["cost_value"])
        y = sy(point["quality_value"] if point["quality_direction"] == "higher" else -point["quality_value"])
        fill = "#1f6f4a" if point.get("on_frontier") else "#b0aaa0"
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{fill}"/>')
        parts.append(
            f'<text x="{x+8:.1f}" y="{y-8:.1f}" font-size="11" font-family="sans-serif">{escape(point["label"])}</text>'
        )
    parts.append("</svg>\n")
    return "\n".join(parts)


def render(root: Path) -> tuple[str, dict[str, str]]:
    points = load_jsonl(root / "data" / "frontier_points.jsonl")
    by_family = defaultdict(list)
    for point in points:
        if not re.fullmatch(r"[a-z0-9-]+",point["family"]):
            raise ValueError("frontier family must be a safe slug")
        by_family[point["family"]].append(point)
    charts = {}
    lines = [
        "# Quality versus cost frontier",
        "",
        "Generated by `python3 tools/build_frontier.py` from `data/frontier_points.jsonl`.",
        "Do not edit this file by hand. Each point cites a run and a recorded metric.",
        "Wall energy is unknown unless a point says otherwise. Estimated energy is labeled estimated.",
        "A point is on the frontier when no other point in the same family is at least as good on quality and cost, and strictly better on one of them.",
        "",
    ]
    for family in sorted(by_family):
        family_points = by_family[family]
        if len({comparison_signature(p) for p in family_points}) != 1:
            raise ValueError(f'incomparable axes or measurement boundaries within {family}')
        marked = mark_frontier(family_points)
        charts[family] = svg_chart(family, marked)
        lines.extend(
            [
                f"## {family}",
                "",
                f"![{family} frontier](frontier/{family}.svg)",
                "",
                f"Scope: {family_points[0]['boundary']}.",
                "",
                "| Point | Experiment | Quality | Cost | Cost kind | Frontier | Dominated by |",
                "|---|---|---|---|---|---|---|",
            ]
        )
        for point in marked:
            quality = "unknown" if point["quality_value"] is None else f"{point['quality_value']} {point['quality_metric']}"
            cost = "unknown" if point["cost_value"] is None else f"{point['cost_value']} {point['cost_unit']}"
            dominated = ", ".join(point["dominated_by"]) if point["dominated_by"] else "—"
            frontier = "yes" if point["on_frontier"] else "no"
            lines.append(
                f"| {point['label']} | [{point['experiment_id']}](../runs/) / {point['run_id']} | {quality} | {cost} | {point['cost_kind']} | {frontier} | {dominated} |"
            )
        lines.append("")
    if not by_family:
        lines.append("No frontier points are recorded yet.")
        lines.append("")
    return "\n".join(lines), charts


def write_outputs(root: Path) -> None:
    markdown, charts = render(root)
    chart_dir = root / "docs" / "frontier"
    chart_dir.mkdir(parents=True, exist_ok=True)
    for family, svg in charts.items():
        (chart_dir / f"{family}.svg").write_text(svg, encoding="utf-8")
    (root / "docs" / "frontier.md").write_text(markdown, encoding="utf-8")


def check(root: Path) -> list[str]:
    markdown, charts = render(root)
    errors = []
    current = (root / "docs" / "frontier.md").read_text(encoding="utf-8") if (root / "docs" / "frontier.md").exists() else ""
    if current != markdown:
        errors.append("docs/frontier.md is stale")
    for family, svg in charts.items():
        path = root / "docs" / "frontier" / f"{family}.svg"
        if not path.exists() or path.read_text(encoding="utf-8") != svg:
            errors.append(f"{path.relative_to(root)} is stale")
    return errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=ROOT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    if args.check:
        errors = check(root)
        if errors:
            print("\n".join(errors), file=sys.stderr)
            print("Run: python3 tools/build_frontier.py", file=sys.stderr)
            return 1
        print("VALID: frontier tables and charts match the ledger")
        return 0
    write_outputs(root)
    print("WROTE: docs/frontier.md and docs/frontier/*.svg")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
