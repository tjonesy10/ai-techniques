"""Revision-bound receipt and program-admission primitives for a trusted source."""
import hashlib,json
from dataclasses import dataclass

@dataclass(frozen=True)
class Receipt:
    scope:int
    revision:int
    value:int
    def digest(self):
        return hashlib.sha256(json.dumps([self.scope,self.revision,self.value],separators=(',',':')).encode()).hexdigest()

def trusted(receipt,manifest):
    return (type(receipt.scope) is int and type(receipt.revision) is int and
            type(receipt.value) is int and receipt.value in (0,1) and
            manifest.get(receipt.scope)==(receipt.revision,receipt.digest()))

@dataclass(frozen=True)
class Certificate:
    epoch:int
    artifact:str

def admissible(cert,epoch,artifact,bound,unique):
    return (type(epoch) is int and type(cert.epoch) is int and cert.epoch==epoch and
            type(artifact) is str and cert.artifact==artifact and bound is True and unique is True)
