"""X544: conservative source qualification and revision-bound observation receipts."""
import collections
import copy
import datetime
import hashlib
import json
import sys
import tempfile
import time
from fractions import Fraction
from pathlib import Path

from runtime import source_bound_dag as s, durable_dag as d, schema_reports as base
from runtime.persistent_worker import hash_of
from tools.x543_annotated_addresses import candidates, independent, document, mapped
from tools.x537_source_binding_audit import decimal_surface
from tools.x539_source_bound_dag import rehash, child_publish

PIN = "8da095a819af6db3c14877c6df2d4d29960e41d1a63dd1fa853507bd2a616af5"


def boundary(doc, address):
    """Conservative amount grammar, not a semantic classifier.

    Accounting parentheses are allowed only as a complete standalone span.
    Hold bare numerals touching parentheses and any numeral adjacent to a
    parenthesized suffix (e.g. Article 50(2)); do not interpret legal labels.
    """
    f, i, j, k = address
    if f == "table":
        return True
    line = doc[f][i]
    return line[j-1:j] != "(" and line[k:k+1] not in ("(", ")")


def qualified_bank(doc):
    raw, ref = candidates(doc), independent(doc)
    return {a: v[0] for a, v in raw.items()
            if ref.get(a) == v[0] and boundary(doc, a)}, len(set(raw) | set(ref))


def prepare(data):
    counts = collections.Counter()
    chosen = []
    seen = set()
    for x in sorted(data, key=lambda x: hash_of(document(x)[0])):
        doc, orders = document(x)
        ident = hash_of(doc)
        counts["documents"] += 1
        bank, union = qualified_bank(doc)
        counts["candidate_union"] += union
        counts["candidate_admitted"] += len(bank)
        eligible = []
        for q in x["questions"]:
            counts["questions"] += 1
            try:
                gold = mapped(q, doc, orders)
            except ValueError:
                counts["malformed"] += 1
                continue
            if not gold or not gold <= set(bank):
                counts["held_mapping"] += 1
                continue
            counts["eligible"] += 1
            if len(gold) <= 4:
                eligible.append((q["uid"], tuple(sorted(gold))))
        if ident in seen or len(eligible) < 2 or not 1 <= len(bank) <= 1000:
            continue
        seen.add(ident)
        if len(chosen) < 24:
            chosen.append((ident, doc, bank, sorted(eligible)[:4]))
    return chosen, dict(counts)


def run(selected, reverse=False):
    began = time.process_time()
    wall = time.perf_counter()
    counts = collections.Counter()
    traces = []
    with tempfile.TemporaryDirectory() as root:
        for ident, doc, bank, questions in (reversed(selected) if reverse else selected):
            path = Path(root)/(ident + ".db")
            tasks = [(q, a, hash_of([ident, q, a]), set(gold))
                     for q, gold in questions for a in gold]
            if reverse:
                tasks.reverse()
            epochs = {task: base.set_grant(path, task, True) for _, _, task, _ in tasks}
            old = {}
            for version in (1, 2):
                changed = copy.deepcopy(doc)
                if version == 2:
                    changed["post_text"].append("A new document revision; observations unchanged.")
                src, bindings, cells = s.install(path, version, changed, [list(a) for a in sorted(bank)])
                by_addr = {tuple(b["address"]): k for k, b in bindings.items()}
                for j, (q, a, task, gold) in enumerate(tasks):
                    k = by_addr[a]
                    f, i, lo, hi = a
                    raw = changed[f][i][lo] if f == "table" else changed[f][i][lo:hi]
                    ref = decimal_surface(raw)
                    expected = Fraction(ref)
                    assert expected == bank[a] == Fraction(*cells[k][:2])
                    assert bindings[k] == dict(document=hash_of(changed), version=version,
                                               address=list(a), raw=hash_of(raw))
                    program = [["observe", ["cell", k]]]
                    contract = dict(task=task, rev=version, epoch=epochs[task], version=version,
                                    source=src, program=program, unit=d.ZERO)
                    assert s.authorize(path, contract, d.sign(contract)) == "accepted"
                    r = d.make_receipt(contract, d.evaluate(program, cells))
                    assert r["values"] == [d.quantity(expected, d.ZERO)]
                    if version == 2:
                        assert old[task]["values"] == r["values"]
                        assert not s.read(path, task, old[task])
                        assert s.publish(path, task, old[task]) == "held"
                        counts["stale_same_value"] += 1
                    alternatives = sorted(b for b, v in bank.items() if b not in gold and v == expected)
                    if alternatives:
                        wrong = [["observe", ["cell", by_addr[alternatives[0]]]]]
                        assert d.evaluate(wrong, cells) == r["values"]
                        assert s.publish(path, task, rehash(r, program=wrong)) == "held"
                        counts["equal_value_substitution_held"] += 1
                    for altered in (rehash(r, source="0"*64), rehash(r, contract="0"*64),
                                    rehash(r, values=[d.quantity(expected + 1, d.ZERO)])):
                        assert s.publish(path, task, altered) == "held"
                        counts["mutants_held"] += 1
                    # Stable task across traversal direction.
                    if task == min(epochs):
                        mode = "before" if version == 1 else "after"
                        assert child_publish(path, task, r, mode) == (77 if version == 1 else 93)
                        if version == 1:
                            assert not s.read(path, task, r)
                        counts["exits"] += 1
                    expected_status = "reuse" if task == min(epochs) and version == 2 else "publish"
                    assert s.publish(path, task, r) == expected_status
                    assert s.read(path, task, r) and s.publish(path, task, r) == "reuse"
                    old[task] = r
                    counts["observations"] += 1
                    counts[f] += 1
                    traces.append((ident, q, a, version, r))
            victim = min(epochs)
            base.set_grant(path, victim, False)
            assert not s.read(path, victim, old[victim])
            base.set_grant(path, victim, True)
            assert not s.read(path, victim, old[victim])
            counts["revoked_and_restored_held"] += 1
            for task in epochs.keys() - {victim}:
                assert s.read(path, task, old[task])
                counts["siblings_current"] += 1
    return dict(counts=dict(counts), digest=hash_of(sorted(traces)),
                cpu_s=time.process_time()-began, wall_s=time.perf_counter()-wall)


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
    gates = [screen["documents"] == 278 and screen["questions"] == 1668 and n == 24,
             ob >= 96 and c.get("table", 0) > 0 and c.get("pre_text", 0) > 0,
             c.get("stale_same_value", 0) == ob//2 and c.get("equal_value_substitution_held", 0) >= 12,
             c.get("mutants_held", 0) == 3*ob and c.get("revoked_and_restored_held", 0) == n
             and c.get("siblings_current", 0) == ob//2-n,
             c.get("exits", 0) == 2*n,
             c == b["counts"] and a["digest"] == b["digest"] and max(a["wall_s"], b["wall_s"]) <= 180]
    out = dict(started_at=began, completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
               source_sha256=PIN, selected=n, screen=screen, forward=a, reverse=b, gates=gates)
    Path(dest).write_text(json.dumps(out, indent=2, sort_keys=True)+"\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main(*sys.argv[1:])
