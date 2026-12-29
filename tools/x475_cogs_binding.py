"""Train-only lexical grounding and reusable typed semantic templates (COGS)."""
import argparse
import collections
import hashlib
import json
import re
import resource
import time
from pathlib import Path

VAR = re.compile(r"x _ (\d+)")
ATOM = re.compile(r"(\* )?([\w-]+(?: \. [\w-]+)*) \( ([^()]*) \)")
ROLE = {"agent", "theme", "recipient", "ccomp", "xcomp"}
TRAIN_SHA = "220b3804b562c0156ee986eff1bdd15c27e52142549362a64f57baf86e304c78"
DEV_SHA = "ab66388a309c7ac1ad210c781a6a0ce12281a9ef24619a12422a752cef61bc21"


def rows(path):
    return [tuple(x.split("\t")) for x in Path(path).read_text().splitlines()]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def parse(text, target):
    """Return position-bound atoms and lexical observations, or fail closed."""
    words = text.split()
    atoms = []
    lex = collections.defaultdict(set)
    for piece in re.split(r" ; | AND ", target):
        m = ATOM.fullmatch(piece)
        if not m:
            raise ValueError("unsupported atom")
        star, predicate, args = m.groups()
        pred, *rel = predicate.split(" . ")
        positions = []
        for arg in args.split(" , "):
            v = VAR.fullmatch(arg)
            if v:
                pos = int(v[1])
                if not 0 <= pos < len(words):
                    raise ValueError("out of bounds")
                positions.append(("v", pos))
            elif words.count(arg) == 1:
                pos = words.index(arg)
                positions.append(("c", pos))
                lex[pos].add(("C", arg))
            else:
                raise ValueError("nonunique constant")
        if positions[0][0] != "v" or not (len(positions)==1 and not rel or len(positions)==2 and rel):
            raise ValueError("unsupported relation")
        head = positions[0][1]
        kind = "V" if rel and rel[0] in ROLE else "N"
        lex[head].add((kind, pred))
        atoms.append((bool(star), tuple(rel), tuple(positions), pred))
    if any(len(x) != 1 for x in lex.values()):
        raise ValueError("ambiguous lexical anchor")
    template = tuple(sorted((star, rel, pos) for star, rel, pos, pred in atoms))
    return template, {i: next(iter(x)) for i, x in lex.items()}


def fit(train):
    dictionary = collections.defaultdict(set)
    specific = collections.defaultdict(set)
    pooled = collections.defaultdict(set)
    accepted = []
    for text, target, _ in train:
        try:
            template, lex = parse(text, target)
        except ValueError:
            continue
        w = text.split()
        for i, obs in lex.items():
            dictionary[w[i]].add(obs)
        accepted.append((w, template, lex))
    # Only one lexical interpretation per surface word in each accepted query.
    dictionary = {w: next(iter(v)) for w, v in dictionary.items() if len(v) == 1}
    for w, template, lex in accepted:
        if any(dictionary.get(w[i]) != v for i, v in lex.items()):
            continue
        # Filter cases where an observed lexical word is ungrounded in this training sentence.
        if any((i in lex) != (word in dictionary) for i, word in enumerate(w)):
            continue
        shape = tuple(dictionary[word][0] if word in dictionary else word for word in w)
        key = tuple(dictionary[word][1] if word in dictionary and dictionary[word][0]=="V" else x for word,x in zip(w,shape))
        specific[key].add(template)
        pooled[shape].add(template)
    return dictionary, specific, pooled


def predict(text, fitted):
    d, specific, pooled = fitted
    words = text.split()
    shape = tuple(d[w][0] if w in d else w for w in words)
    key = tuple(d[w][1] if w in d and d[w][0]=="V" else s for w,s in zip(words,shape))
    def ground(candidates):
        if len(candidates)!=1:
            return None
        out = []
        for star, rel, positions in next(iter(candidates)):
            head = d.get(words[positions[0][1]])
            if not head:
                return None
            args = [f"x _ {i}" if kind=="v" else words[i] for kind,i in positions]
            if any(kind=="c" and (d.get(words[i], ("",))[0]!="C" or words.count(words[i])!=1) for kind,i in positions):
                return None
            out.append(("* " if star else "") + " . ".join((head[1], *rel)) + " ( " + " , ".join(args) + " )")
        return sorted(out)
    specific_candidates = specific.get(key, set())
    pooled_candidates = pooled.get(shape, set())
    # Train-only contract: fallback only if no verb-specific evidence and pooled templates agree.
    return {"pooled":ground(pooled_candidates), "specific":ground(specific_candidates),
            "cascade":ground(specific_candidates if specific_candidates else pooled_candidates)}


def score(train_path, eval_path):
    start = time.process_time()
    if digest(train_path)!=TRAIN_SHA:
        raise ValueError("training hash")
    train = rows(train_path)
    fit_start = time.process_time()
    fitted = fit(train)
    fit_cpu = time.process_time()-fit_start
    counts = collections.defaultdict(collections.Counter)
    traces = []
    for index,(text,target,category) in enumerate(rows(eval_path)):
        gold = sorted(re.split(r" ; | AND ",target))
        output = predict(text,fitted)
        for arm, candidate in output.items():
            c = counts[category,arm]
            c["n"]+=1
            c["held" if candidate is None else "exact" if candidate==gold else "wrong"]+=1
        traces.append({"index":index,"category":category,"sha":hashlib.sha256(text.encode()).hexdigest(),
                       "matches":{k: "held" if v is None else "exact" if v==gold else "wrong" for k,v in output.items()},
                       "candidate_digest":{k:hashlib.sha256(json.dumps(v,sort_keys=True).encode()).hexdigest() for k,v in output.items()}})
    return {"train_sha":digest(train_path),"evaluation_sha":digest(eval_path),
            "lexicon":len(fitted[0]),"specific":len(fitted[1]),"pooled":len(fitted[2]),
            "counts":{f"{k[0]}:{k[1]}":dict(v) for k,v in sorted(counts.items())},
            "traces":traces}, {"fit_cpu_s":fit_cpu,"total_cpu_s":time.process_time()-start,
                             "peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("train"); p.add_argument("evaluation"); p.add_argument("output"); p.add_argument("timing")
    a=p.parse_args()
    report,timing=score(a.train,a.evaluation)
    Path(a.output).write_text(json.dumps(report,sort_keys=True)+"\n")
    Path(a.timing).write_text(json.dumps(timing,sort_keys=True)+"\n")
