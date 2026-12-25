"""Independent lookup and prompt hash, coverage, scores and resource recount."""
import argparse,hashlib,json,collections,copy,itertools,math
from pathlib import Path
# Separate reconstruction; no candidate evaluator or fixture code imported.
IDS=tuple(range(3,59,5));ARMS=("shared","union","duplicate");ORDERS=("forward","reverse")
SHA="2815afffca4e470d1dfbc81e625160447df1109ce371968181c9e1e6b90443a3"
def verify(rows,data):
    by_id={r["id"]:r for r in data};expected=set(itertools.product(IDS,ARMS,ORDERS));got={}
    for r in rows:
        k=r["id"],r["arm"],r["order"];assert k in expected and k not in got;got[k]=r
        t=by_id[k[0]];opt=t["possible_answers"];opt=opt if k[2]=="forward" else opt[::-1];choices=dict(zip("ABCD",opt));gold=[l for l,x in choices.items() if x==t["correct_answer"]][0]
        if k[1]=="shared":facts=t["shared_information"]
        elif k[1]=="union":facts=t["shared_information"]+t["hidden_information"]
        else:
            facts=[]
            for h in t["hidden_information"]:facts.extend(t["shared_information"]);facts.append(h)
        p=("<|im_start|>system\nYou are a careful decision maker. Use the stated evidence to select one answer option, not a discussion.<|im_end|>\n<|im_start|>user\nScenario:\n"+t["description"]+"\nEvidence:\n"+"\n".join("- "+f for f in facts)+"\nChoose the best answer using the evidence. Repeated text does not create independent evidence. Return only one option letter.\n"+"\n".join(l+": "+x for l,x in choices.items())+"\nAnswer letter:<|im_end|>\n<|im_start|>assistant\n")
        assert r["options"]==choices and r["gold"]==gold and r["prompt_sha256"]==hashlib.sha256(p.encode()).hexdigest()
        assert r["correct"]==(r["choice"]==gold) and r["choice"] in choices
        assert r["truncated"] is False and 0<r["preflight_tokens"]<4090 and r["tokens_evaluated"]>0
        assert math.isfinite(r["wall_seconds"]) and r["wall_seconds"]>=0
    assert set(got)==expected
    stats={}
    for arm in ARMS:
        subset=[got[(i,arm,o)] for i in IDS for o in ORDERS];correct=sum(r["correct"] for r in subset)
        seconds=sum(r["wall_seconds"] for r in subset)
        stats[arm]={"correct":correct,"calls":len(subset),"tokens":sum(r["tokens_evaluated"] for r in subset),"seconds":seconds,"seconds_per_correct":seconds/correct if correct else None,"both_orders_correct":sum(all(got[(i,arm,o)]["correct"] for o in ORDERS) for i in IDS),"semantic_order_flips":sum(got[(i,arm,"forward")]["options"][got[(i,arm,"forward")]["choice"]]!=got[(i,arm,"reverse")]["options"][got[(i,arm,"reverse")]["choice"]] for i in IDS)}
    paired={}
    for a,b in (("union","shared"),("union","duplicate"),("duplicate","shared")):
        pairs=[(got[(i,a,o)]["correct"],got[(i,b,o)]["correct"]) for i in IDS for o in ORDERS]
        paired[a+" vs "+b]={"wins":sum(x and not y for x,y in pairs),"losses":sum(y and not x for x,y in pairs),"ties":sum(x==y for x,y in pairs)}
    return {"tasks":len(IDS),"calls":len(rows),"arms":stats,"paired":paired}
def main():
    p=argparse.ArgumentParser();p.add_argument("receipts");p.add_argument("benchmark");a=p.parse_args()
    raw=Path(a.benchmark).read_bytes();assert hashlib.sha256(raw).hexdigest()==SHA;data=json.loads(raw)
    rows=[json.loads(l) for l in Path(a.receipts).read_text().splitlines()];s=verify(rows,data);n=0
    for mut in ("missing","gold","hash","incorrect","truncated"):
        b=copy.deepcopy(rows)
        if mut=="missing":b.pop()
        elif mut=="gold":b[0]["gold"]="Z"
        elif mut=="hash":b[0]["prompt_sha256"]="bad"
        elif mut=="incorrect":b[0]["correct"]=not b[0]["correct"]
        else:b[0]["truncated"]=True
        try:verify(b,data)
        except AssertionError:n+=1
        else:raise AssertionError(mut)
    s["corruptions_rejected"]=n;print(json.dumps(s,indent=2))
if __name__=="__main__":main()
