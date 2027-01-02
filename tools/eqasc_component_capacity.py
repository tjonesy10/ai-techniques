"""Audit closed evaluation components from committed metadata only."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    "runs/X672-dev-001/manifest.json": "0bae65484b56c598be6dabbe979cc645357ef9077ae956d9ff3c46a730514ffb",
    "runs/X676-dev-001/manifest.json": "c5a2057edc5e9dff62a5f58ba636a415c5c09ee057d87cba5272b9ad9af1df29",
}

def audit(prior, fresh, roster):
    if prior["membership_sha256"] != fresh["membership_sha256"]:
        raise ValueError("membership mismatch")
    def sizes(m):
        s = {r["component_sha256"]: r["component_size"] for r in m["selected"]}
        if len(s) != len(m["selected"]) or any(type(n) is not int or n < 1 for n in s.values()):
            raise ValueError("component identity/size")
        return s
    p, f = sizes(prior), sizes(fresh)
    if p.keys() & f.keys() or len(p) != fresh["closed_components"] or len(f) != fresh["fresh_components"]:
        raise ValueError("closed/fresh partition")
    if sum(p.values()) != fresh["closed_component_rows"] or sum(f.values()) != fresh["fresh_component_rows"]:
        raise ValueError("component row totals")
    if prior["eligible_rows"] != fresh["eligible_rows"] or sum(p.values()) + sum(f.values()) != prior["eligible_rows"] or len(p)+len(f) != prior["groups"]:
        raise ValueError("incomplete population")
    if type(roster) is not int or roster < prior["eligible_rows"]:
        raise ValueError("source roster")
    return dict(source_ids=roster, eligible_ids=prior["eligible_rows"], excluded_ids=roster-prior["eligible_rows"],
                occupied_components=len(p)+len(f), unoccupied_components=prior["groups"]-len(p)-len(f),
                unused_eligible_ids=prior["eligible_rows"]-sum(p.values())-sum(f.values()),
                labels_read=0, raw_sources_opened=0, model_forwards=0, admission="HOLD")

def main():
    records = []
    for path, pin in PINS.items():
        raw = (ROOT/path).read_bytes()
        if hashlib.sha256(raw).hexdigest() != pin:
            raise ValueError("source hash")
        records.append(json.loads(raw))
    roster = json.loads((ROOT/"runs/X679-dev-001/summary.json").read_bytes())
    if roster["exact_id_roster"] is not True:
        raise ValueError("roster identity")
    print(json.dumps(audit(*records, roster["unique_ids"]), sort_keys=True))
if __name__ == "__main__":
    main()
