"""FactConsolidation typed current-state evidence closure. No reference labels in extraction or ranking."""
from __future__ import annotations
import argparse,collections,hashlib,json,math,re,time,unicodedata
from pathlib import Path
import pyarrow.parquet as pq
PIN="7ea066982b140a19337e17e60d45d4076e042faf"
SHA="24d5c3f09ce0ce15625cb9f8a98f44f0d864ca6c94d7b4ad04eb697ca3a5ff45"
PTR="a9af91839926e5e53984fcab1f00232b6117299b"
PREFIX=(
 ("author","The author of "," is "),("director","The director of "," is "),("ceo","The chief executive officer of "," is "),
 ("chair","The chairperson of "," is "),("university","The univeristy where "," was educated is "),
 ("university","The university where "," was educated is "),("capital","The capital of "," is "),
 ("headquarters","The headquarters of "," is located in the city of "),("head_state","The name of the current head of state in "," is "),
 ("head_government","The name of the current head of the "," government is "),("official_language","The official language of "," is "),
 ("broadcaster","The origianl broadcaster of "," is "),("broadcaster","The original broadcaster of "," is "),
 ("producer","The company that produced "," is "),("music","The type of music that "," plays is "),
 ("prime_minister","The Prime Minister of "," is "),
)
INFIX=(
 ("birth"," was born in the city of "),("death"," died in the city of "),("work"," worked in the city of "),
 ("position"," plays the position of "),("sport"," is associated with the sport of "),("continent"," is located in the continent of "),
 ("citizenship"," is a citizen of "),("religion"," is affiliated with the religion of "),("spouse"," is married to "),
 ("founded_city"," was founded in the city of "),("founder"," was founded by "),("creator"," was created by "),
 ("developer"," was developed by "),("performer"," was performed by "),("language"," speaks the language of "),
 ("famous"," is famous for "),("employer"," is employed by "),
 ("origin"," was created in the country of "),("child","'s child is "),("occupation"," works in the field of "),("written_language"," was written in the language of "),
)
def sha(x):return hashlib.sha256(x.encode() if isinstance(x,str) else x).hexdigest()
def norm(s):return " ".join(unicodedata.normalize("NFKC",s).casefold().split())
def parse(line):
    match=re.fullmatch(r"(\d+)\. (.+)\.",line)
    if not match:return None
    pos,s=match.groups();out=[]
    for rel,prefix,sep in PREFIX:
        if s.startswith(prefix) and s[len(prefix):].count(sep)==1:
            a,b=s[len(prefix):].split(sep);out.append((rel,a,b))
    for rel,sep in INFIX:
        if s.count(sep)==1:
            a,b=s.split(sep);out.append((rel,a,b))
    parsed=[(r,norm(a),norm(b)) for r,a,b in out if a and b]
    if len(set(parsed))!=1:return None
    r,a,b=parsed[0];return int(pos),a,r,b
def load(path,labels=False):
    raw=(path/"conflict.parquet").read_bytes();p=(path/"lfs-pointer.txt").read_bytes()
    assert len(raw)==1491588 and sha(raw)==SHA and hashlib.sha1(f"blob {len(p)}\0".encode()+p).hexdigest()==PTR
    assert f"oid sha256:{SHA}" in p.decode()
    cols=["context","questions","metadata"]+(["answers"] if labels else [])
    d=pq.read_table(path/"conflict.parquet",columns=cols).to_pylist()
    assert len(d)==8 and all(len(r["questions"])==100 for r in d)
    return d

