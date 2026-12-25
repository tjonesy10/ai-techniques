"""Local publication authority over persisted X65 query receipts."""
from derived_memory import digest
from durable_derived import Store

POLICIES = ("prior", "revision", "semantic")

class Publisher(Store):
    def __init__(self, path, views, initial=None):
        super().__init__(path, views, "scoped", initial)
        self.con.execute("""CREATE TABLE IF NOT EXISTS publications(
        k TEXT PRIMARY KEY, q TEXT NOT NULL, policy TEXT NOT NULL,
        rev INTEGER NOT NULL, answer TEXT NOT NULL, accepted INTEGER NOT NULL,
        scans INTEGER NOT NULL)""")

    def publish(self, key, query_key, policy):
        if policy not in POLICIES:
            raise ValueError("policy")
        self.con.execute("BEGIN IMMEDIATE")
        try:
            previous = self.con.execute(
                "SELECT q,policy,rev,answer,accepted,scans FROM publications WHERE k=?", (key,)
            ).fetchone()
            if previous:
                if previous[:2] != (query_key, policy):
                    raise ValueError("publication collision")
                record = previous
            else:
                q = self.con.execute(
                    "SELECT view,rev,answer FROM queries WHERE k=?", (query_key,)
                ).fetchone()
                if q is None:
                    raise ValueError("unknown query")
                i, read_rev, answer = q
                rev = self.revision()
                scans = 0
                accepted = policy == "prior" or read_rev == rev
                if policy == "semantic" and read_rev != rev:
                    view = self.views[i]
                    rows = self.con.execute("SELECT grp,val FROM source").fetchall()
                    scans = len(rows)
                    vals = [v for g,v in rows if view.group is None or g == view.group]
                    if view.op == "count": value = len(vals)
                    elif view.op == "sum": value = sum(vals) if vals else None
                    elif view.op == "min": value = min(vals) if vals else None
                    elif view.op == "max": value = max(vals) if vals else None
                    elif view.op == "bag": value = sorted(vals)
                    else: raise ValueError("op")
                    accepted = digest(value) == answer
                record = (query_key, policy, rev, answer, int(accepted), scans)
                self.con.execute("INSERT INTO publications VALUES (?,?,?,?,?,?,?)", (key,*record))
            self.con.commit()
            return dict(zip(("key","query","policy","revision","answer","accepted","scans"), (key,*record)))
        except BaseException:
            self.con.rollback()
            raise
