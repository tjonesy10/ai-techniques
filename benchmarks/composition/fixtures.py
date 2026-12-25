import random
from itertools import combinations
SEEDS = tuple(range(100,124))
BUDGET = 160

def instance(seed):
    rng = random.Random(seed)
    weights = [rng.randint(1,8) for _ in range(9)]
    components = [dict(cost=rng.randint(1,6), covers=sorted(rng.sample(range(9),rng.randint(1,4)))) for _ in range(12)]
    budget = rng.randint(10,15)
    conflicts = [list(p) for p in combinations(range(12),2) if rng.random()<0.12]
    return dict(seed=seed,weights=weights,components=components,budget=budget,conflicts=conflicts)