def tokens(s):return tuple(re.findall(r"\w+(?:['’\-]\w+)*",norm(s),flags=re.UNICODE))
def js(x):return json.dumps(x,sort_keys=True,indent=2)+"\n"
ARMS=("current","refresh","stale","lexical")
class Graph:
    def __init__(self,context):
        lines=context.splitlines();assert lines[0]=="Here is a list of facts:"
        self.lines={};self.edges={};self.latest={};self.oldest={};self.total=0
        for line in lines[1:]:
            if not line:continue
            self.total+=1
            m=re.match(r"(\d+)\. ",line);assert m
            pos=int(m.group(1));assert pos not in self.lines
            self.lines[pos]=line
            edge=parse(line)
            if edge is None:continue
            p,a,r,b=edge;assert p==pos
            self.edges[p]=(a,r,b)
            key=(a,r);self.oldest.setdefault(key,p);self.latest[key]=p
        assert list(self.lines)==list(range(self.total))
        self.old_adj=self.adj(self.oldest);self.cur_adj=self.adj(self.latest)
        self.subjects=collections.defaultdict(set)
        for a,_ in self.latest:
            term=tokens(a)
            if term:self.subjects[term].add(a)
        self.posting=collections.defaultdict(list);self.length={}
        for i in self.latest.values():
            v=collections.Counter(tokens(self.lines[i]));self.length[i]=sum(v.values())
            for w,c in v.items():self.posting[w].append((i,c))
        self.avg=sum(self.length.values())/max(1,len(self.length))
    def adj(self,keys):
        d=collections.defaultdict(list)
        for (a,r),i in keys.items():d[a].append(i)
        return d
    def anchors(self,query):
        q=tokens(query);spans=[]
        for i in range(len(q)):
            for j in range(i+1,len(q)+1):
                if q[i:j] in self.subjects:spans.append((i,j,self.subjects[q[i:j]]))
        return sorted({a for i,j,vals in spans if not any(k<=i and j<=l and (k,l)!=(i,j) for k,l,_ in spans) for a in vals})
    def closure(self,anchors,adj):
        visited=set();front=collections.deque((a,0) for a in anchors);result=set()
        while front:
            a,depth=front.popleft()
            if a in visited or depth>=5:continue
            visited.add(a)
            for i in adj.get(a,()):
                result.add(i);front.append((self.edges[i][2],depth+1))
        return result
    def lexical(self,query,k):
        n=len(self.latest);scores=collections.defaultdict(float)
        for term in sorted(set(tokens(query))):
            post=self.posting.get(term,());df=len(post)
            if not df:continue
            idf=math.log1p((n-df+.5)/(df+.5))
            for i,c in post:scores[i]+=idf*(c*2.2)/(c+1.2*(.25+.75*self.length[i]/self.avg))
        return set(sorted(self.latest.values(),key=lambda i:(-scores.get(i,0.),-i))[:k])
    def cap(self,positions):
        saved=[];size=0
        for i in sorted(positions,reverse=True):
            n=len(self.lines[i].encode())+1
            if size+n>60000:break
            saved.append(i);size+=n
        return sorted(saved),size
    def compile(self,query):
        a=self.anchors(query);cur=self.closure(a,self.cur_adj);stale=self.closure(a,self.old_adj)
        refresh={self.latest[self.edges[i][:2]] for i in stale}
        sets=dict(current=cur,refresh=refresh,stale=stale,lexical=self.lexical(query,len(cur)))
        packets={}
        for name,v in sets.items():
            selected,n=self.cap(v)
            packets[name]=dict(positions=selected,digests=[sha(self.lines[i]) for i in selected],records=len(selected),bytes=n,
                               truncated=len(selected)<len(v),stale=sum(self.latest[self.edges[i][:2]]!=i and self.edges[self.latest[self.edges[i][:2]]][2]!=self.edges[i][2] for i in selected))
        return dict(anchors=[sha(x) for x in a],key_changed={self.edges[i][:2] for i in cur}!={self.edges[i][:2] for i in stale},packets=packets)

