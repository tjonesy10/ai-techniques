"""Restricted chain compiler, source-only, with four chronological execution arms."""
import hashlib,json,re,sys,time,resource
from pathlib import Path
from x385_fact_projection import RULES,records

P={f.split('{s}')[0]+f.split('{s}')[1]:f for _,f in RULES}
# Named relation -> exact fact templates. Source forms identified only in dev row 0.
REL=dict(zip("sport fame origin education author language headgov performer position citizenship continent religion developer ceo chair founder director death capital music headquarters foundedcity headstate spouse speaks job employer producer creator work child".split(),[f for _,f in RULES]))
REL.update(birth="{s} was born in the city of ",written="{s} was written in the language of ",pm="The Prime Minister of {s} is ",broadcaster="The origianl broadcaster of {s} is ")
PAT=[(k,re.compile(re.escape(v).replace(r"\{s\}",r"(.+?)")+r"(.+)\.$")) for k,v in REL.items()]
# The query must match a named chain; ambiguous cue matches abstain. These are
# intentionally narrow semantic families developed on the smallest source row.
CUES={
"capital":r"capital",
"citizenship":r"citizen|citizenship|country (?:to which|that .* belongs)",
"origin":r"origin|birthplace of the sport|first developed|first came from|developed|hails from|gave rise|comes? from|come into existence|first established",
"sport":r"\bsport\b|sports competition",
"position":r"position|specialty|specializes",
"spouse":r"spouse|partner",
"author":r"author",
"performer":r"performer",
"developer":r"developer",
"ceo":r"CEO|chief executive officer",
"chair":r"chairperson",
"founder":r"founder|founded|founding",
"director":r"director|manager",
"death":r"death|pass away|last breath|breathe (?:his|her|their) last|took .* last breath",
"continent":r"continent",
"education":r"education|educated|educational institution",
"headquarters":r"headquarters",
"religion":r"religion|religious affiliation|faith",
"speaks":r"speak|spoken|sign",
"job":r"job title|professional role",
"employer":r"employ|works for|worked|part of",
"work":r"location of work|work location|work hours",
"fame":r"significant creation|notable work",
"creator":r"creator|created",
"written":r"written|language of the work",
"music":r"genre|kind of music|musical genre",
"language":r"official language|officially|official documents",
"birth":r"place of birth|birthplace",
"headstate":r"head of state|chief of state",
"headgov":r"head of government|chief executive of the country",
"producer":r"manufacturer|producer",
"pm":r"Prime Minister",
"child":r"child category",
}
# Exact cue sets (not inferred by source answers). Extra overlapping cues may
# occur; a larger matching chain dominates shorter subsets; equal ties abstain.
CHAINS=[
("author","spouse","citizenship"),("spouse","death"),("sport","origin"),
("sport","origin","capital"),("position","sport"),("spouse","education"),
("ceo","citizenship"),("birth","continent"),("citizenship","continent"),
("religion","founder","work"),("founder","religion"),("citizenship","headstate"),
("spouse","religion"),("citizenship","capital"),("chair","job"),
("performer","director","origin","capital"),("creator","fame","written"),
("developer","ceo","citizenship","capital"),("developer","ceo"),
("employer","chair"),("performer","education","headquarters"),
("sport","origin","headgov"),("sport","origin","continent"),
("creator","fame"),("performer","citizenship"),("performer","speaks"),
("music","origin"),("employer","founder"),("death","language"),
("author","birth"),("author","death"),("founder","speaks"),
("headgov","spouse","death"),("religion","foundedcity"),
("spouse","music","origin"),("director","citizenship","capital"),
("employer","foundedcity"),("origin","continent"),
("spouse","sport","origin","capital"),("origin","capital"),
("performer","death"),("founder","death"),("author","citizenship"),
("employer","director"),("fame","written"),("author","education"),
("spouse","education","headquarters"),("producer","origin","headgov"),
("performer","spouse","religion"),("pm","work"),
("employer","headquarters"),("producer","founder","citizenship","capital"),
("director","citizenship","language"),("author","speaks"),
("producer","headquarters","language"),("performer","spouse","citizenship","capital"),
("religion","founder"),("creator","death"),("performer","music"),
("origin","language"),("origin",),("citizenship",),("sport",),
]
EXTRA={"foundedcity":r"come into existence|first established"}
CUES.update(EXTRA)
def compile_query(q,entities):
    # Search contiguous spans in original case; strip quotes but keep punctuation within entity.
    spans=re.findall(r"\S+",q)
    candidates=set()
    for i in range(len(spans)):
        for j in range(i+1,min(len(spans),i+12)+1):
            s=" ".join(spans[i:j]).strip('\"“”‘’?!,;:').strip("'")
            if s in entities: candidates.add(s)
    if not candidates:return None
    longest=max(map(len,candidates)); anchors=[s for s in candidates if len(s)==longest]
    if len(anchors)!=1:return None
    anchor=anchors[0]; text=q.replace(anchor,"@")
    matches={k for k,v in CUES.items() if re.search(v,text,re.I)}
    # Birthplace of a sport means creation, not person birth.
    if "sport" in matches and "origin" in matches:matches.discard("birth")
    options=[c for c in CHAINS if set(c)<=matches]
    if not options:return None
    m=max(map(len,options)); best=[c for c in options if len(c)==m]
    if len(best)!=1:return None
    return anchor,best[0]
