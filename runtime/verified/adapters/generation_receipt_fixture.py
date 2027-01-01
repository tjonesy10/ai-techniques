"""Synthetic terminal receipt codec, public test keys only; no production trust root."""
import hashlib
import hmac
import struct

KEYS = {1: b"public-X641-issuer-one", 2: b"public-X641-issuer-two"}
DOMAIN = b"ai-techniques/generation-terminal/v1\0"

def sign(fields):
    issuer, key, generation, revision, payload, status = fields
    if type(issuer) is not int or issuer not in KEYS:
        raise ValueError("issuer")
    if type(key) is not str or not key or len(key.encode("utf-8")) > 4096:
        raise ValueError("key")
    if type(generation) is not int or not 1 <= generation <= 3 or type(revision) is not int or not 0 <= revision < 2**63:
        raise ValueError("generation/revision")
    if type(payload) is not str or len(payload) != 64 or any(x not in "0123456789abcdef" for x in payload):
        raise ValueError("payload")
    if status not in ("aborted", "committed"):
        raise ValueError("status")
    k = key.encode("utf-8")
    body = DOMAIN + struct.pack(">QQ", issuer, len(k)) + k + struct.pack(">QQ", generation, revision) + bytes.fromhex(payload) + (b"A" if status == "aborted" else b"C")
    return hmac.new(KEYS[issuer], body, hashlib.sha256).hexdigest()

def authenticate(db, expected, evidence):
    try:
        if type(evidence) not in (tuple, list) or len(evidence) != 7:
            return False
        fields, tag = tuple(evidence[:6]), evidence[6]
        if fields != expected or type(tag) is not str or not hmac.compare_digest(sign(fields), tag):
            return False
        actual = db.execute("SELECT issuer,k,generation,revision,payload,status,tag FROM terminal_receipts WHERE k=? AND generation=?", fields[1:3]).fetchone()
        return actual == tuple(evidence)
    except (ValueError, TypeError, KeyError, UnicodeError):
        return False
