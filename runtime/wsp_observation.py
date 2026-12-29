"""Restricted evidence adapter; trusted manifest supplied by an external authority."""
import hashlib
import re

def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()

def resolve(scope, receipt, manifest):
    """Return {0}, {1}, {0,1}, or None for invalid. Never trust a proposed label."""
    if not isinstance(receipt,str) or scope not in manifest:
        return None
    if digest(receipt)!=manifest[scope]:
        return None
    match=re.fullmatch(r'Observation ([0-9]+) revision 2: (zero|one|unresolved)\.',receipt)
    if not match or match.group(1)!=str(scope):
        return None
    return {'zero':frozenset({0}),'one':frozenset({1}),'unresolved':frozenset({0,1})}[match.group(2)]
