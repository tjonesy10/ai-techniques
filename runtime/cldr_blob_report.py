"""Source-bound acquisition with independently obtained Git object pins."""
import hashlib
import json
from runtime.cldr_source_report import PINS, report, canonical, digest, sha, publish

BLOBS = {'43:region': '7d5618b45a6e6fbe4b954d13d18a08f9ed5a4867', '43:names': '0a680b4b8883fe33ef2113c3839f9231bd77e470', '44:region': '767a02781f8e20f8bd4ae94e76f1119f962b56bd', '44:names': '61a2dada2e4776ac5061ebff208f2437e9ecd710', '45:region': '08798c92d1075c01d5daf44dd6d0c2ae096b75b5', '45:names': '4f84e49df206c31650b57d26c4bde023356a4bef', '46:region': '53237b9946135fd5b3149292ffeafb32aca1caa4', '46:names': '7b5fe3472b9f221ca34e0012f823cd8dfb52be72', '47:region': 'c2ed472e710bde742fd21cd081a3fce333d8eb86', '47:names': '43de31b20582fb1e73549302d6797a9edb9ca739'}


def git_blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()


def parse(release, raw_region, raw_names):
    a, b = json.loads(raw_region), json.loads(raw_names)
    supp, en = a["supplemental"], b["main"]["en"]
    identity = en["identity"]
    if (release not in PINS or supp["version"]["_cldrVersion"] != str(release)
            or identity["language"] != "en"):
        raise ValueError("release/locale mismatch")
    if "version" in identity:
        if identity["version"]["_cldrVersion"] != str(release):
            raise ValueError("English release mismatch")
    elif release not in (46,47):
        raise ValueError("missing English release")
    return supp["currencyData"]["region"], en["numbers"]["currencies"]


def acquire(release, manifest, raw_region, raw_names):
    if (release not in PINS or type(release) is not int
            or set(manifest) != {"release","commit","region","names"}
            or manifest["release"] != release or manifest["commit"] != PINS[release]
            or raw_region is None or raw_names is None
            or sha(raw_region) != manifest["region"] or sha(raw_names) != manifest["names"]
            or git_blob(raw_region) != BLOBS[f"{release}:region"]
            or git_blob(raw_names) != BLOBS[f"{release}:names"]):
        raise ValueError("external source pin mismatch")
    body = dict(manifest=manifest,rows=report(*parse(release,raw_region,raw_names)))
    return dict(body,digest=digest(body))
