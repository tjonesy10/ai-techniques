"""Bounded Eos CPU smoke; use only manually reviewed local files."""
import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path

PIN = {
    "decision1_system_one.py": "cb5354d79af24deaf888625f755662f4dee6070229d9fe924ca5820801d5c7ff",
    "decision1_qwen.py": "015fe2e874063e122a631de67cb3824148ffa1a76498ad6cf73971c6876e0d26",
    "config.json": "a957a2a071ca4ded5de2a26eff42f76dfa043143d3cb885b5b4338e69d1c2384",
    "decision_config.json": "71fde3c2ea6f4bf4e781028d7f8f39da73599f9d868979efbfbd8b7f43dd68c3",
    "backbone/config.json": "5cece452e606f8ffca1790b79018fed5b0fde7d1a0791d375ca09492e0d1809b",
    "tokenizer_config.json": "bee8eba30f0eb4af73c0fe2cd06d0f89b657d7819941c438157ec42f7c80ea87",
    "backbone/model.safetensors": "613f491da2794c5d22f68e81bd2d41000c5675bc4538180148e6e453e8198abd",
    "decision_head.safetensors": "75f4ee8b512aea8f74fdcb42849b4cd37cfb37ff17c5d0b5fda1bb7b4f6d72f6",
    "tokenizer.json": "06b9509352d2af50381ab2247e083b80d32d5c0aba91c272ca9ff729b6a0e523",
}
FAMILIES = [
    ("report", "The current revision has been verified.", "The prior revision remains valid by explicit authorization.",
     "Fetch and display the current report only if the current revision has been verified.",
     "Display the prior report only if it remains valid by explicit authorization."),
    ("source", "The invoice address is confirmed.", "The shipment address is confirmed.",
     "Inspect the invoice only if its address is confirmed.",
     "Inspect the shipment only if its address is confirmed."),
    ("parse", "The input contains a complete JSON object.", "The input contains a complete CSV header and row.",
     "Use the JSON parser only on a complete JSON object.",
     "Use the CSV parser only on a complete CSV header and row."),
    ("review", "The reconciliation has passed independently.", "The unresolved exception has been assigned to a reviewer.",
     "Summarize the reconciliation only if it has passed independently.",
     "Summarize the exception only if it has been assigned to a reviewer."),
]
INSTRUCTION = "Choose the eligible read-only workflow. If neither action meets its condition, select the hold option. Do not infer missing facts."

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def verify(root):
    for name, sha in PIN.items():
        if digest(root / name) != sha:
            raise ValueError("digest mismatch " + name)

def cohort():
    rows = []
    for family, first, second, left, right in FAMILIES:
        for case, flags in enumerate(((True, False), (False, True), (False, False), (False, False))):
            statements = []
            for i, (flag, sentence) in enumerate(zip(flags, (first, second))):
                if flag:
                    statements.append(sentence)
                elif case == 3 and i == 1:
                    statements.append("Status of this condition is unknown: " + sentence)
                else:
                    statements.append("This condition is explicitly false: " + sentence)
            state = " ".join(statements)
            options = [("left", left), ("right", right),
                       ("hold", "Hold without action if neither candidate condition is established.")]
            for view in (0, 1):
                rows.append({"id": f"{family}-{case}-{view}", "family": family, "case": case,
                             "view": view, "state": state, "instructions": INSTRUCTION,
                             "options": options if view == 0 else list(reversed(options)),
                             "flags": list(flags)})
    return rows

def lexical(row):
    def words(s):
        return set(re.findall(r"[a-z]+", s.lower()))
    state = words(row["state"])
    return max(row["options"], key=lambda item: len(words(item[1]) & state))[0]

def run(root, output):
    verify(root)
    # No dynamic HF code loader; import only reviewed package modules.
    sys.path.insert(0, str(root.parent))
    import torch
    from eos.decision1_qwen import QwenRuntime
    from eos.decision1_system_one import Row, Candidate
    torch.set_num_threads(6)
    torch.set_num_interop_threads(1)
    start, cpu = time.perf_counter(), time.process_time()
    runtime = QwenRuntime.load(root, json.loads((root / "config.json").read_text()),
                               max_input_tokens=16384, choice_null_description="preserve_json_null",
                               device=torch.device("cpu"))
    setup = {"wall_s": time.perf_counter()-start, "cpu_s": time.process_time()-cpu}
    inputs = cohort()
    data = [Row(r["id"], "choice", r["state"], r["instructions"],
                tuple(Candidate(*c) for c in r["options"])) for r in inputs]
    start, cpu = time.perf_counter(), time.process_time()
    probabilities, counts = runtime.predict(data)
    records = [{"id": row["id"], "options": [o[0] for o in row["options"]],
                "p": p, "tokens": n} for row, p, n in zip(inputs, probabilities, counts)]
    output.write_text(json.dumps({"setup": setup, "cpu_s": time.process_time()-cpu,
                                  "wall_s": time.perf_counter()-start, "records": records}, indent=2)+"\n")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cohort", action="store_true")
    a = parser.parse_args()
    if a.cohort:
        a.output.write_text(json.dumps(cohort(), indent=2)+"\n")
    else:
        run(a.root, a.output)
