"""Local synthetic post-dispatch adapter for X434. No real provider or network."""
import hashlib,hmac,os,sqlite3,struct,subprocess

# Public test keys only; NOT a real secret, trust root or production key manager.
KEYS={1:b"public-fixture-key-one",2:b"public-fixture-key-two"}
DOMAIN=b"ai-techniques/receipt/v1\x00"

LOCAL="""
CREATE TABLE dispatch(provider INTEGER, scope INTEGER, k INTEGER, payload TEXT NOT NULL,
  PRIMARY KEY(provider,scope,k));
CREATE TABLE settled(provider INTEGER, scope INTEGER, k INTEGER, payload TEXT NOT NULL,
  effect INTEGER NOT NULL, tag TEXT NOT NULL, first_rev INTEGER NOT NULL,
  PRIMARY KEY(provider,scope,k), UNIQUE(provider,effect),
  FOREIGN KEY(provider,scope,k) REFERENCES dispatch(provider,scope,k));
"""
PROVIDER="""
CREATE TABLE policy(provider INTEGER,scope INTEGER,rev INTEGER NOT NULL,
  PRIMARY KEY(provider,scope));
CREATE TABLE grants(provider INTEGER,scope INTEGER,k INTEGER,actor INTEGER,
  rev INTEGER NOT NULL,allowed INTEGER NOT NULL CHECK(allowed IN(0,1)),
  PRIMARY KEY(provider,scope,k,actor));
CREATE TABLE observed(provider INTEGER,scope INTEGER,k INTEGER,payload TEXT NOT NULL,
  effect INTEGER,tag TEXT NOT NULL, PRIMARY KEY(provider,effect));
"""
def connect(path):
    c=sqlite3.connect(path,isolation_level=None,timeout=2)
    c.execute("PRAGMA foreign_keys=ON");c.execute("PRAGMA synchronous=FULL")
    return c
def immutable(c,table):
    for op in ("UPDATE","DELETE"):
        c.execute(f"CREATE TRIGGER deny_{table}_{op} BEFORE {op} ON {table} BEGIN SELECT RAISE(ABORT,'immutable'); END")

def digest(payload):return hashlib.sha256(payload).hexdigest()
def strict(fields):
    if len(fields)!=5:raise ValueError("identity fields")
    p,s,k,d,e=fields
    if any(type(n)!=int or not 0<n<2**63 for n in (p,s,k,e)):raise ValueError("identity")
    if type(d)!=str or len(d)!=64 or any(x not in "0123456789abcdef" for x in d):raise ValueError("digest")
    return p,s,k,d,e
def sign(fields):
    p,s,k,d,e=strict(fields)
    return hmac.new(KEYS[p],DOMAIN+struct.pack(">QQQ",p,s,k)+bytes.fromhex(d)+struct.pack(">Q",e),hashlib.sha256).hexdigest()
def verified(c,env):
    try:
        fields=tuple(env[:5]);tag=env[5]
        if len(env)!=6 or not isinstance(tag,str) or not hmac.compare_digest(sign(fields),tag):return False
        return c.execute("SELECT provider,scope,k,payload,effect,tag FROM observed WHERE provider=? AND effect=?",(env[0],env[4])).fetchone()==tuple(env)
    except (ValueError,KeyError,TypeError,IndexError):return False
def gate_line(expected,actor,rev,g,obs,auth,prior):
    args=(*expected,actor,rev,*g,*obs[:5],int(auth),"-" if prior is None else ":".join(map(str,prior[:5])))
    return "\t".join(map(str,args))+"\n"
def reference_decision(expected,actor,rev,g,obs,auth,prior):
    # Independent executable correspondence guard, not deployment optimizer.
    if tuple(g)!=(expected[1],expected[2],actor,rev,1) or rev<=0:return "hold_read"
    if not auth or tuple(obs[:4])!=tuple(expected) or obs[4]<=0:return "invalid_evidence"
    if prior is None:return "first"
    return "replay" if tuple(prior[:5])==tuple(obs[:5]) else "conflict"
