"""Source-only candidate construction and matched raw/indexed model generation."""
import argparse, hashlib, json, re, subprocess, time, resource
from pathlib import Path
from tools.x271_model_probe import STATES

SOURCE="7a01fbc990bca96ab14f10ec53fad60c50da53699c2bdfacddb87d2511bc25d4"
FIELDS=("email","phone","amount","date","id","postal")
PATTERNS={
    "email":r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}",
    "phone":r"(?<![\w\d])(?:\+\d{1,3} |\(\d{2,4}\) |0\d{1,4} |\d{3}-)\d[\d -]{5,15}\d(?!\d)",
    "amount":r"(?:A?\$|£|€)\s*\d[\d,. ]*\d|\d[\d,. ]*\d\s*(?:EUR|€|USD|GBP|CAD|AUD)",
    "date":r"\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}|(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4})\b",
    "id":r"\b[A-Z]{2,}[A-Z0-9]*-\d+(?:-\d+)*\b",
}
POSTALS={"US":r"\b\d{5}(?:-\d{4})?\b","CA":r"\b[A-Z]\d[A-Z] \d[A-Z]\d\b","GB":r"\b[A-Z]{1,2}\d[A-Z\d]? \d[A-Z]{2}\b","DE":r"\b\d{5}\b","FR":r"\b\d{5}\b","AU":r"\b\d{4}\b","NL":r"\b\d{4} [A-Z]{2}\b"}
PREFERRED={"email":r"\b(?:from|contact|email|e-mail|courriel)\b","phone":r"\b(?:direct|contact|phone|tel|téléphone)\b","amount":r"\b(?:total due|total|amount|montant|gesamtbetrag|gesamt|summe)\b","date":r"\b(?:invoice date|date|datum)\b","id":r"\b(?:invoice|order|receipt|reference|bestellung|référence|po number)\b","postal":r"\b(?:address|adresse|ship to|deliver to|bill to)\b"}
SECONDARY={"email":r"\b(?:reply-to|support|unsubscribe|enquiries|abuse)\b","phone":r"\b(?:office|switchboard|accounts|fax)\b","amount":r"\b(?:subtotal|tax|vat|discount|unit price)\b","date":r"\b(?:due|delivery|birth|order)\b","id":r"^region:","postal":r"\b(?:date|datum|invoice|total|amount|phone|tel|receipt|order|reference|bestellung|référence)\b"}
RULES="Pick primary contact, direct phone, main total instead of tax/subtotal, document date instead of due/delivery date, document ID and postal code. Preserve literal punctuation and spaces. Missing values are null or index 0. No guessing."
def rows(path):
    b=path.read_bytes(); assert hashlib.sha256(b).hexdigest()==SOURCE
    for r in map(json.loads,b.splitlines()):
        x=json.loads(r["input"]); assert tuple(x["FIELDS"])==FIELDS
        yield r["id"], x["TEXT"]
def candidates(text):
    region=(re.search(r"^REGION: ([A-Z]{2})$",text,re.M) or ["","US"])[1]
    out={k:[] for k in FIELDS}
    offset=0
    for line in text.splitlines(keepends=True):
        for key in FIELDS:
            pattern=POSTALS.get(region,r"\b\d{4,6}\b") if key=="postal" else PATTERNS[key]
            for m in re.finditer(pattern,line):
                prefix=line[:m.start()]
                grade=2*bool(re.search(PREFERRED[key],prefix,re.I))-3*bool(re.search(SECONDARY[key],prefix,re.I))
                # Postal codes in recognized date/ID/currency/phone spans aren't candidates.
                if key=="postal" and any(a.start()<=m.start() and m.end()<=a.end() for t in ("date","id","amount","phone") for a in re.finditer(PATTERNS[t],line)):continue
                out[key].append({"value":m[0],"start":offset+m.start(),"end":offset+m.end(),"grade":grade,"line":line.strip()})
        offset+=len(line)
    for key in FIELDS:
        out[key].sort(key=lambda x:(-x["grade"],x["start"]))
    return region,out
def grammar(cands,arm):
    def literal(s):return json.dumps(s,ensure_ascii=True)
    body=[literal("{"),"ws"]
    for i,k in enumerate(FIELDS):
        if i:body+=[literal(","),"ws"]
        body += [literal(json.dumps(k)), "ws", literal(":"),"ws", k]
    body += ["ws", literal("}")]
    rules=["root ::= "+" ".join(body),r'ws ::= [ \t\n\r]*']
    if arm=="raw":
        rules += [k+' ::= string | "null"' for k in FIELDS]
        rules += [r'string ::= "\"" char* "\""',r'char ::= [^"\\\x00-\x1f] | "\\" (["\\/bfnrt] | "u" [0-9a-fA-F] [0-9a-fA-F] [0-9a-fA-F] [0-9a-fA-F])']
    else:
        rules += [k+" ::= "+" | ".join(literal(str(i)) for i in range(len(cands[k])+1)) for k in FIELDS]
    return "\n".join(rules)+"\n"
def make_prompt(text,cands,arm):
    if arm=="raw":
        return RULES+"\nReturn a JSON object with keys "+", ".join(FIELDS)+", raw string or null.\nTEXT:\n"+text+"\nJSON:"
    listing="\n".join(k+": "+("; ".join(str(i+1)+"="+x["value"]+" ["+x["line"]+"]" for i,x in enumerate(cands[k])) or "(none)") for k in FIELDS)
    return RULES+"\nReturn one JSON object with keys "+", ".join(FIELDS)+". Pick numbered candidate per field, 0 if missing.\nTEXT:\n"+text+"\nCandidates:\n"+listing+"\nJSON:"
def main():
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("workspace",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
    family,name,rev,sha,loops=STATES["dory1"];rt=a.workspace/family/"llama.cpp";weights=a.workspace/family/name;lib=rt/"build/bin"
    assert subprocess.check_output(["git","-C",str(rt),"rev-parse","HEAD"],text=True).strip()==rev
    with weights.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==sha
    a.out.mkdir(parents=True,exist_ok=True);exe=a.out/"probe"
    start=time.perf_counter()
    subprocess.run(["g++","-O2","-std=c++17","-I",str(rt/"include"),"-I",str(rt/"ggml/include"),str(Path(__file__).with_name("x431_grammar_probe.cpp")),"-L",str(lib),"-Wl,-rpath,"+str(lib),"-lllama","-lggml","-lggml-base","-pthread","-o",str(exe)],check=True)
    parse_start=time.process_time()
    with (a.out/"inputs.tsv").open("w") as f:
        for i,(key,t) in enumerate(rows(a.source)):
            _,c=candidates(t)
            for arm in (("raw","index") if i%2==0 else ("index","raw")):
                vals=[key+"-"+arm,make_prompt(t,c,arm).encode().hex(),grammar(c,arm).encode().hex()]
                f.write("\t".join(vals)+"\n")
    source_cpu=time.process_time()-parse_start
    with (a.out/"inputs.tsv").open() as i,(a.out/"model.tsv").open("w") as o,(a.out/"model.log").open("w") as l:
        try: status=subprocess.run([str(exe),str(weights),str(loops)],stdin=i,stdout=o,stderr=l,timeout=1000).returncode
        except subprocess.TimeoutExpired:status=124
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    receipt=dict(exit=status,wall_s=time.perf_counter()-start,child_cpu_s=r.ru_utime+r.ru_stime,child_peak_rss_kib=r.ru_maxrss,source_cpu_s=source_cpu)
    (a.out/"receipt.json").write_text(json.dumps(receipt)+"\n");print(receipt);raise SystemExit(status)
if __name__=="__main__":main()
