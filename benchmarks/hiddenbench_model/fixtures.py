"""Pinned HiddenBench decision diagnostic: no gold in prompt."""
import hashlib,json
from pathlib import Path
DATA_SHA="2815afffca4e470d1dfbc81e625160447df1109ce371968181c9e1e6b90443a3"
MODEL_SHA="74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
IDS=tuple(range(3,59,5))
ARMS=("shared","union","duplicate")
ORDERS=("forward","reverse")
def data(path):
    b=Path(path).read_bytes()
    if hashlib.sha256(b).hexdigest()!=DATA_SHA:raise ValueError("dataset mismatch")
    rows=json.loads(b);out={r["id"]:r for r in rows};assert len(out)==65 and all(i in out for i in IDS);return out
def fixture(row,arm,order):
    options=list(row["possible_answers"])
    if order=="reverse":options.reverse()
    choices=dict(zip("ABCD",options))
    shared=row["shared_information"];hidden=row["hidden_information"]
    if arm=="shared":evidence=list(shared)
    elif arm=="union":evidence=shared+hidden
    elif arm=="duplicate":evidence=[fact for h in hidden for fact in [*shared,h]]
    else:raise ValueError(arm)
    body="Scenario:\n"+row["description"]+"\nEvidence:\n"+"\n".join("- "+x for x in evidence)+"\nChoose the best answer using the evidence. Repeated text does not create independent evidence. Return only one option letter.\n"+"\n".join(k+": "+x for k,x in choices.items())+"\nAnswer letter:"
    prompt="<|im_start|>system\nYou are a careful decision maker. Use the stated evidence to select one answer option, not a discussion.<|im_end|>\n<|im_start|>user\n"+body+"<|im_end|>\n<|im_start|>assistant\n"
    gold=next(k for k,v in choices.items() if v==row["correct_answer"])
    return prompt,choices,gold
