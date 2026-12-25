"""Budgeted subset search. Internal scoring operates on bitsets."""
import random
from fractions import Fraction

class Scorer:
    def __init__(self, task, limit):
        self.costs = [x["cost"] for x in task["components"]]
        self.covers = [sum(1<<i for i in x["covers"]) for x in task["components"]]
        self.weights = task["weights"]
        self.conflicts = [(1<<i)|(1<<j) for i,j in task["conflicts"]]
        self.resource = task["budget"]
        self.limit = limit
        self.calls = self.invalid = 0
        self.seen = set()
        self.best = None
        self.mask = 0

    def score(self, mask):
        if self.calls >= self.limit:
            raise RuntimeError("budget exhausted")
        self.calls += 1
        self.seen.add(mask)
        score = self.raw(mask)
        if score is None:
            self.invalid += 1
        elif self.best is None or score > self.best:
            self.best, self.mask = score, mask
        return score

    def raw(self, mask):
        cost = 0
        coverage = 0
        for i, c in enumerate(self.costs):
            if mask & (1<<i):
                cost += c
                coverage |= self.covers[i]
        if cost > self.resource or any(mask & p == p for p in self.conflicts):
            return None
        return sum(w for i,w in enumerate(self.weights) if coverage & (1<<i)), -cost

    @property
    def remaining(self):
        return self.limit-self.calls

    def result(self):
        return dict(ids=[i for i in range(len(self.costs)) if self.mask & (1<<i)],
                    score=list(self.best), attempts=self.calls, invalid=self.invalid, unique=len(self.seen))

def greedy_pass(s, rng=None):
    current, value = 0, s.score(0)
    while s.remaining:
        options = []
        for i,cost in enumerate(s.costs):
            if not s.remaining:
                break
            if current & (1<<i):
                continue
            mask = current | (1<<i)
            score = s.score(mask)
            if score is not None and score[0] > value[0]:
                options.append((Fraction(score[0]-value[0],cost), score, -i, mask))
        if not options:
            break
        options.sort(reverse=True)
        choice = options[0] if rng is None else rng.choice(options[:3])
        _,value,_,current=choice
        if current == (1<<len(s.costs))-1:
            break
    return current, value

def search(task, mode, limit):
    s=Scorer(task,limit)
    rng=random.Random(task["seed"]+9000)
    if mode=="random":
        s.score(0)
        for mask in rng.sample(range(1,1<<len(s.costs)),limit-1):
            s.score(mask)
    elif mode=="greedy":
        greedy_pass(s)
    elif mode=="multistart":
        greedy_pass(s)
        while s.remaining:
            greedy_pass(s,rng)
    elif mode=="repair":
        greedy_pass(s)
        current,value=s.mask,s.best
        count=0
        while s.remaining:
            count+=1
            restart=count%16==0
            if restart:
                mask=rng.randrange(1<<len(s.costs))
            else:
                mask=current
                for i in rng.sample(range(len(s.costs)),rng.choice((1,2))):
                    mask ^= 1<<i
            score=s.score(mask)
            if score is not None and (restart or score>value):
                current,value=mask,score
    else:
        raise ValueError(mode)
    return s.result()
