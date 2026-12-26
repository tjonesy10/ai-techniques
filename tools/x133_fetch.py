"""Retrieve only versioned metadata, never executable distributions."""
import concurrent.futures
import hashlib
import json
import pathlib
import sys
import urllib.request
CATALOG = {
    "requests": ["2.27.1","2.31.0","2.32.5"],
    "httpx": ["0.24.1","0.27.2","0.28.1"],
    "urllib3": ["1.26.18","2.0.7","2.2.3"],
    "charset-normalizer": ["2.0.12","2.1.1","3.3.2"],
    "idna": ["2.10","3.4","3.10"],
    "certifi": ["2023.7.22","2025.8.3"],
    "httpcore": ["0.17.3","1.0.5","1.0.9"],
    "h11": ["0.14.0","0.16.0"],
    "anyio": ["3.7.1","4.4.0","4.8.0"],
    "sniffio": ["1.3.0","1.3.1"],
    "exceptiongroup": ["1.2.2"],
    "typing-extensions": ["4.12.2"],
}
def fetch(url):
    with urllib.request.urlopen(url, timeout=25) as r:
        return r.read(4_000_001)
def run(out):
    out.mkdir(parents=True, exist_ok=True)
    def src(pair):
        name, ver = pair
        api = f"https://pypi.org/pypi/{name}/{ver}/json"
        raw = fetch(api)
        obj = json.loads(raw)
        wheels = sorted((f for f in obj["urls"] if f["packagetype"]=="bdist_wheel" and not f["yanked"]), key=lambda f:f["filename"])
        wheel = wheels[0]
        url = wheel["url"]+".metadata"
        if not url.startswith("https://files.pythonhosted.org/"):
            raise ValueError("unexpected wheel host")
        meta = fetch(url)
        stem = name+"-"+ver
        (out/(stem+".json")).write_bytes(raw)
        (out/(stem+".metadata")).write_bytes(meta)
        return dict(name=name,version=ver,api=api,metadata=url,wheel=wheel["filename"],api_sha256=hashlib.sha256(raw).hexdigest(),metadata_sha256=hashlib.sha256(meta).hexdigest(),api_bytes=len(raw),metadata_bytes=len(meta))
    pairs=[(n,v) for n in sorted(CATALOG) for v in CATALOG[n]]
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(src,pairs))
    (out/"manifest.json").write_text(json.dumps(rows,indent=2)+"\n")
if __name__=="__main__": run(pathlib.Path(sys.argv[1]))
