"""Recompute rounded card scores and size ratios from the pinned model card.
No model inference; published aggregate arithmetic only.
Usage: python tools/audit_neutrino2_card.py /path/to/pinned/README.md
"""
import hashlib
import json
import pathlib
import re
import sys
from decimal import Decimal as D


def audit(path):
    raw = pathlib.Path(path).read_bytes()
    section = raw.decode().split("## Accuracy\n", 1)[1].split("### Retention", 1)[0]
    rows = []
    for line in section.splitlines():
        if not line.startswith("|"):
            continue
        cols = [x.strip().replace("**", "") for x in line.strip("|").split("|")]
        if len(cols) != 4 or not re.search(r"[\d,]+\)$", cols[0]):
            continue
        count = int(re.search(r"([\d,]+)\)$", cols[0])[1].replace(",", ""))
        rows.append((cols[0], count, D(cols[1].rstrip("%")), D(cols[2].rstrip("%"))))
    assert len(rows) == 9
    n = sum(row[1] for row in rows)
    assert n == 11689
    a, b = [sum(row[i] for row in rows) / 9 for i in (2, 3)]
    wa, wb = [sum(row[1]*row[i] for row in rows) / n for i in (2, 3)]
    assert a.quantize(D(".01")) == D("86.97") and b.quantize(D(".01")) == D("88.01")
    return {
        "scope": "author model card rounded-score arithmetic; weighted figures illustrative, not per-prompt recomputation",
        "card_sha256": hashlib.sha256(raw).hexdigest(),
        "prompts_listed": n,
        "equal_benchmark_mean_pct": [str(a.quantize(D(".0001"))), str(b.quantize(D(".0001")))],
        "macro_retention_pct": str((100*a/b).quantize(D(".0001"))),
        "count_weighted_approx_pct": [str(wa.quantize(D(".0001"))), str(wb.quantize(D(".0001")))],
        "count_weighted_ratio_pct": str((100*wa/wb).quantize(D(".0001"))),
        "per_task_deltas_pp": {row[0]: str(row[2]-row[3]) for row in rows},
        "server_effective_file_bits_per_nominal_parameter": str((D(4795427584)*8/D(26400000000)).quantize(D(".0001"))),
        "mac_main_plus_draft_bytes": 4841920896+137539456,
        "kv_cache_compression_reported_gb": str((D("4.48")/D(".85")).quantize(D(".001"))),
        "aggregate_h100_tokens_per_second_per_batch_slot_arithmetic_only": str((D(2073)/288).quantize(D(".001"))),
    }


if __name__ == "__main__":
    print(json.dumps(audit(sys.argv[1]), indent=2, sort_keys=True))
