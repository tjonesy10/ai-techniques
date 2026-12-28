"""Reconstruct recorded full tensors from source tables, without the compiler."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np


def audit(path):
    data=json.loads(path.read_text())
    if len(data["rows"]) != 432:
        raise ValueError("cohort")
    keys=set()
    checked=0
    for row in data["rows"]:
        key=(row["program"],row["case"],row["dtype"])
        if key in keys:
            raise ValueError("duplicate case")
        keys.add(key)
        table, seq, state = row["table"],row["sequence"],row["initial"]
        s=len(table)
        expected=[(state,0,0)]
        for index, symbol in enumerate(seq,1):
            state=table[state][symbol]
            expected.append((state,index,0))
        expected.extend([(state,len(seq),1)]*(len(seq)+2))
        expected_array=np.zeros((len(expected),s+66),dtype=row["dtype"])
        for i,(st,position,halt) in enumerate(expected):
            expected_array[i,st]=expected_array[i,s+position]=1
            expected_array[i,-1]=halt
        if row["trace"] != [list(r) for r in expected]:
            raise ValueError("trajectory mismatch")
        if hashlib.sha256(expected_array.tobytes()).hexdigest()!=row["trace_sha256"]:
            raise ValueError("full numerical tensor mismatch")
        if not row["exact"] or not row["halt_ok"] or not row["fixed"] or row["max_error"]!=0:
            raise ValueError("inconsistent diagnostics")
        checked+=len(expected)
    return {"cases":len(keys),"tensor_rows":checked}


if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1])),sort_keys=True))
