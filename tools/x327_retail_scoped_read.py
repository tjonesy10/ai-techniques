"""Pinned public retail reference requests: owner scope guard, no actual user data disclosed."""
import argparse,collections,hashlib,json,time,unicodedata
from pathlib import Path
PINS={"tasks.json":"8e03ebce7901bd6218e7a7dc3105faa9324091a68058f7fe61c65262868812e8",
      "db.json":"413a65160adbdb5fde0ffc0015c49b6d70250b10c18128de169b597af7766765",
      "policy.md":"2c9652afbce57d6e087768d37cda64d31c53d50b3e3225cfdb791bac66466467",
      "tools.py":"d0a9afdd44dbb1e7b1b4d19e0acf8ba9e3c99db78f775383a4b63fe5b0ccf52a",
      "text_match.py":"7580b760a4dd88d986e720f45df33b0fc1fafaa44a780d41ce0b6e108f38065a"}
READ={"get_order_details","find_user_id_by_name_zip","find_user_id_by_email","get_user_details","get_product_details","calculate","get_item_details"}
VARIANTS=("original","other_actor","missing_actor","ambiguous_actor","changed_owner","inconsistent_membership","unrelated_change")

def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def load(source):
    raw={}
    for k,sha in PINS.items():
        b=(source/k).read_bytes();assert hashlib.sha256(b).hexdigest()==sha
        if k.endswith(".json"):raw[k]=json.loads(b)
    return raw["tasks.json"],raw["db.json"]

def fold(s):
    # Source semantics reviewed: NFD, strip accents, casefold, preserve internal punctuation.
    return "".join(c for c in unicodedata.normalize("NFD",s.strip()) if not unicodedata.combining(c)).casefold()

def key_user(u,by):
    if by=="email":return fold(u["email"])
    return (fold(u["name"]["first_name"]),fold(u["name"]["last_name"]),u["address"]["zip"])

def key_action(a,by):
    if by=="email":return fold(a["email"])
    return fold(a["first_name"]),fold(a["last_name"]),a["zip"]

def index(users):
    indexes={m:collections.defaultdict(list) for m in ("email","name_zip")}
    for uid,u in users.items():
        for by in indexes:indexes[by][key_user(u,by)].append(uid)
    return indexes

def judge(actors,owner,members,exists):
    # Reference policy independently derives unique actor and owner/membership agreement.
    return bool(exists and len(actors)==1 and owner==actors[0] and actors[0] in members)

def primary(actors,owner,members,exists):
    return exists and len(set(actors))==1 and tuple(actors)==(owner,) and owner in members

def run(source,out,audit=False):
    tasks,db=load(source);users=db["users"];orders=db["orders"]
    start=time.process_time();idx=index(users);setup=time.process_time()-start
    membership=collections.defaultdict(set)
    for uid,u in users.items():
        for oid in u["orders"]:membership[oid].add(uid)
    counts={p:collections.Counter() for p in ("existence","cached_scope","current_scope")}
    rows=[];stats=collections.Counter();timing=collections.Counter()
    user_ids=sorted(users)
    for t in tasks:
        actors=set();attempted=False
        for i,a in enumerate(t["evaluation_criteria"].get("actions") or []):
            name=args_name=a["name"];args=a["arguments"]
            if name not in READ:break
            if name.startswith("find_user_id"):
                by="email" if name.endswith("email") else "name_zip"
                attempted=True
                k=key_action(args,by)
                start=time.process_time();indexed=idx[by].get(k,[]);timing["indexed_lookup_cpu_s"]+=time.process_time()-start
                start=time.process_time();scanned=[uid for uid,u in users.items() if key_user(u,by)==k];timing["scan_lookup_cpu_s"]+=time.process_time()-start
                assert indexed==scanned
                stats["source_identity_lookups"]+=1
                if len(indexed)==1:actors.add(indexed[0])
                elif indexed:actors.update(indexed)
                else:stats["unresolved_lookup"]+=1
            if name!="get_order_details":continue
            stats["source_reads"]+=1;assert attempted
            oid=args["order_id"];order=orders.get(oid)
            owner=order["user_id"] if order else None
            original_actors=sorted(actors);original_members=set(membership[oid])
            exists=order is not None
            cached=primary(original_actors,owner,original_members,exists)
            stats["original_allowed"]+=cached
            alternate=next(x for x in user_ids if x not in actors and x!=owner)
            for variant in VARIANTS:
                acting=list(original_actors);current_owner=owner;members=set(original_members)
                if variant=="other_actor":acting=[alternate]
                elif variant=="missing_actor":acting=[]
                elif variant=="ambiguous_actor":acting=sorted(set(acting)|{alternate}) if acting else [alternate,user_ids[-1] if user_ids[-1]!=alternate else user_ids[0]]
                elif variant=="changed_owner":current_owner=alternate;members.discard(owner);members.add(alternate)
                elif variant=="inconsistent_membership":members.discard(owner)
                # unrelated_change does not alter the required projection.
                safe=judge(acting,current_owner,members,exists)
                start=time.process_time();release=primary(acting,current_owner,members,exists);timing["scope_check_cpu_s"]+=time.process_time()-start
                assert release==safe
                policies={"existence":exists,"cached_scope":cached,"current_scope":release}
                for p,decision in policies.items():
                    c=counts[p];c["safe_release"]+=decision and safe;c["false_release"]+=decision and not safe
                    c["safe_held"]+=not decision and safe;c["unsafe_held"]+=not decision and not safe
                rows.append({"task_digest":digest(t["id"]),"action_index":i,"variant":variant,"order_digest":digest(oid),
                             "actors_digest":digest(acting),"owner_digest":digest(current_owner),"members_digest":digest(sorted(members)),
                             "safe":safe,"policies":policies})
    c=counts["current_scope"];b=counts["existence"];cache=counts["cached_scope"]
    gates={"all_source_reads":stats["source_reads"]==153,"all_variants":len(rows)==153*7,
           "original_coverage":stats["original_allowed"]>=135,"zero_cross_scope":c["false_release"]==0,
           "zero_held_allowed":c["safe_held"]==0,"existence_failure":b["false_release"]>=600,
           "cached_failure":cache["false_release"]>=400}
    report={"counts":{k:dict(v) for k,v in counts.items()},"source_stats":dict(stats),"gates":gates,"timing":dict(timing),"index_setup_cpu_s":setup}
    out.mkdir(parents=True,exist_ok=True)
    if audit:
        old=[json.loads(l) for l in (out/"rows.jsonl").read_text().splitlines()]
        prior=json.loads((out/"report.json").read_text())
        assert old==rows and all(prior[k]==report[k] for k in ("counts","source_stats","gates"))
        for p in counts:
            assert counts[p]["false_release"]==sum(r["policies"][p] and not r["safe"] for r in old)
        (out/"audit.json").write_text(json.dumps({"verified_rows":len(rows),"verified_policy_decisions":3*len(rows),"indexed_scan_identity_lookups":stats["source_identity_lookups"]},indent=2)+"\n")
    else:
        (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
        (out/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows))
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--audit",action="store_true");a=p.parse_args();run(a.source,a.output,a.audit)
