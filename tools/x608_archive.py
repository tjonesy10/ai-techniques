"""Check organizer gzip against the X607 release fingerprint, without parsing rows."""
import datetime
import gzip
import hashlib
import json
import resource
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
METADATA = ROOT / "runs/X607-dev-001/metadata.json"
OUT = ROOT / "runs/X608-dev-001/identity.json"
CHUNK = 1024 * 1024


class SameHost(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old, new = urlsplit(req.full_url), urlsplit(newurl)
        if new.scheme != "https" or new.hostname != old.hostname or new.port not in (None, 443):
            raise ValueError("redirect outside pinned HTTPS host")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def digest(stream, cap, copy=None):
    count, sha, md5 = 0, hashlib.sha256(), hashlib.md5(usedforsecurity=False)
    while True:
        chunk = stream.read(min(CHUNK, cap - count + 1))
        if not chunk:
            break
        count += len(chunk)
        if count > cap:
            raise ValueError("stream byte cap exceeded")
        sha.update(chunk)
        md5.update(chunk)
        if copy is not None:
            copy.write(chunk)
    return {"bytes": count, "sha256": sha.hexdigest(), "md5": md5.hexdigest()}


def run():
    pinned = json.loads(METADATA.read_text())
    url, caps = pinned["compressed_url"], pinned["next_acquisition_caps"]
    artifact = pinned["artifact"]
    r = {"url": url, "expected_expanded_bytes": artifact["size"],
         "expected_expanded_md5": artifact["computed_md5"], "gates": [False]*5+[True],
         "rows_interpreted": 0, "raw_bytes_published": 0,
         "started_at": datetime.datetime.now(datetime.timezone.utc).isoformat()}
    start = time.monotonic()
    try:
        with tempfile.TemporaryDirectory(prefix="bpi-archive-") as td:
            path = Path(td) / "source.gz"
            opener = urllib.request.build_opener(SameHost())
            request = urllib.request.Request(url, headers={"Accept-Encoding":"identity",
                                                          "User-Agent":"Research archive integrity check"})
            with opener.open(request, timeout=30) as response:
                r["http_status"], r["final_url"] = response.status, response.geturl()
                if response.status != 200 or urlsplit(response.geturl()).scheme != "https" or urlsplit(response.geturl()).hostname != urlsplit(url).hostname:
                    raise ValueError("unexpected source response")
                r["gates"][0] = True
                length = response.headers.get("Content-Length")
                if length and int(length) > caps["gzip_bytes"]:
                    raise ValueError("compressed Content-Length exceeds cap")
                with path.open("wb") as file:
                    r["compressed"] = digest(response, caps["gzip_bytes"], file)
            with gzip.open(path, "rb") as expanded:
                r["expanded"] = digest(expanded, caps["decompressed_bytes"])
            r["gates"][1:3] = [True, True]
            r["gates"][3] = (r["expanded"]["bytes"] == artifact["size"] and
                              r["expanded"]["md5"] == artifact["computed_md5"])
            with subprocess.Popen(["gzip", "-cd", str(path)], stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL) as proc:
                try:
                    r["replay"] = digest(proc.stdout, caps["decompressed_bytes"])
                finally:
                    if "replay" not in r:
                        proc.kill()
                r["replay_exit"] = proc.wait(timeout=5)
            r["gates"][4] = r["replay_exit"] == 0 and r["replay"] == r["expanded"]
    except Exception as exc:
        r["failure"] = type(exc).__name__ + ": " + str(exc)[:300]
    r["wall_s"] = time.monotonic() - start
    r["cpu_s"] = sum(resource.getrusage(who).ru_utime + resource.getrusage(who).ru_stime
                     for who in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN))
    r["completed_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    r["verdict"] = "ADMIT" if all(r["gates"]) else "HOLD"
    OUT.write_text(json.dumps(r, indent=2) + "\n")


if __name__ == "__main__":
    run()
