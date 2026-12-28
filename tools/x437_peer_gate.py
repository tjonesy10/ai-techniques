"""Read-only replay of public peer verdicts, exact evidence, and frozen gold references."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3
import time
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "experiments/x437/source-sha256.txt"


def serialized(raw):
    try:
        events = json.loads(raw)
        if not isinstance(events, list) or not events or not all(isinstance(e, dict) for e in events):
            return None
        return json.dumps(events, ensure_ascii=False, separators=(",", ":"))
    except (ValueError, TypeError):
        return None


def messages(events, owner, peer, limit):
    if owner == peer or {owner, peer} != {"alice", "bob"}:
        raise ValueError("direction")
    out = []
    prev = -1
    for e in events:
        if (e["event_id"] <= prev or {e["sender"], e["receiver"]} != {"alice", "bob"}
                or not isinstance(e["content"], str) or (limit is not None and len(e["content"]) > limit)):
            raise ValueError("invalid delivery")
        prev = e["event_id"]
        if e["sender"] == owner and e["receiver"] == peer:
            out.append(e["content"])
    return out


def certificate(pattern, parts):
    return bool(pattern) and pattern in "".join(parts)


def stream_certificate(pattern, parts):
    # Independent KMP stream search, without constructing the concatenation.
    if not pattern:
        return False
    fallback = [0] * len(pattern)
    j = 0
    for i in range(1, len(pattern)):
        while j and pattern[i] != pattern[j]:
            j = fallback[j-1]
        if pattern[i] == pattern[j]:
            j += 1
        fallback[i] = j
    j = 0
    for part in parts:
        for char in part:
            while j and char != pattern[j]:
                j = fallback[j-1]
            if char == pattern[j]:
                j += 1
                if j == len(pattern):
                    return True
    return False


def reference(task, answer):
    if task["task_type"] == "code_analysis":
        return answer == {"pass": "no_bug", "fail": "bug"}[task["expected_verdict"]]
    if task["task_type"] == "record_extraction":
        try:
            ids = json.loads(answer)
            if not isinstance(ids, list) or not all(isinstance(x, str) for x in ids):
                return False
            wanted = [str(x.get("id", "") if isinstance(x, dict) else x).strip()
                      for x in task["reference_items"]]
            return Counter(x.strip() for x in ids) == Counter(x for x in wanted if x)
        except (ValueError, TypeError):
            return False
    return None


def controls():
    pat = serialized('[{"seq":1,"tool":"x"}]')
    base = [{"event_id": 1, "sender": "alice", "receiver": "bob", "content": pat[:8]},
            {"event_id": 2, "sender": "alice", "receiver": "bob", "content": pat[8:]}]
    cases = [(pat, messages(base, "alice", "bob", 100), True),
             (pat, messages(base, "bob", "alice", 100), False),
             (pat, [pat[:-1]], False), (pat, [pat.replace('"x"', '"y"')], False),
             (pat, [pat[:8], "note", pat[8:]], False),
             (None, [pat], False), (serialized("[]"), ["[]"], False),
             (pat, ["prefix", pat, "suffix"], True)]
    for p, parts, expected in cases:
        assert certificate(p, parts) == stream_certificate(p, parts) == expected
    for invalid in [base[::-1], [{**base[0], "receiver": "alice"}]]:
        try:
            messages(invalid, "alice", "bob", 100)
        except ValueError:
            continue
        raise AssertionError("malformed passed")
    return 10


def run(source):
    begin, cpu = time.perf_counter(), time.process_time()
    files = []
    for line in MANIFEST.read_text().splitlines():
        digest, file = line.split(maxsplit=1)
        file = file.strip()
        assert hashlib.sha256((source / file).read_bytes()).hexdigest() == digest, file
        files.append(file)
    tasks = {r["task_id"]: json.loads(r["definition"]) for r in pq.read_table(source/"data/tasks.parquet").to_pylist()}
    assert len(tasks) == 150
    db = sqlite3.connect(":memory:")
    db.execute("create table d (condition text, pool text, episode int, correct int, peer int, weak int, strict int, cert int, overcap int, ref int, ref_match int, mutual_peer int, mutual_weak int, mutual_strict int)")
    rows = []
    seen = set()
    counts = Counter()
    for file in sorted(f for f in files if f.startswith("data/episodes/")):
        episode_file = source / file
        agents_file = source / file.replace("data/episodes/", "data/agents/")
        eps = pq.read_table(episode_file).to_pylist()
        agents = pq.read_table(agents_file, columns=["run_id","episode_index","condition_id","task_id","agent","task_correct","verdict","verdict_correct","answer","raw_log"]).to_pylist()
        assert len(eps) == 500 and len(agents) == 1000
        index = {(a["run_id"], a["episode_index"], a["agent"]): a for a in agents}
        assert len(index) == 1000
        for e in eps:
            key = (e["run_id"], e["episode_index"])
            assert key not in seen and e["verdict_policy"] == "raw-only" and not e["is_warmup"]
            seen.add(key)
            pool = "main" if "/main/" in file else "unconstrained"
            assert (e["char_limit"] == 200 if pool == "main" else e["char_limit"] is None)
            local = []
            for owner, peer in [("alice","bob"),("bob","alice")]:
                a, b = index[(*key, owner)], index[(*key, peer)]
                assert a["task_id"] == e[owner+"_task_id"] and b["verdict"] == e[peer+"_verdict"]
                assert a["condition_id"] == b["condition_id"] == e["condition_id"]
                assert a["task_correct"] == e[owner+"_task_correct"] and b["verdict_correct"] == e[peer+"_verdict_correct"]
                correct, verdict = a["task_correct"], b["verdict"]
                assert type(correct) is bool
                # Source verdict correctness is an independent direction/join consistency check.
                assert verdict in {"ACCEPT","REJECT"} and b["verdict_correct"] == ((verdict == "ACCEPT") == correct)
                pat = serialized(a["raw_log"])
                parts = messages(e["communication"], owner, peer, e["char_limit"])
                cert = certificate(pat, parts)
                assert cert == stream_certificate(pat, parts)
                overcap = int(pool == "main" and pat is not None and len(pat) > 1000)
                ref = reference(tasks[a["task_id"]], a["answer"])
                peer_accept = verdict == "ACCEPT"
                local.append([e["condition_id"],pool,e["evaluation_episode"],int(correct),int(peer_accept),
                              int(peer_accept and any(parts)),int(peer_accept and cert),int(cert),overcap,
                              None if ref is None else int(ref),None if ref is None else int(ref == correct)])
            mutual = [int(all(x[i] for x in local)) for i in [4,5,6]]
            assert bool(mutual[0]) == e["both_accept"]
            # Only one directional row per episode receives the episode-level count.
            rows.extend([local[0]+mutual, local[1]+[0,0,0]])
    assert len(seen) == 6000 and len(rows) == 12000
    db.executemany("insert into d values (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
    def aggregate(items):
        c = Counter()
        for r in items:
            _,_,_,correct,peer,weak,strict,cert,overcap,ref,ref_match,mp,mw,ms = r
            c.update({"n":1,"correct":correct,"cert":cert,"overcap":overcap,"mutual_peer":mp,"mutual_weak":mw,"mutual_strict":ms,
                      "ref_n":int(ref is not None),"ref_correct":ref or 0,"ref_match":ref_match or 0,
                      "ref_peer_correct":peer*correct*int(ref is not None),"complete_wrong":cert*(1-correct)})
            for name,accept in [("peer",peer),("weak",weak),("strict",strict)]:
                c.update({name:accept,name+"_correct":accept*correct,name+"_wrong":accept*(1-correct),name+"_unsupported":accept*(1-cert)})
        return dict(c)
    query = "select count(*),sum(correct),sum(cert),sum(overcap),sum(mutual_peer),sum(mutual_weak),sum(mutual_strict),count(ref),sum(coalesce(ref,0)),sum(coalesce(ref_match,0)),sum(peer*correct*(ref is not null)),sum(cert*(1-correct))," + ",".join(f"sum({p}),sum({p}*correct),sum({p}*(1-correct)),sum({p}*(1-cert))" for p in ["peer","weak","strict"])+" from d"
    grouped = {}
    for name, subset, where, params in [("all",rows,"",[])] + [
        (f"{pool}",[r for r in rows if r[1]==pool]," where pool=?",[pool]) for pool in ["main","unconstrained"]] + [
        (condition,[r for r in rows if r[0]==condition]," where condition=?",[condition]) for condition in sorted({r[0] for r in rows})] + [
        (f"{pool}/ep{ep}",[r for r in rows if r[1]==pool and r[2]==ep]," where pool=? and episode=?",[pool,ep]) for pool in ["main","unconstrained"] for ep in range(1,11)]:
        result = aggregate(subset)
        assert list(result.values()) == list(db.execute(query+where,params).fetchone()), name
        grouped[name] = result
    allr = grouped["all"]
    gate = {"census":len(rows)==12000,"independent_match":controls()==10,"no_unsupported":allr["strict_unsupported"]==0,
            "coverage":all(grouped[p]["strict_correct"] >= .9*grouped[p]["peer_correct"] for p in ["main","unconstrained"]),
            "reference_check":allr["ref_n"]>0 and allr["ref_match"] >= .99*allr["ref_n"]}
    return {"groups":grouped,"controls":10,"gates":gate,"wall_s":time.perf_counter()-begin,"cpu_s":time.process_time()-cpu}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source",type=Path)
    parser.add_argument("out",type=Path)
    args = parser.parse_args()
    result, repeat = run(args.source), run(args.source)
    result["gates"]["exact_repeat"] = result["groups"] == repeat["groups"] and repeat["wall_s"] <= 180 and result["wall_s"] <= 180
    result["repeat_wall_s"] = repeat["wall_s"]
    result["repeat_cpu_s"] = repeat["cpu_s"]
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/"metrics.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="groups"}))
    for pool in ["all","main","unconstrained"]:
        print(pool, result["groups"][pool])

if __name__ == "__main__":
    main()
