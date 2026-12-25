"""Fetch pinned public archive; physically separate labels from evaluator inputs."""
import io,json,hashlib,zipfile,sys,urllib.request
from pathlib import Path
REV="399030444e0ab0cc8b4e199870fb20b863846f34"
URL="https://codeload.github.com/fchollet/ARC-AGI/zip/"+REV
def main(root):
    root.mkdir(exist_ok=True)
    req=urllib.request.Request(URL,headers={"User-Agent":"AI-techniques-research/1.0"})
    with urllib.request.urlopen(req,timeout=40) as r:b=r.read(20_000_001)
    assert len(b)<=20_000_000
    rows=[];labels={};hashes={}
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        names=sorted(n for n in z.namelist() if "/data/evaluation/" in n and n.endswith(".json"))
        assert len(names)==400
        manifest=json.loads((Path(__file__).parent/"manifest.json").read_text())
        prior=json.loads((Path(__file__).parent.parent/"arc_programs"/"manifest.json").read_text())
        chosen=names[120:240]
        assert len(chosen)==120 and [n.split("/",1)[1] for n in chosen]==[t["path"] for t in manifest["tasks"]]
        assert not {t["path"] for t in manifest["tasks"]} & {t["path"] for t in prior["tasks"]}
        for n,expected in zip(chosen,manifest["tasks"]):
            assert z.getinfo(n).file_size<1_000_000
            raw=z.read(n)
            assert len(raw)==expected["bytes"] and hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()==expected["git_blob_sha"]
            t=json.loads(raw);i=Path(n).stem
            hashes[i]=hashlib.sha256(raw).hexdigest()
            rows.append({"id":i,"train":t["train"],"test":[p["input"] for p in t["test"]]})
            labels[i]=[p["output"] for p in t["test"]]
    for p,obj in (("inputs.json",rows),("labels.json",labels),("sources.json",{"url":URL,"revision":REV,"archive_sha256":hashlib.sha256(b).hexdigest(),"tasks":hashes})):
        (root/p).write_text(json.dumps(obj,separators=(",",":"))+"\n")
if __name__=="__main__":main(Path(sys.argv[1]))
