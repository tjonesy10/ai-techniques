"""Reproduce source labels against the already frozen prompt-only answers.

No teacher reasoning is read. Raw prompts, solutions and messages are not
written to the report. The only post-reveal interpretation adjudication is
explicitly excluded from the blind match count.
"""
import argparse, hashlib, json, re
from collections import Counter
from itertools import permutations
from pathlib import Path
import pyarrow.parquet as pq

def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()

def last_box(solution):
    p=solution.rfind(r"\boxed{")
    if p<0: return None
    depth=1
    for j in range(p+7,len(solution)):
        if solution[j]=="{":depth+=1
        if solution[j]=="}":depth-=1
        if depth==0:return solution[p+7:j]
    return None

def normalize(value):
    if value is None: return None
    value=value.strip()
    m=re.fullmatch(r"\\text\{([A-Za-z]+)\}", value)
    if m:return m.group(1).lower()
    if value==r"u\equiv 0":return "0"
    if re.fullmatch(r"-?\d+",value):return str(int(value))
    if value.lower() in {"median","no","true"}:return value.lower()
    return value

def classify(frozen, label):
    if frozen["status"]!="certified_candidate": return "unresolved"
    if label is None: return "extraction_ambiguous"
    if normalize(frozen["answer"])==normalize(label):return "blind_match"
    return "blind_mismatch"

def literal_product_minimum():
    """Post-reveal recheck of dot-as-multiplication interpretation."""
    best=None; example=None; integer_count=0
    for k,a,n,g,r,o,m,e in permutations(range(1,10),8):
        num=k*a*n*g*a*r*o*o
        den=g*a*m*e
        if num%den==0:
            integer_count+=1
            q=num//den
            if best is None or q<best:
                best=q; example=dict(zip("kangrome",(k,a,n,g,r,o,m,e)))
    assert best==2
    # Separate arithmetic lower bound and an explicit valid witness.
    assert 1*1*2*3*4*5 > 9*8
    assert len({2,3,4,5,6,1,8,9})==8
    assert 2*3*4*5*3*6*1*1 == 2*(5*3*8*9)
    return {"minimum":best,"integer_assignments":integer_count,"witness":example}

def controls():
    n={"status":"certified_candidate","answer":"17"}
    assert classify(n,"17")=="blind_match"
    assert classify(n,"18")=="blind_mismatch"
    assert classify(n,None)=="extraction_ambiguous"
    assert classify({"status":"unresolved","answer":None},"17")=="unresolved"
    assert classify({"status":"certified_candidate","answer":"true"},r"\text{False}")=="blind_mismatch"
    assert classify({"status":"certified_candidate","answer":"0"},r"\frac{0}{1}")=="blind_mismatch" # conservative
    assert last_box(r"x \boxed{1} y \boxed{\frac{1}{2}}")==r"\frac{1}{2}"
    assert last_box(r"\boxed{1")==None
    return 6 # deliberate wrong, absent, unsupported, wrong truth, unsupported equivalence, malformed box

def sample_rows(parquet, indices, full=False):
    columns=["id","prompt","solution","verified","output_tokens"]
    if full:
        return pq.read_table(parquet,columns=columns).take(indices).to_pylist()
    # Locate exact row offsets before materializing only relevant row groups.
    from bisect import bisect_right
    from collections import defaultdict
    pf=pq.ParquetFile(parquet)
    offsets=[0]
    for group in range(pf.num_row_groups):
        offsets.append(offsets[-1]+pf.metadata.row_group(group).num_rows)
    by_group=defaultdict(list)
    for position,index in enumerate(indices):
        assert 0<=index<offsets[-1]
        group=bisect_right(offsets,index)-1
        by_group[group].append((position,index-offsets[group]))
    result=[None]*len(indices)
    for group, entries in by_group.items():
        batch=pf.read_row_group(group,columns=columns).take([i for _,i in entries]).to_pylist()
        for (position,_),row in zip(entries,batch):
            result[position]=row
    assert all(r is not None for r in result)
    return result

def audit(parquet,manifest,frozen,full=False):
    with open(parquet,"rb") as f: actual=hashlib.file_digest(f,"sha256").hexdigest()
    assert actual==manifest["sha256"]
    chosen=[r for g in manifest["groups"] for r in g["sample"]]
    by_id={r["id"]:r for r in frozen["answers"]}
    assert len(by_id)==len(chosen)==14
    rows=sample_rows(parquet,[r["index"] for r in chosen],full=full)
    receipts=[]
    for entry,row in zip(chosen,rows):
        assert entry["id"]==row["id"]
        case=by_id[row["id"]]
        prompt_hash=sha(row["prompt"])
        assert prompt_hash==case["prompt_sha256"]
        label=last_box(row["solution"] or "")
        disposition=classify(case,label)
        post=None
        if row["id"]=="of10k_001818":
            assert disposition=="blind_mismatch"
            post=literal_product_minimum()
            post["source_label_matches_literal_product"]=(normalize(label)==str(post["minimum"]))
            post["note"]="Frozen solution assumed concatenation. Dots in the prompt support multiplication. Post-reveal arithmetic verifies the source under literal multiplication; not a blind success or demonstrated label defect."
        receipts.append({"id":row["id"],"prompt_sha256":prompt_hash,"solution_sha256":sha(row["solution"] or ""),"verified_flag":row["verified"],"source_output_tokens":row["output_tokens"],"source_box":label,"frozen_answer":case["answer"],"disposition":disposition,"post_reveal":post})
    assert len(set(r["prompt_sha256"] for r in receipts))==14
    return {"counts":dict(Counter(r["disposition"] for r in receipts)),"all_verified_flags_true":all(r["verified_flag"] is True for r in receipts),"distinct_prompt_hashes":14,"negative_controls":controls(),"receipts":receipts}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("parquet",type=Path);p.add_argument("manifest",type=Path);p.add_argument("frozen",type=Path)
    p.add_argument("--full",action="store_true",help="Whole-column decode baseline")
    a=p.parse_args()
    res=audit(a.parquet,json.loads(a.manifest.read_text()),json.loads(a.frozen.read_text()),full=a.full)
    print(json.dumps(res,indent=2))
