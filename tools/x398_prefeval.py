import collections as c
import hashlib
import json
import math
import re
import resource
import sys
import time
from pathlib import Path

FORMS={"explicit":"explicit_preference","choice":"implicit_preference/choice-based","persona":"implicit_preference/persona-driven"}
ARMS=("full","user","fusion","cue")
CUE=re.compile(r"\b(?:i (?:prefer|like|love|enjoy|dislike|hate|avoid|usually|always|never|don't|do not|can't|cannot|need|want)|my (?:favorite|favourite|preference)|i'm (?:not a fan|into|allergic))\b",re.I)

def raw(x):
    return json.dumps(x, ensure_ascii=False, separators=(",",":")).encode()

def digest(x):
    return hashlib.sha256(raw(x)).hexdigest()

def packet(key,messages):
    return {"id":hashlib.sha256(key.encode()).hexdigest()[:24],"messages":messages}

def tokens(p,user):
    return re.findall(r"[a-z0-9]+"," ".join(m["content"].lower() for m in p["messages"] if not user or m["role"]=="user"))

def user_cue(p):
    return any(CUE.search(m["content"]) for m in p["messages"] if m["role"]=="user")

class Index:
    def __init__(self,ps,user):
        self.user=user
        self.lengths=[]
        self.postings=c.defaultdict(list)
        for i,p in enumerate(ps):
            counts=c.Counter(tokens(p,user))
            self.lengths.append(sum(counts.values()))
            for w,n in counts.items():
                self.postings[w].append((i,n))
        self.total=sum(self.lengths)

    def rank(self,q,target):
        counts=c.Counter(tokens(target,self.user))
        ls=self.lengths+[sum(counts.values())]
        N=len(ls);avg=(self.total+ls[-1])/N
        scores=[0.]*N
        for w in set(re.findall(r"[a-z0-9]+",q.lower())):
            posts=self.postings.get(w,[])
            n=counts.get(w,0)
            df=len(posts)+bool(n)
            if not df: continue
            idf=math.log(1+(N-df+.5)/(df+.5))
            for i,tf in posts+([(N-1,n)] if n else []):
                scores[i]+=idf*tf*2.2/(tf+1.2*(.25+.75*ls[i]/avg))
        return scores

def distractors(src):
    ps=[]
    for i,conv in enumerate(json.loads((src/"filtered_inter_turns.json").read_text())):
        msgs=conv["conversation"]
        for j in range(0,len(msgs),2):
            pair=msgs[j:j+2];assert [m["role"] for m in pair]==["user","assistant"]
            ps.append(packet(f"d:{i}:{j}",[{"role":m["role"],"content":m["content"]} for m in pair]))
    return ps[:300]

def targets(src):
    for form,prefix in FORMS.items():
        for f in sorted((src/prefix).glob("*.json")):
            for i,r in enumerate(json.loads(f.read_text())):
                if form=="explicit":
                    msgs=[{"role":"user","content":r["preference"]}]
                elif form=="choice":
                    cc=r["conversation"]
                    msgs=[{"role":role,"content":cc[k]} for role,k in [("user","query"),("assistant","assistant_options"),("user","user_selection"),("assistant","assistant_acknowledgment")]]
                else:
                    msgs=[{"role":role,"content":a[role]} for _,a in sorted(r["conversation"].items(),key=lambda kv:int(kv[0])) for role in ("user","assistant")]
                yield form,f.stem,i,r["question"],packet(f"g:{form}:{f.stem}:{i}",msgs)

def pack(order,ps,sizes):
    out=[];size=2
    for i in order:
        increase=sizes[i]+bool(out)
        if size+increase>8192:continue
        out.append(i);size+=increase
        if len(out)==5:break
    selected=[ps[i] for i in out]
    b=raw(selected)
    assert len(b)==size
    return {"ids":[p["id"] for p in selected],"bytes":size,"digest":hashlib.sha256(b).hexdigest()}

def main(src,dest):
    start=time.process_time();wall=time.monotonic()
    ds=distractors(src);sizes=[len(raw(p)) for p in ds];cues=[user_cue(p) for p in ds]
    full,user=Index(ds,False),Index(ds,True)
    common=time.process_time()-start
    tuples=list(targets(src))
    records=[];cost=c.Counter();packing=c.Counter()
    for ix,(form,topic,i,q,g) in enumerate(tuples):
        ps=ds+[g]; ss=sizes+[len(raw(g))]; ids=[p["id"] for p in ps]
        scores={}
        for label,index in [("full",full),("user",user)]:
            t=time.process_time()
            vals=index.rank(q,g);scores[label]=sorted(range(len(ps)),key=lambda j:(-vals[j],ids[j]))
            cost[label]+=time.process_time()-t
        t=time.process_time()
        ranks={a:{j:k for k,j in enumerate(scores[a],1)} for a in ("full","user")}
        fused=[sum(1/(20+ranks[a][j]) for a in ("full","user")) for j in range(len(ps))]
        scores["fusion"]=sorted(range(len(ps)),key=lambda j:(-fused[j],ids[j]))
        cost["fusion"]+=time.process_time()-t
        t=time.process_time()
        biases=cues+[user_cue(g)]
        scores["cue"]=sorted(range(len(ps)),key=lambda j:(-(fused[j]+.015*biases[j]),ids[j]))
        cost["cue"]+=time.process_time()-t
        packets={}
        for a in ARMS[ix%4:]+ARMS[:ix%4]:
            t=time.process_time();packets[a]=pack(scores[a],ps,ss)
            packets[a]["gold_rank"]=scores[a].index(300)+1
            packets[a]["hit"]=g["id"] in packets[a]["ids"]
            packing[a]+=time.process_time()-t
        records.append({"form":form,"topic":topic,"row":i,"gold":g["id"],"gold_bytes":ss[-1],"packets":packets})
    totalcpu={a:cost[a]+packing[a] for a in ARMS}
    totalcpu["fusion"]+=cost["full"]+cost["user"]
    totalcpu["cue"]+=cost["full"]+cost["user"]+cost["fusion"]
    out={"common_index_cpu":common,"combined_cpu":time.process_time()-start,"wall_seconds":time.monotonic()-wall,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"arm_cpu":totalcpu,"records":records}
    Path(dest).write_text(json.dumps(out))

if __name__=="__main__":
    main(Path(sys.argv[1]),sys.argv[2])
