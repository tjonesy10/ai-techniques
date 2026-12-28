"""Frozen synthetic analytics assignment. No employer or live records."""
import random

SEEDS = (437, 1291, 3793, 8017)
DAYS = 7
TASKS = ("volume", "revenue", "orders")
def week(seed):
    rng = random.Random(seed)
    rows = [[site, rng.randrange(1, 19), rng.randrange(10, 120)] for site in ("north", "south") for _ in range(4)]
    new = [["north", rng.randrange(1, 19), rng.randrange(10, 120)], ["south", rng.randrange(1, 19), rng.randrange(10, 120)]]
    def requirement(task, rev, scope, metric):
        return dict(op="require",task=task,rev=rev,scope=scope,metric=metric)
    days = [
        [dict(op="source",rev=1,rows=rows),
         requirement("volume",1,"north","units"),
         requirement("revenue",1,None,"amount"),
         requirement("orders",1,"south","count")],
        [requirement("revenue",2,"south","amount"),dict(op="source",rev=2,rows=rows+new[:1])],
        [requirement("volume",2,"south","units"),requirement("volume",2,"north","units")],
        [requirement("volume",3,"south","units"),requirement("orders",2,"north","count")],
        [dict(op="source",rev=3,rows=rows+new),requirement("revenue",1,"north","amount")],
        [requirement("orders",3,None,"count")],
        [requirement("orders",4,"south","count"),requirement("revenue",3,"north","amount")],
    ]
    return [[dict(e,id=f"{seed}-{day}-{i}") for i,e in enumerate(events)]
            for day,events in enumerate(days,1)]
