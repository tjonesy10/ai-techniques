"""Matched shared table hash ablations on pinned prior BPE arrays."""
import sys, numpy as np, torch
from . import x160_run as runner
from .x165_prepare import PIN as SHAKESPEARE
SEEDS=(163,179,191)
ARMS=('separate','shared_1536','reserved1152','strong_1536','dual_1536')
BASE=runner.Model
WIKI=runner.FILES.copy()
def mix(x,salt):
    x=(x^salt)&0xffffffff
    x=((x^(x>>16))*0x7feb352d)&0xffffffff
    x=((x^(x>>15))*0x119de1f3)&0xffffffff
    return x^(x>>16)
def addresses(key,arm):
    if arm=='strong_1536':return mix(key,0x51633e2d)%1536,None
    a=mix(key,0x51633e2d)%768
    b=768+mix(key,0x9e3779b9)%768
    return a,b
class Model(BASE):
    def forward(self,tokens):
        if self.arm not in ('strong_1536','dual_1536'):return super().forward(tokens)
        x=self.embedding(tokens)+self.position(torch.arange(tokens.shape[1]))
        prev=torch.cat([torch.full((tokens.shape[0],1),runner.VOCAB,dtype=torch.long),tokens[:,:-1]],dim=1)
        a,b=addresses(prev*runner.VOCAB+tokens,self.arm)
        mem=self.tables[0](a)
        if b is not None:mem=(mem+self.tables[0](b))*(2**-.5)
        for j,block in enumerate(self.blocks):
            x=x+self.proj[j](mem)*torch.sigmoid(self.gates[j](x));x=block(x)
        return self.head(self.norm(x))
def windows(length,n):
    total=(length-1)//64
    old=np.random.default_rng(20261229).choice(total,n,replace=False)
    available=np.setdiff1d(np.arange(total),old,assume_unique=True)
    return np.random.default_rng(20261230).choice(available,n,replace=False)*64
def mapped_stats(data,starts,rows,keys,arm):
    if arm not in ('strong_1536','dual_1536'):return ORIGINAL_STATS(data,starts,rows,keys)
    t=data[np.asarray(starts).reshape(-1,1)+np.arange(64)]
    prev=np.concatenate([np.full((len(t),1),1024,dtype=np.int64),t[:,:-1]],axis=1)
    unique,counts=np.unique(prev*1024+t,return_counts=True)
    a,b=addresses(unique,arm)
    def stats(dest):
        _,inverse,occupancy=np.unique(dest,return_inverse=True,return_counts=True)
        collision=occupancy[inverse]>1
        return len(occupancy),int(collision.sum()),int(counts[collision].sum())
    dest=a if b is None else a*1536+b
    occupied,colliding,occurrences=stats(dest)
    result=dict(observed_distinct=len(unique),occupied=occupied,colliding_keys=colliding,colliding_occurrences=occurrences,occurrences=int(counts.sum()),reserved_observed=0,reserved_colliding=0)
    if b is not None:
        result.update(component1_colliding_occurrences=stats(a)[2],component2_colliding_occurrences=stats(b)[2])
    return result
ORIGINAL_STATS=runner.collision_stats
def main():
    corpus=sys.argv.pop(1);assert corpus in ('wiki','shakespeare')
    arm=sys.argv[-2];assert arm in ARMS
    runner.FILES=WIKI if corpus=='wiki' else SHAKESPEARE
    runner.ARMS=ARMS;runner.SEEDS=SEEDS;runner.Model=Model;runner.eval_starts=windows
    runner.collision_stats=lambda data,starts,rows,keys:mapped_stats(data,starts,rows,keys,arm)
    runner.main()
if __name__=='__main__':main()
