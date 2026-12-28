"""Bounded exact top-k of the X454 lexical ordering, not intent authorization.

Only raw and integer views participate; a normalized text view is a different
predicate. Explicit typed literals may be supplied even if no row contains
them. Such candidates are proposals, never assertions about data or grants.
"""
import heapq
import re
import unicodedata
from runtime import schema_reports as reports
from runtime.persistent_worker import canon


def _norm(s):
    return " ".join(unicodedata.normalize("NFKC", s).lower().split())


def _tokens(s):
    return re.findall(r"\w+", _norm(s))


def shortlist(question, headers, schema, rows, k=5, explicit=()):
    """Return ordered plans and work accounting; validate against typed schema.

    At most k COUNT/SUM groups remain after scanning predicates. For each
    selected group only its best k measures can matter. The top-k ordering
    equals sorting the full Cartesian candidate pool, with canonical tie-break.
    """
    if not reports.string(question, 5000) or type(k) is not int or not 1 <= k <= 8:
        raise ValueError("question or shortlist bound")
    if not reports.schema_ok(schema) or not reports.rows_ok(schema, rows):
        raise ValueError("invalid source")
    cols = schema["columns"]
    if type(headers) is not dict or any(not c.startswith(("raw:", "text:", "int:")) or
           not isinstance(headers.get(c.split(":", 1)[1]), str) for c, _ in cols):
        raise ValueError("missing typed header")
    if type(explicit) not in (tuple, list) or len(explicit) > 8:
        raise ValueError("explicit predicate bound")
    extras = {}
    for p in explicit:
        if (type(p) is not dict or set(p) != {"filter", "value"} or
                not reports.plan_ok(schema, dict(p, agg="count", measure=None)) or
                p["filter"].startswith("text:")):
            raise ValueError("invalid explicit predicate")
        extras.setdefault(p["filter"], set()).add(p["value"])

    qt = set(_tokens(question))
    qphrase = " " + " ".join(_tokens(question)) + " "
    hscore = {c: len(qt & set(_tokens(headers[c.split(":", 1)[1]]))) for c, _ in cols}
    normalized = _norm(question)
    cues = {op: int(bool(re.search(pattern, normalized))) for op, pattern in
            (("sum", r"\b(sum|total|combined|altogether)\b"),
             ("count", r"\b(how many|number of|count)\b"))}
    measures = [c for i, (c, t) in enumerate(cols) if t == "int" and any(r[i] is not None for r in rows)]
    measures.sort(key=lambda m: (hscore[m], canon(m)), reverse=True)
    best_measures = measures[:k]
    stats = dict(predicates=0, explicit_unobserved=0, full_candidates=0,
                 representatives=0, finalists=0)

    def keyplan(c, value, op, measure, prefix):
        plan = dict(filter=c, value=value, agg=op, measure=measure)
        key = (prefix, cues[op], hscore[c], hscore[measure] if measure else 0), canon(plan)
        return key, plan

    def groups():
        for i, (c, _) in enumerate(cols):
            if c.startswith("text:"):
                continue
            observed = {r[i] for r in rows if r[i] is not None}
            added = extras.get(c, set()) - observed
            stats["explicit_unobserved"] += len(added)
            for value in observed | added:
                ts = _tokens(str(value))
                phrase = " ".join(ts)
                prefix = (int(bool(phrase) and f" {phrase} " in qphrase), len(qt & set(ts)))
                stats["predicates"] += 1
                stats["full_candidates"] += 1 + len(measures)
                stats["representatives"] += 1 + bool(measures)
                yield keyplan(c, value, "count", None, prefix)
                if measures:
                    yield keyplan(c, value, "sum", best_measures[0], prefix)

    # Each group has a unique best representative. If it is below k other
    # representatives, every member of that group is also below those k plans.
    selected = heapq.nlargest(k, groups(), key=lambda item: item[0])
    finalists = []
    for key, representative in selected:
        if representative["agg"] == "count":
            finalists.append((key, representative))
        else:
            for measure in best_measures:
                finalists.append(keyplan(representative["filter"], representative["value"],
                                         "sum", measure, key[0][0]))
    stats["finalists"] = len(finalists)
    return [plan for _, plan in heapq.nlargest(k, finalists, key=lambda item: item[0])], stats
