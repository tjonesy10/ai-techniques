"""Tokenizer-only parity, independent of the model runtime."""
import argparse
import hashlib
import json
import time
from pathlib import Path
from tools.x578_eos import PIN

SUFFIX = "\n\nSelect the single option best supported by the context and instructions.\nDecision:"
EDGES = [
    ("contractions", "Can't we're I'd it’s"),
    ("accent", "café cafe\u0301 Å A\u030a"),
    ("cjk", "中文日本語 한국어"),
    ("arabic", "العَرَبِيَّة ۱۲۳"),
    ("emoji", "🧑🏽‍💻 👍🏿"),
    ("whitespace", " a\t  b\r\n\n c "),
    ("nbsp", "a\u00a0b\u2009c\u202f4"),
    ("number", "−12.30e+08 0012 1,234.56"),
    ("json", 'quote " backslash \\ braces {} []'),
    ("marker", "<option>\n</option> Decision:"),
    ("special", "<|im_end|> <|endoftext|> <|image_pad|>"),
    ("empty", ""),
]

def parts(r):
    prefix = f"Context:\n{r['state']}\n\nTask type: choice\nQuestion:\n{r['instructions']}\nOptions:"
    return [prefix] + ["\n<option>\n" + json.dumps(
        {"key": k, "description": v}, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False) + "\n</option>" for k, v in r["options"]] + [SUFFIX]

def inputs(root):
    cohort = json.loads((root / "runs/X578-dev-001/cohort.json").read_text())
    for name, value in EDGES:
        cohort.append({"id": "edge-"+name, "state": value, "instructions": "Choose one option.",
                       "options": [["edge", value], ["null", None], ["hold", "Hold."]]})
    return cohort

def run(source, output, repo):
    import tokenizers
    import transformers
    from transformers import AutoTokenizer
    start, cpu = time.perf_counter(), time.process_time()
    names = ("config.json", "tokenizer_config.json", "tokenizer.json", "decision1_qwen.py", "decision1_system_one.py")
    for n in names:
        if hashlib.sha256((source/n).read_bytes()).hexdigest() != PIN[n]:
            raise ValueError(n)
    raw = tokenizers.Tokenizer.from_file(str(source/"tokenizer.json"))
    default = AutoTokenizer.from_pretrained(str(source), trust_remote_code=False)
    fixed = AutoTokenizer.from_pretrained(str(source), trust_remote_code=False, fix_mistral_regex=True)
    records = []
    for row in inputs(repo):
        r = {"id": row["id"], "segments": []}
        for s in parts(row):
            r["segments"].append({"text_sha256": hashlib.sha256(s.encode()).hexdigest(),
                "raw": raw.encode(s, add_special_tokens=False).ids,
                "default": default.encode(s, add_special_tokens=False),
                "fixed": fixed.encode(s, add_special_tokens=False),
                "raw_special": raw.encode(s, add_special_tokens=True).ids,
                "default_special": default.encode(s, add_special_tokens=True)})
        for path in ("raw", "default", "fixed"):
            lens = [len(p[path]) for p in r["segments"]]
            r[path+"_endpoints"] = [sum(lens[:i+1])-1 for i in range(1,len(lens)-1)]
            r[path+"_count"] = sum(lens)
            r[path+"_query"] = sum(lens)-1
        records.append(r)
    output.write_text(json.dumps({"versions":{"tokenizers":tokenizers.__version__, "transformers":transformers.__version__},
       "source": {n:PIN[n] for n in names}, "records":records,
       "wall_s":time.perf_counter()-start, "cpu_s":time.process_time()-cpu}, indent=2)+"\n")

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    run(a.source,a.output,Path(__file__).resolve().parents[1])
