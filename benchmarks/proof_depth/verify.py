"""Independent persisted-row coverage and metrics recount."""
import json,sys
from pathlib import Path
from fixtures import cases

def verify(path):
    r=json.loads((path/"report.json").read_text())
    rows=[json.loads(l) for n in r["case_files"] for l in (path/n).read_text().splitlines()]
    gold={c["id"]:c["gold"] for c in cases()}
    assert len(rows)==len(gold)==len({x["id"] for x in rows})==112
    for x in rows:
        p=x["profile"]
        assert x["gold"]==gold[x["id"]]=={"depth":p["depth"],"size":p["size"],"mandatory_rule_count":len(p["mandatory_rules"]),
                    "mandatory_fact_count":len(p["mandatory_facts"]),"minimal_rule_sets":x["oracle_minimal_rule_sets"]}
    measures={"cases":len(rows),"oracle_subsets_checked":sum(x["oracle_subsets_checked"] for x in rows),
               "reachable":sum(x["profile"]["depth"] is not None for x in rows),
               "nominal_overstates_depth":sum(x["profile"]["depth"] is not None and x["nominal"]>x["profile"]["depth"] for x in rows),
               "nominal_overstates_size":sum(x["profile"]["size"] is not None and x["nominal"]>x["profile"]["size"] for x in rows),
               "first_proof_nonminimal":sum(x["first_proof_size"] is not None and x["first_proof_size"]>x["profile"]["size"] for x in rows),
               "zero_mandatory_nontrivial":sum(x["profile"]["size"] is not None and x["profile"]["size"]>0 and not x["profile"]["mandatory_rules"] for x in rows)}
    assert all(r["metrics"][k]==v for k,v in measures.items()) and all(r["controls"].values())
    return measures
if __name__=="__main__":print(json.dumps(verify(Path(sys.argv[1]))))
