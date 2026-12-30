"""Retrospective source-number candidate audit. No intent or answer labels."""
import collections
import datetime
import hashlib
import json
import re
import sys
import time
import zipfile
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from runtime import calculation_dag as g
from runtime.persistent_worker import hash_of
from tools.x536_conversation_dag import PIN, STEP, qualify

TEXT_NUM = re.compile(
    r"(?<![\w.,+\-])(?:\(-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,8})?\)|"
    r"-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,8})?)(?!\w|[.,]\d)"
)


def operands(raw):
    raw = raw.strip()
    if g.NUM.fullmatch(raw):
        return [raw]
    chunks = raw.split(")")
    if chunks[-1].strip():
        return None
    out = []
    for i, chunk in enumerate(chunks[:-1]):
        if i:
            chunk = chunk.strip()
            if not chunk.startswith(","):
                return None
            chunk = chunk[1:].strip()
        m = STEP.fullmatch(chunk + ")")
        if not m:
            return None
        for arg in m.groups()[1:]:
            arg = arg.strip()
            if g.NUM.fullmatch(arg):
                out.append(arg)
            elif not re.fullmatch(r"#\d+|const_\d+", arg):
                return None
    return out if chunks[:-1] else None


def table_values(row):
    for i, line in enumerate(row["table"][1:], 1):
        for j, raw in enumerate(line[1:], 1):
            try:
                v, _ = g.surface(raw)
                if abs(v) <= 10**9:
                    yield ((i,j),v)
            except g.Hold:
                pass


def decimal_surface(raw):
    s = raw.strip().replace(",", "").replace(" ", "")
    if s.startswith("(") and s.endswith(")"):
        s = "-" + s[1:-1]
    if s.count("$") > 1:
        return None
    s = s.replace("$", "")
    if len(s)>24 or re.fullmatch(r"-?[0-9]+(?:\.[0-9]{1,8})?",s) is None:
        return None
    v = Decimal(s)
    return v if abs(v) <= 10**9 else None


def independent_cells(row):
    out = []
    for i, line in enumerate(row["table"]):
        if i == 0:
            continue
        for j, raw in enumerate(line):
            if j == 0:
                continue
            v = decimal_surface(raw)
            if v is not None:
                out.append(((i,j),v))
    return out


def prose_index(row):
    idx = collections.defaultdict(list)
    for field in ("pre_text","post_text"):
        for i, line in enumerate(row[field]):
            for m in TEXT_NUM.finditer(line):
                raw=m.group()
                if len(raw)>24:
                    continue
                v=decimal_surface(raw)
                if v is not None:
                    idx[Fraction(v)].append((field,i,m.start(),m.end()))
    return idx


def accept_candidate(value, addresses, expected_value, expected_addresses):
    return value == expected_value and addresses == expected_addresses


def run(rows, reverse=False):
    w=time.perf_counter()
    c=collections.Counter(); subgroup=collections.Counter(); traces=[]
    scan_cpu=index_cpu=0.0
    for row in (reversed(rows) if reverse else rows):
        try:
            qualify(row)
            disposition="qualified"
        except g.Hold as e:
            disposition=str(e)
        c["rows"]+=1;c["qualification:"+disposition]+=1
        sub=disposition=="ambiguous_or_missing_cell"
        vals=list(table_values(row)); decimal=independent_cells(row)
        assert sorted(vals)==sorted((a,Fraction(v)) for a,v in decimal)
        if reverse:
            vals.reverse()
        s=time.process_time()
        idx=collections.defaultdict(list)
        for a,v in vals:
            idx[v].append(a)
        index_cpu+=time.process_time()-s
        c["table_addresses"]+=len(vals);c["index_keys"]+=len(idx)
        pidx=prose_index(row)
        turns=list(enumerate(row["annotation"]["turn_program"]))
        if reverse: turns.reverse()
        row_categories=set()
        for turn, raw in turns:
            c["turns"]+=1
            args=operands(raw)
            if args is None:
                c["unsupported_turns"]+=1
                continue
            indexed=list(enumerate(args))
            if reverse:indexed.reverse()
            for arg, token in indexed:
                v=Fraction(token)
                s=time.process_time()
                full=sorted(a for a,x in vals if x==v)
                scan_cpu+=time.process_time()-s
                s=time.process_time()
                mapped=sorted(idx.get(v,[]))
                index_cpu+=time.process_time()-s
                truth=sorted(a for a,x in decimal if x==Decimal(token))
                assert accept_candidate(v,full,Fraction(Decimal(token)),truth)
                assert accept_candidate(v,mapped,Fraction(Decimal(token)),truth)
                prose=sorted(pidx.get(v,[]))
                for f,i,start,end in prose:
                    rawspan=row[f][i][start:end]
                    assert Decimal(token)==decimal_surface(rawspan)
                    c["text_spans_checked"]+=1
                category="missing" if not truth else "unique" if len(truth)==1 else "duplicate"
                c["literals"]+=1;c[category]+=1
                row_categories.add(category)
                if sub:subgroup[category]+=1
                if category=="missing":
                    k="prose_"+("zero" if not prose else "one" if len(prose)==1 else "multiple")
                    c[k]+=1
                    if sub:subgroup[k]+=1
                if len(truth)>1:
                    assert not accept_candidate(v,truth[:-1],Fraction(Decimal(token)),truth)
                    c["drop_duplicate_rejected"]+=1
                if truth:
                    assert not accept_candidate(v,[(0,0)]+truth[1:],Fraction(Decimal(token)),truth)
                    c["wrong_address_rejected"]+=1
                    assert not accept_candidate(v+1,mapped,Fraction(Decimal(token)),truth)
                    c["wrong_value_rejected"]+=1
                traces.append((hash_of(row["id"]),turn,arg,token,truth,prose))
        if sub:
            subgroup["rows"]+=1
            for cat in row_categories:
                subgroup["rows_with_"+cat]+=1
            if "missing" in row_categories and "duplicate" in row_categories:
                subgroup["rows_with_both"]+=1
    return dict(counts=dict(c),ambiguity_rows=dict(subgroup),digest=hash_of(sorted(traces)),
                scan_cpu_s=scan_cpu,index_cpu_s=index_cpu,wall_s=time.perf_counter()-w)


def main(source,dest):
    started=datetime.datetime.now(datetime.timezone.utc).isoformat()
    with open(source,"rb") as f:
        assert hashlib.file_digest(f,"sha256").hexdigest()==PIN
    with zipfile.ZipFile(source) as z:
        rows=json.loads(z.read("data/dev.json"))
    a=run(rows); b=run(rows,True);c=a["counts"]; ss=a["ambiguity_rows"]
    gates=[len(rows)==c["rows"]==421,ss["rows"]==196,
           c["literals"]==c["missing"]+c["unique"]+c["duplicate"] and c["literals"]>0,
           c["text_spans_checked"]>0,
           min(c["drop_duplicate_rejected"],c["wrong_address_rejected"],c["wrong_value_rejected"])>0,
           a["digest"]==b["digest"] and a["counts"]==b["counts"] and ss==b["ambiguity_rows"] and max(a["wall_s"],b["wall_s"])<=120]
    result=dict(started_at=started,completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                source_sha256=PIN,forward=a,reverse=b,gates=gates,
                economic=all(r["index_cpu_s"]<=.9*r["scan_cpu_s"] for r in (a,b)))
    Path(dest).write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main(*sys.argv[1:])
