"""Trusted local adapter for independently audited repair drafts. No install API."""
import argparse,base64,hashlib,json,zlib
from contextlib import closing
from pathlib import Path
from runtime import evidence_archive as archive,evidence_workbench as workbench

def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def bundle(assets):
    manifest=(assets/"manifest.json").read_bytes()
    files={"manifest.json":base64.b64encode(manifest).decode()}
    raw=len(manifest)
    for r in json.loads(manifest):
        for suffix,digest in ((".json","api_sha256"),(".metadata","metadata_sha256")):
            n=r["name"]+"-"+r["version"]+suffix;b=(assets/n).read_bytes()
            if sha(b)!=r[digest]:raise ValueError("source mismatch")
            files[n]=base64.b64encode(b).decode();raw+=len(b)
    return zlib.compress(canonical(files),9),raw

class VerifiedPlans:
    def __init__(self,receipt,summary,source_bundle):
        raw=receipt.read_bytes();s=json.loads(summary.read_bytes())
        if sha(raw)!=s["receipt_sha256"] or not all(s["gates"].values()) or s["stats"]["proof"]["exact"]!=1728:
            raise ValueError("not pinned independently checked receipt")
        decoder=zlib.decompressobj()
        files=json.loads(decoder.decompress(source_bundle,4_000_000))
        if not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
            raise ValueError("invalid source bundle encoding")
        mbytes=base64.b64decode(files["manifest.json"],validate=True)
        if sha(mbytes)!=s["source_manifest_sha256"]:
            raise ValueError("source bundle differs from audit")
        expected={"manifest.json"}
        for item in json.loads(mbytes):
            for suffix,key in ((".json","api_sha256"),(".metadata","metadata_sha256")):
                name=item["name"]+"-"+item["version"]+suffix;expected.add(name)
                if sha(base64.b64decode(files[name],validate=True))!=item[key]:
                    raise ValueError("bundle contains incorrect source object")
        if set(files)!=expected:raise ValueError("unrecognized source object")
        self.bundle=source_bundle;self.expected=sha(source_bundle);self.lineage=sha(raw)
        self.rows={(r["case"],r["stage"]):r for r in json.loads(raw)["rows"] if r["policy"]=="proof"}
        assert len(self.rows)==1728
    def draft(self,case,stage):
        row=self.rows[case,stage]
        return canonical({"audited_receipt":self.lineage,"catalog_bundle":self.expected,"proof":row})
    def event(self,case,stage):
        return dict(case=f"repair-{case:03d}",goal=1 if stage<7 else 2,revision=stage,expected=self.expected)
    def approve(self,path,case,stage,claim,event_id,ticket):
        # The immutable archived claim and expected source must match the preverified row.
        if claim!=self.draft(case,stage):return {"outcome":"unverified-draft","replay":False}
        event=self.event(case,stage)
        with closing(workbench.connect(path)) as db:
            held=workbench.scope(db,event["case"],event["goal"],event["revision"])
            if held is None or held[3]!=sha(claim) or held[4]!=self.expected:return {"outcome":"unverified-scope","replay":False}
        v=0 if self.rows[case,stage]["result"]["plan"] is None else 1
        return archive.dispatch(path,event_id,dict(op="result",**event,group="A",ticket=ticket,verdict=v))

def view(path,case,goal=None,revision=None):
    with closing(workbench.connect(path)) as db:
        info=workbench.detail(db,case,goal,revision,False)
        if info["state"] in ("published","unreviewed","reviewed","insufficient"):
            claim=json.loads(workbench.blob(db,info["claim_hash"]))
            if claim["catalog_bundle"]!=info["expected_hash"]:
                info.update(state="archive-corrupt",publication=None,available=False)
            else:
                info["draft"]=claim["proof"]
                info["audited_receipt"]=claim["audited_receipt"]
        return info

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("db",type=Path);p.add_argument("case");p.add_argument("--goal",type=int);p.add_argument("--revision",type=int);a=p.parse_args()
    print(json.dumps(view(a.db,a.case,a.goal,a.revision),indent=2))
if __name__=="__main__":main()
