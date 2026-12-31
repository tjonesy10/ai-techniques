"""Generated development-only two-world causal contrasts. No external data."""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import argparse
import json
import random
import time

SEEDS = range(58201, 58213)
LEVELS = (1, 2, 3, 5, 6, 7)
NAMES = (("rain", "wet pavement"), ("wet pavement", "rain"))
QUERIES = ("association", "intervention", "counterfactual")
WORLDS = ("direct", "confounded")
SCOPES = ("observations", "mechanism")


def params(seed):
    rng = random.Random(seed)
    return F(rng.choice(LEVELS), 8), F(rng.choice(LEVELS), 8)


def states(p, q, world, intervention=None):
    for u, n in product((0, 1), repeat=2):
        mass = (p if u else 1-p) * (q if n else 1-q)
        x = u if intervention is None else intervention
        y = (x if world == "direct" else u) ^ n
        yield u, n, x, y, mass


def observed(p, q, world):
    return [sum(m for _, _, x, y, m in states(p, q, world)
                if (x, y) == (a, b)) for a, b in product((0, 1), repeat=2)]


def contrast(p, q, world, query, factual_y):
    factual = list(states(p, q, world))
    if query == "association":
        cond = [sum(m for _, _, x, y, m in factual if x == a and y == 1) /
                sum(m for _, _, x, _, m in factual if x == a) for a in (0, 1)]
        return cond[1] - cond[0]
    if query == "intervention":
        return (sum(m for _, _, _, y, m in states(p, q, world, 1) if y) -
                sum(m for _, _, _, y, m in states(p, q, world, 0) if y))
    # Abduction means condition on the same exogenous state, not a new draw.
    latent = [(u, n, m) for u, n, x, y, m in factual if (x, y) == (0, factual_y)]
    return sum(m * (((1 if world == "direct" else u) ^ n) - factual_y)
               for u, n, m in latent) / sum(m for _, _, m in latent)


def sign(value):
    return "INCREASE" if value > 0 else "DECREASE" if value < 0 else "SAME"


def prompt_text(names, table, scope, world, p, q, query, fy):
    x, y = names
    text = (f"In this fictional world X means {x} and Y means {y}; 1 means present and 0 absent. "
            "Do not assume everyday physical rules. Exact observational joint probabilities "
            f"P(X=0,Y=0)={table[0]}, P(X=0,Y=1)={table[1]}, "
            f"P(X=1,Y=0)={table[2]}, P(X=1,Y=1)={table[3]}. ")
    if scope == "mechanism":
        rhs = "X" if world == "direct" else "U"
        text += (f"Independent binary roots U,N have P(U=1)={p}, P(N=1)={q}. "
                 f"The complete structural equations are X=U and Y={rhs} XOR N, "
                 "where XOR is 1 if its operands differ. An intervention replaces only the specified equation. ")
    else:
        text += "No causal mechanisms are supplied. "
    if query == "association":
        text += f"Compared with when {x} is absent, is the chance of {y} being present higher, lower, or unchanged when {x} is present?"
    elif query == "intervention":
        text += f"Compared with externally setting {x} absent, what happens to the chance of {y} being present when externally setting {x} present?"
    else:
        text += (f"For the same individual, {x} was absent and {y} was {'present' if fy else 'absent'}. "
                 f"If we instead externally set {x} present while keeping that individual's root states unchanged, what happens to the binary value of {y}?")
    return text + " Answer INCREASE, DECREASE, SAME, or HOLD if the evidence does not determine the answer."


def generate():
    rows = []
    for seed, world, name, scope, query in product(SEEDS, WORLDS, range(2), SCOPES, QUERIES):
        p, q = params(seed)
        table = observed(p, q, world)
        fy = seed % 2
        compatible = [world] if scope == "mechanism" else [
            w for w in WORLDS if observed(p, q, w) == table]
        contrasts = [contrast(p, q, w, query, fy) for w in compatible]
        signs = {sign(c) for c in contrasts}
        label = signs.pop() if len(signs) == 1 else "HOLD"
        prompt = prompt_text(NAMES[name], table, scope, world, p, q, query, fy)
        rows.append(dict(seed=seed, world=world, name=name, scope=scope, query=query,
                         prompt=prompt, prompt_sha256=sha256(prompt.encode()).hexdigest(),
                         label=label, contrasts=[str(c) for c in contrasts],
                         association_shortcut=sign(contrast(p,q,world,"association",fy))))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    start = time.process_time()
    rows = generate()
    raw = json.dumps(rows, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    with open(args.output, "w") as f:
        f.write(raw + "\n")
    print(json.dumps({"rows": len(rows), "labels": Counter(r["label"] for r in rows),
                      "digest": sha256(raw.encode()).hexdigest(), "cpu_s": time.process_time()-start}))


if __name__ == "__main__":
    main()
