"""Independent X375 receipt audit: only inspect, never run candidate code."""
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

ENV = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null")


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], env=ENV)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def refs(repo):
    rows = git(repo, "for-each-ref", "--format=%(refname) %(objectname)").decode().splitlines()
    return dict(row.split(" ", 1) for row in rows)


def receipt(t):
    raw = json.dumps(t, sort_keys=True, separators=(",", ":")).encode()
    return "refs/receipts/" + hashlib.sha256(raw).hexdigest()


def tree(repo, obj):
    out = {}
    for row in git(repo, "ls-tree", "-rz", obj).split(b"\0"):
        if row:
            header, path = row.split(b"\t")
            mode, kind, oid = header.decode().split()
            require(kind == "blob", "nonblob")
            out[path.decode()] = (mode, git(repo, "cat-file", "blob", oid).decode())
    return out


def parents(repo, obj):
    return [line.split()[1] for line in git(repo, "cat-file", "commit", obj).decode().split("\n\n", 1)[0].splitlines() if line.startswith("parent ")]


def check_fixture(repo, salt, f):
    base, first, second, rebased = (f[k] for k in ("base", "first", "second", "rebased"))
    a, b = "a-" + salt, "b-" + salt
    na, nb = a + "-done", b + "-done"
    def exact(x,y): return {"a.txt": ("100644",x), "b.txt": ("100644",y)}
    expect = [(base,[],exact(a,b)),(first,[base],exact(na,b)),(second,[base],exact(a,nb)),(rebased,[first],exact(na,nb))]
    for obj, par, content in expect:
        require(parents(repo,obj)==par and tree(repo,obj)==content, "bad valid fixture")
    t1 = dict(id="one",revision=1,scope=salt,base=base,path="a.txt",old=a,new=na)
    t2 = dict(id="two",revision=1,scope=salt,base=base,path="b.txt",old=b,new=nb)
    t3 = dict(t2,revision=2,base=first)
    require(f["tickets"]==[t1,t2,t3], "ticket mismatch")
    invalid = f["invalid"]
    require(len(set(invalid))==6, "invalid fixture count")
    bad = [(invalid[0],[base],exact(na+"-wrong",b)),(invalid[1],[base],exact(na,nb)),
           (invalid[2],[base],{"a.txt":("120000",na),"b.txt":("100644",b)}),
           (invalid[3],[second],exact(na,b)),(invalid[4],[base],{"a.txt":("100755",na),"b.txt":("100644",b)}),
           (invalid[5],[base],{"a.txt":("100644",na)})]
    for obj,par,content in bad:
        require(parents(repo,obj)==par and tree(repo,obj)==content, "bad negative fixture")
    dup=f["duplicate"]
    require(dup!=first and parents(repo,dup)==[base] and tree(repo,dup)==exact(na,b), "duplicate fixture")
    z=[base,None,None,None];o=[first,first,None,None];n=[rebased,first,None,rebased]
    expected=[(t1,c,"none",0,"invalid",z,z) for c in invalid]+[
        (t1,first,"before",71,"",z,z),(t1,first,"after",72,"",z,o),
        (t1,first,"none",0,"already",o,o),(t1,dup,"none",0,"receipt-conflict",o,o),
        (t2,second,"none",0,"stale",o,o),(t3,rebased,"before",71,"",o,o),
        (t3,rebased,"after",72,"",o,n),(t3,rebased,"none",0,"already",n,n)]
    require(len(f["rows"])==len(expected), "row count")
    for row,(ticket,c,crash,code,result,before,after) in zip(f["rows"],expected):
        require(row==dict(ticket=ticket["id"],revision=ticket["revision"],candidate=c,crash=crash,exit=code,result=result,before=before,after=after), "timeline discrepancy")
    order=[base,first,second,rebased,*invalid]
    require(f["blind"]==[list(x) for x in zip(order,order[1:])], "blind timeline")
    require(f["final"]==n and f["history"]==[rebased,first,base], "reported final")
    expected_refs={"refs/heads/release":rebased,"refs/heads/blind":invalid[-1],receipt(t1):first,receipt(t3):rebased}
    require(refs(repo)==expected_refs, "live refs differ")
    require(git(repo,"rev-list","--first-parent","refs/heads/release").decode().splitlines()==[rebased,first,base],"live history")
    reported_tree={path:(mode,git(repo,"cat-file","blob",oid).decode()) for path,(mode,kind,oid) in f["final_tree"].items() if kind=="blob"}
    require(reported_tree==exact(na,nb), "reported tree")
    # Verify blind second overwrites first; invalid tip has wrong content.
    require(subprocess.run(["git","-C",str(repo),"merge-base","--is-ancestor",first,second],env=ENV).returncode==1,"not a lost-history control")


def audit(report, root):
    campaign=report["campaign"]; require(campaign in ("alpha","beta"),"campaign")
    require(len(report["fixtures"])==24,"fixture count")
    for i,f in enumerate(report["fixtures"]):
        check_fixture(root/str(i),f"{campaign}-{i:02d}",f)
    repo=root/"tampered"
    actual=refs(repo)
    base=actual["refs/heads/release"]
    salt=f"{campaign}-tampered";a="a-"+salt;b="b-"+salt
    ticket=dict(id="one",revision=1,scope=salt,base=base,path="a.txt",old=a,new=a+"-done")
    dangling=actual[receipt(ticket)]
    require(actual=={"refs/heads/release":base,"refs/heads/blind":base,receipt(ticket):dangling},"tampered refs")
    require(parents(repo,dangling)==[base] and tree(repo,dangling)=={"a.txt":("100644",a+"-done"),"b.txt":("100644",b)}, "dangling receipt fixture")
    require(report["tampered"]==report["dangling"]=="receipt-conflict" and report["negative_unchanged"] is True,"false completion")
    return dict(campaign=campaign,fixtures=24,verified_rows=336,valid_effects=48,invalid_rejected=144,stale_rejected=24,receipt_conflicts=26,precommit_exits=48,postcommit_exits=48,recovered_retries=48,blind_invalid_effects=144,blind_lost_commits=24,gate_pass=True)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--input",type=Path,required=True);p.add_argument("--repos",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    report=json.loads(a.input.read_text());result=audit(report,a.repos)
    # Negative audit of a corrupted receipt row, not the live repo.
    report["fixtures"][0]["rows"][0]["after"][0]=report["fixtures"][0]["first"]
    try:
        audit(report,a.repos)
    except ValueError:
        result["corrupted_report_rejected"]=True
    else:
        raise ValueError("auditor accepted corrupt report")
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