def prepare(path,out):
    t=time.process_time();data=load(path);loadcpu=time.process_time()-t
    graphs={};manifest=[];timing={};prep={};rows=[]
    for d in data:
        src=d["metadata"]["source"];length=src.split("_")[-1]
        if length=="6k":continue
        h=sha(d["context"])
        if h not in graphs:
            t=time.process_time();g=Graph(d["context"]);timing[h]=time.process_time()-t;graphs[h]=g
            prep[length]=dict(context_sha256=h,lines=g.total,parsed=len(g.edges),current=len(g.latest),oldest=len(g.oldest),conflicting=sum(g.edges[g.latest[k]][2]!=g.edges[g.oldest[k]][2] for k in g.latest))
        else:g=graphs[h]
        t=time.process_time()
        for ix,q in enumerate(d["questions"]):
            res=g.compile(q);uid=sha(src+":"+str(ix))
            rows.append(dict(id=uid,source=src,index=ix,context_sha256=h,question_sha256=sha(q),**res))
        manifest.append(dict(source=src,count=len(d["questions"]),context_sha256=h,query_cpu_s=time.process_time()-t))
    assert len(graphs)==3 and len(rows)==600 and len({r["id"] for r in rows})==600
    out.mkdir(parents=True,exist_ok=False)
    (out/"evidence.jsonl").write_text("".join(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n" for x in rows))
    (out/"manifest.json").write_text(js(dict(contexts=prep,queries=manifest,load_cpu_s=loadcpu,graph_cpu_s=timing,evidence_sha256=sha((out/"evidence.jsonl").read_bytes()))))

def score(path,out):
    start=time.process_time();mf=json.loads((out/"manifest.json").read_text());raw=(out/"evidence.jsonl").read_bytes();assert sha(raw)==mf["evidence_sha256"]
    rows=[json.loads(x) for x in raw.splitlines()]
    data=load(path,labels=True);graphs={};lookup={}
    for d in data:
        src=d["metadata"]["source"]
        if src.endswith("_6k"):continue
        h=sha(d["context"])
        if h not in graphs:graphs[h]=Graph(d["context"])
        lookup[src]=d
    report=dict(contexts=mf["contexts"],sets={},gates={});scored=[]
    for row in rows:
        src=row["source"];i=row["index"];d=lookup[src];g=graphs[row["context_sha256"]]
        assert sha(d["questions"][i])==row["question_sha256"]
        aliases={norm(a) for a in d["answers"][i] if isinstance(a,str) and a.strip()}
        curvalues={g.edges[i][2] for i in g.latest.values()};oldvalues={g.edges[i][2] for i in g.oldest.values()}
        hit={}
        for arm,z in row["packets"].items():
            hit[arm]=any(g.edges[i][2] in aliases for i in z["positions"])
        r=dict(id=row["id"],source=src,index=i,reference_alias_digests=sorted(sha(x) for x in aliases),
               anchored=bool(row["anchors"]),key_changed=row["key_changed"],current_ceiling=bool(aliases&curvalues),
               old_only=not bool(aliases&curvalues) and bool(aliases&oldvalues),hit=hit,
               packets={a:{k:z[k] for k in ("records","bytes","truncated","stale")} for a,z in row["packets"].items()})
        scored.append(r)
    for src in sorted(lookup):
        z=[r for r in scored if r["source"]==src];report["sets"][src]=summarize(z)
    for hop in ("sh","mh"):
        z=[r for r in scored if "_"+hop+"_" in r["source"]];report[hop]=summarize(z)
    c=report["mh"]["arms"]["current"]["hit"];a=report["mh"]["arms"]
    report["gates"]=dict(parse=all(v["parsed"]>=.95*v["lines"] for v in mf["contexts"].values()),
        anchors=sum(r["anchored"] for r in scored)>=480,mh_refresh=c-a["refresh"]["hit"]>=45,
        mh_lexical=c-a["lexical"]["hit"]>=30,sh=report["sh"]["arms"]["current"]["hit"]>=270,
        no_stale=all(r["packets"]["current"]["stale"]==0 for r in scored))
    report["score_cpu_s"]=time.process_time()-start
    (out/"scored.jsonl").write_text("".join(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n" for x in scored))
    (out/"report.json").write_text(js(report));return report

def summarize(z):
    arms={}
    for a in ARMS:
        arms[a]=dict(hit=sum(r["hit"][a] for r in z),records=sum(r["packets"][a]["records"] for r in z),
                     bytes=sum(r["packets"][a]["bytes"] for r in z),truncated=sum(r["packets"][a]["truncated"] for r in z),
                     stale=sum(r["packets"][a]["stale"] for r in z),gain=sum(r["hit"]["current"] and not r["hit"][a] for r in z),
                     loss=sum(not r["hit"]["current"] and r["hit"][a] for r in z))
    return dict(n=len(z),anchored=sum(r["anchored"] for r in z),key_changed=sum(r["key_changed"] for r in z),
                current_ceiling=sum(r["current_ceiling"] for r in z),old_only=sum(r["old_only"] for r in z),arms=arms)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--prepare",action="store_true");a=p.parse_args()
    if a.prepare:prepare(a.source,a.output)
    else:print(js(score(a.source,a.output)))
