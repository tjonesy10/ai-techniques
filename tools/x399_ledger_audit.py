"""Independent exhaustive trace oracle for Lean's emitted transition receipts."""
import itertools
import json
import sys
from pathlib import Path

def pairs(raw):
    return tuple(tuple(map(int, item.split(":"))) for item in raw.split(",") if item)

def check(lines):
    observed = {}
    counts = dict(accepted=0, rejected=0, retry=0, conflict=0, cap=0, fresh=0)
    for line in lines:
        cap, events, idx, ok, total, receipts = line.split("|")
        key = int(cap), pairs(events), int(idx)
        assert key not in observed
        observed[key] = (ok, int(total), pairs(receipts))
    events = list(itertools.product(range(2), range(1, 4)))
    expected = set()
    for cap in range(7):
        for sequence in itertools.product(events, repeat=3):
            receipt = {}
            for idx, (item, amount) in enumerate(sequence):
                key = cap, sequence, idx
                expected.add(key)
                if item in receipt:
                    ok = receipt[item] == amount
                    counts["retry" if ok else "conflict"] += 1
                else:
                    ok = sum(receipt.values()) + amount <= cap
                    counts["fresh" if ok else "cap"] += 1
                    if ok:
                        receipt[item] = amount
                counts["accepted" if ok else "rejected"] += 1
                desired = (str(ok).lower(), sum(receipt.values()), tuple(reversed(list(receipt.items()))))
                assert observed[key] == desired, (key, observed[key], desired)
    assert expected == observed.keys()
    return counts

def main():
    lines = Path(sys.argv[1]).read_text().splitlines()
    counts = check(lines)
    corruptions = {}
    for name, index, value in [("total", 4, "999"), ("decision", 3, "bogus"), ("receipt", 5, "99:99")]:
        altered = lines.copy()
        fields = altered[len(lines)//2].split("|")
        fields[index] = value
        altered[len(lines)//2] = "|".join(fields)
        try:
            check(altered)
        except (AssertionError, ValueError, KeyError):
            corruptions[name] = True
        else:
            corruptions[name] = False
    print(json.dumps({"transitions": len(lines), "counts": counts, "corruptions": corruptions}, sort_keys=True))
if __name__ == "__main__":
    main()
