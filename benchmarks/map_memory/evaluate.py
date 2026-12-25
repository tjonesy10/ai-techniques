import hashlib, io, json, time, urllib.request, zipfile, sys
from pathlib import Path
from runtime.map_memory import Map
NAMES=("maze-128-128-1","random-64-64-20")
BASE="https://movingai.com/benchmarks/mapf/"
def fetch(name,root):
    def get(suffix,member):
        url=BASE+name+suffix
        req=urllib.request.Request(url,headers={"User-Agent":"AI-techniques-research/1.0"})
        with urllib.request.urlopen(req,timeout=20) as r: raw=r.read(5_000_001)
        if len(raw)>5_000_000:raise ValueError("archive too large")
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            found=[n for n in z.namelist() if Path(n).name==member]
            if len(found)!=1 or z.getinfo(found[0]).file_size>5_000_000:raise ValueError("member")
            src=z.read(found[0])
        (root/member).write_bytes(src)
        return {"url":url,"member":member,"sha256":hashlib.sha256(src).hexdigest(),"archive_sha256":hashlib.sha256(raw).hexdigest()}
    return [get(".map.zip",name+".map"),get(".map-scen-random.zip",name+"-random-1.scen")]
def load(name,root):
    raw=(root/(name+".map")).read_text().splitlines()
    h,w=int(raw[1].split()[1]),int(raw[2].split()[1]);lines=raw[4:]
    assert len(lines)==h and all(len(l)==w for l in lines)
    sc=(root/(name+"-random-1.scen")).read_text().splitlines();assert sc[0].startswith("version") and len(sc)>=129
    pairs=[]
    for row in sc[1:129]:
        _,m,ww,hh,x,y,u,v,_=row.split()
        assert Path(m).name==name+".map" and (int(ww),int(hh))==(w,h)
        pairs.append((int(y)*w+int(x),int(v)*w+int(u)))
    return lines,pairs
def main(root):
    results=[]
    for name in NAMES:
        sources=fetch(name,root);lines,pairs=load(name,root)
        g=Map(lines)
        t0=time.perf_counter();nodes,tables,setup=g.landmarks();setup_time=time.perf_counter()-t0
        r={"name":name,"sources":sources,"landmarks":nodes,"setup":setup,"setup_seconds":setup_time,"distance_entries":sum(len(t) for t in tables),"serialized_bytes":sum(len(t)*t.itemsize for t in tables),"rows":[]}
        for i,(s,e) in enumerate(pairs):
            row={"i":i,"start":s,"goal":e}
            for policy,ts in (("manhattan",()),("landmark",tables)):
                t0=time.perf_counter();p,c=g.astar(s,e,ts);dt=time.perf_counter()-t0
                row[policy]={"path":p,"expansions":c,"seconds":dt}
            r["rows"].append(row)
        results.append(r)
    return results
if __name__=="__main__":
    root=Path(sys.argv[1]);root.mkdir(exist_ok=True)
    print(json.dumps(main(root),separators=(",",":")))
