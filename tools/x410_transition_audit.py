"""Freeze fixture histories, run Rust, compare against independent prefix-language oracle."""
import argparse, collections, itertools, json, pathlib, subprocess
BASE = "observe propose act verify approve begin receipt complete".split()
# Accepted prefixes determine phase; no reference to Rust state structure.
PHASES = ["Ready", "Observed", "Proposed", "Proposed", "Verified", "Approved", "UnknownEffect", "ReceiptChecked", "Completed"]
EVENTS = "observe missing conflict propose unsupported act ask wait abstain reject verify badverify approve deny begin revoked stale receipt badreceipt complete badcomplete cancel".split()
def cases():
    out=[]
    def add(seq, limit=32): out.append(dict(id=len(out), limit=limit, events=seq))
    add(BASE)
    for n in range(9):
        for event in EVENTS:
            for tag in ("", "scope:", "rev:", "payload:"):
                add(BASE[:n]+[tag+event]+BASE[n:])
    for obs, prop, decision in itertools.product(("observe","missing","conflict"),("propose","unsupported"),("act","ask","wait","abstain","reject")):
        add([obs,prop,decision]+BASE[3:])
    for lim in range(10): add(BASE+["cancel","receipt","complete"],lim)
    for event in ("badreceipt","badcomplete","scope:receipt","rev:receipt","payload:receipt","cancel","begin"):
        add(BASE[:6]+[event]+BASE[6:])
    return out
def expected(row):
    accepted=[]; phase="Ready"; result=[]
    for word in row["events"]:
        tag,sep,e=word.partition(":")
        if not sep: e=tag; tag="valid"
        reason="ok"
        if tag!="valid": reason="Binding"
        elif phase in ("Completed","Denied","Failed","Cancelled"):reason="Terminal"
        elif len(accepted)>=row["limit"]:reason="Budget"
        elif e=="cancel":
            if phase in ("UnknownEffect","ReceiptChecked"):reason="Uncertain"
            else: phase="Cancelled"
        elif phase=="Ready" and e in ("observe","missing","conflict"):phase="Observed"
        elif phase=="Observed" and e in ("propose","unsupported"):phase="Proposed"
        elif len(accepted)==2 and e in ("act","ask","wait","abstain","reject"):
            if e=="act":
                if accepted!=["observe","propose"]:reason="MissingPremise"
            else:phase="Denied" if e=="reject" else "Waiting"
        elif accepted==BASE[:3] and e in ("verify","badverify"):phase="Verified" if e=="verify" else "Failed"
        elif accepted==BASE[:4] and e in ("approve","deny"):phase="Approved" if e=="approve" else "Denied"
        elif accepted==BASE[:5] and e in ("begin","stale","revoked"):
            if e=="stale":reason="Stale"
            elif e=="revoked":reason="Grant"
            else:phase="UnknownEffect"
        elif accepted==BASE[:6] and e in ("receipt","badreceipt"):
            if e=="badreceipt":reason="Verification"
            else:phase="ReceiptChecked"
        elif accepted==BASE[:7] and e in ("complete","badcomplete"):
            if e=="badcomplete":reason="Verification"
            else:phase="Completed"
        else:reason="Order"
        if reason=="ok":accepted.append(e)
        result.append(f"{reason}:{phase}:{len(accepted)}")
    return result
def audit(rows):
    reference=cases()
    assert len(rows)==len(reference)
    for row,case in zip(rows,reference):
        assert {k:row[k] for k in case}==case
        assert row["outcomes"]==expected(case), (case,row["outcomes"],expected(case))
    return True
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["run","audit"]);p.add_argument("file");p.add_argument("--bin",default="/tmp/verified-sim")
    args=p.parse_args();file=pathlib.Path(args.file)
    if args.mode=="run":
        corpus=cases()
        data="".join(f'{c["id"]} {c["limit"]} '+ " ".join(c["events"])+"\n" for c in corpus)
        result=subprocess.run([args.bin],input=data,text=True,capture_output=True,check=True,timeout=30).stdout
        rows=[]
        for case,line in zip(corpus,result.splitlines(),strict=True):
            i,*out=line.split("\t");assert int(i)==case["id"]
            rows.append(dict(case,outcomes=out))
        file.write_text("".join(json.dumps(r)+"\n" for r in rows))
    else:rows=[json.loads(l) for l in file.read_text().splitlines()]
    audit(rows)
    corruptions=0
    for index,field in [(0,"outcomes"),(1,"limit"),(2,"events")]:
        altered=[dict(r) for r in rows];r=altered[index]
        r[field] = ["ok:Completed:1"] if field=="outcomes" else (0 if field=="limit" else ["complete"])
        try:audit(altered)
        except AssertionError:corruptions+=1
    counts=collections.Counter(o.split(":")[0] for r in rows for o in r["outcomes"])
    # Audit includes exact trace agreement, not a proof of arbitrary histories.
    gates=[len(rows)==840, rows[0]["outcomes"][-1]=="ok:Completed:8", all(counts[x]>0 for x in ("Binding","Terminal","Order","MissingPremise","Verification","Grant","Stale","Budget","Uncertain")), corruptions==3, all("Completed" not in o or o.startswith(("Terminal:Completed","Binding:Completed","ok:Completed")) for r in rows for o in r["outcomes"]), all(int(o.rsplit(":",1)[1])<=r["limit"] for r in rows for o in r["outcomes"])]
    print(json.dumps(dict(cases=len(rows),transitions=sum(counts.values()),verdicts=counts,corruptions_rejected=corruptions,gates=gates,gates_passed=sum(gates)),sort_keys=True))
if __name__=="__main__":main()