def parse(rows):
    parsed=[]; entities=set()
    for no,text in rows:
        for k,p in PAT:
            if m:=p.fullmatch(text):
                parsed.append((no,k,m[1],m[2],text));entities.add(m[1]);break
    return parsed,entities
def build(rows):return {(k,s):(n,k,s,a,t) for n,k,s,a,t in rows}
def traverse(program,lookup):
    if not program:return None
    subject,chain=program; hops=[]
    for k in chain:
        row=lookup(k,subject)
        if row is None:return None
        n,_,_,a,t=row;hops.append({"id":n,"relation":k,"subject":subject,"fact":t,"answer":a});subject=a
    obj={"hops":hops,"answer":subject}
    return obj if len(json.dumps(obj,ensure_ascii=False,separators=(",",":")).encode())<=2048 else None
def main(path,out,dev=False):
    import pyarrow.parquet as pq
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()=="24d5c3f09ce0ce15625cb9f8a98f44f0d864ca6c94d7b4ad04eb697ca3a5ff45"
    t=pq.read_table(path); seen=set() if dev else set(t.slice(0,1).to_pylist()[0]["questions"])
    arms=("first","reverse","memo","projection"); timers=dict.fromkeys(arms,0.); result=[]; excluded=[];setup={}
    for i in ((0,) if dev else (1,2,3)):
        r=t.slice(i,1).to_pylist()[0];start=time.process_time(); rows,entities=parse(records(r["context"]));common=time.process_time()-start
        start=time.process_time(); idx=build(rows); index_cpu=time.process_time()-start;timers["projection"]+=index_cpu
        memo={}; setup[i]={"parsed":len(rows),"keys":len(idx),"common_cpu":common,"index_cpu":index_cpu}
        def scan(k,s,rev):return next((r for r in (reversed(rows) if rev else rows) if r[1]==k and r[2]==s),None)
        def cached(k,s):
            if (k,s) not in memo:memo[k,s]=scan(k,s,True)
            return memo[k,s]
        for j,q in enumerate(r["questions"]):
            if q in seen:excluded.append([i,j]);continue
            for a,lookup in zip(arms,(lambda k,s:scan(k,s,False),lambda k,s:scan(k,s,True),cached,lambda k,s:idx.get((k,s)))):
                start=time.process_time();program=compile_query(q,entities);obj=traverse(program,lookup);timers[a]+=time.process_time()-start
                result.append({"row":i,"query":j,"arm":a,"program":program,"packet":obj})
        seen.update(r["questions"]);setup[i]["memo_keys"]=len(memo)
    Path(out).write_text(json.dumps(dict(receipts=result,cpu=timers,setup=setup,excluded=excluded,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),ensure_ascii=False))
if __name__=="__main__":main(*sys.argv[1:3],dev="--dev" in sys.argv)
