"""Retrospective X543 gold test cohort, newly tested durable receipts."""
import datetime
import hashlib
import json
import sys
from pathlib import Path

from tools.x543_annotated_addresses import PIN
from tools.x544_qualified_observations import prepare, run


def main(source, dest):
    began = datetime.datetime.now(datetime.timezone.utc).isoformat()
    raw = Path(source).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == PIN
    data = json.loads(raw)
    selected, screen = prepare(data)
    a, b = run(selected), run(selected, True)
    c = a["counts"]
    n = len(selected)
    ob = c.get("observations", 0)
    gates = [screen["documents"] == 277 and screen["questions"] == 1663 and n == 24,
             ob >= 96 and c.get("table", 0) > 0 and c.get("pre_text", 0) > 0,
             c.get("stale_same_value", 0) == ob//2 and c.get("equal_value_substitution_held", 0) >= 12,
             c.get("mutants_held", 0) == 3*ob and c.get("revoked_and_restored_held", 0) == n
             and c.get("siblings_current", 0) == ob//2-n,
             c.get("exits", 0) == 2*n,
             c == b["counts"] and a["digest"] == b["digest"] and max(a["wall_s"], b["wall_s"]) <=180]
    out = dict(started_at=began, completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
               source_sha256=PIN, selected=n, screen=screen, forward=a, reverse=b, gates=gates)
    Path(dest).write_text(json.dumps(out, indent=2, sort_keys=True)+"\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main(*sys.argv[1:])