def publish(local,provider,gate,dispatch,actor,env,hook=None,crash=False,semantic_check=None):
    """Linearize current-read decision through local commit under provider lock.

    Locks are provider-first. A later revocation cannot unsend output; this is
    not a network transport guarantee. Trusted fixture adapter owns HMAC check.
    """
    p=connect(provider);l=connect(local)
    try:
        p.execute("BEGIN IMMEDIATE")
        l.execute("BEGIN IMMEDIATE")
        expected=l.execute("SELECT provider,scope,k,payload FROM dispatch WHERE provider=? AND scope=? AND k=?",dispatch).fetchone()
        if expected is None:return {"status":"invalid_evidence"}
        rev_row=p.execute("SELECT rev FROM policy WHERE provider=? AND scope=?",dispatch[:2]).fetchone()
        rev=rev_row[0] if rev_row else 0
        gr=p.execute("SELECT scope,k,actor,rev,allowed FROM grants WHERE provider=? AND scope=? AND k=? AND actor=?",(*dispatch,actor)).fetchone()
        g=gr if gr else (expected[1],expected[2],actor,0,0)
        if hook:hook()
        prior=l.execute("SELECT provider,scope,k,payload,effect,tag,first_rev FROM settled WHERE provider=? AND scope=? AND k=?",dispatch).fetchone()
        auth=verified(p,env)
        # The archived identity must remain authenticated too. For a denied
        # read, deny first instead of leaking its corruption status.
        prior_valid=prior is None or verified(p,prior[:6])
        if not prior_valid:auth=False
        try:
            result=subprocess.run([str(gate)],input=gate_line(expected,actor,rev,g,env,auth,prior),
                text=True,capture_output=True,timeout=5,check=True)
        except (OSError,subprocess.SubprocessError,TypeError,ValueError):
            return {"status":"kernel_error"}
        decision=result.stdout.rstrip("\n")
        independent=reference_decision(expected,actor,rev,g,env,auth,prior)
        if result.stdout!=independent+"\n" or decision!=independent:return {"status":"kernel_error"}
        if decision not in ("first","replay"):return {"status":decision}
        # Internal trusted callback, evaluated under both locks, after current
        # read authority and authenticated identity, before any durable write.
        if semantic_check is not None:
            try:
                if semantic_check(p,expected,env) is not True:return {"status":"invalid_semantics"}
            except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,sqlite3.Error):
                return {"status":"invalid_semantics"}
        if decision=="first":
            l.execute("INSERT INTO settled VALUES(?,?,?,?,?,?,?)",(*env,rev))
            first=rev
        else:first=prior[-1]
        l.execute("COMMIT")
        if crash:os._exit(93)
        result={"status":decision,"receipt":list(env),"first_read_rev":first,"release_read_rev":rev}
        p.execute("COMMIT")
        return result
    finally:
        # Any still-open transaction is rolled back by connection close.
        l.close();p.close()

def initialize(local,provider,prior=False):
    p=connect(provider);l=connect(local)
    try:
        p.executescript(PROVIDER);l.executescript(LOCAL)
        immutable(p,"observed");immutable(l,"dispatch");immutable(l,"settled")
        expected=(1,1,1,digest(b"synthetic work product"))
        alternatives={
            "correct":(*expected,101),
            "cross_scope":(1,2,1,expected[3],102),
            "cross_provider":(2,1,1,expected[3],103),
            "wrong_payload":(*expected[:3],digest(b"different product"),104),
            "competing":(*expected,105),
            "missing_observation":(*expected,106),
            "wrong_key":(1,1,2,expected[3],107)}
        env={n:(*v,sign(v)) for n,v in alternatives.items()}
        env["forged"]=(*env["correct"][:5],"0"*64)
        l.execute("INSERT INTO dispatch VALUES(?,?,?,?)",expected)
        for n,v in env.items():
            if n not in ("forged","missing_observation"):p.execute("INSERT INTO observed VALUES(?,?,?,?,?,?)",v)
        p.execute("INSERT INTO policy VALUES(1,1,1)")
        p.execute("INSERT INTO grants VALUES(1,1,1,1,1,1)")
        return env
    finally:l.close();p.close()
def change_policy(provider,rev,mode):
    c=connect(provider)
    try:
        c.execute("BEGIN IMMEDIATE")
        c.execute("UPDATE policy SET rev=? WHERE provider=1 AND scope=1",(rev,))
        if mode=="stale":pass
        else:c.execute("UPDATE grants SET rev=?,allowed=? WHERE provider=1 AND scope=1 AND k=1 AND actor=1",(rev,int(mode!="denied")))
        c.execute("COMMIT")
    finally:c.close()
def snapshot(local):
    c=connect(local)
    try:return [list(r) for r in c.execute("SELECT * FROM settled ORDER BY provider,scope,k")]
    finally:c.close()
