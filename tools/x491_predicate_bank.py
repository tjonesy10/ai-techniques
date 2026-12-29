"""Eight exact finite-state predicates written as weights, stdlib behavioral oracle."""
import itertools,sys,time,json,collections
from pathlib import Path
import numpy as np
from runtime.wsp_sequence import Program,compile_program,rollout
from dataclasses import replace

# Alphabet a,b,c. Explicit finite machines; no reference function in construction.
BANK={
'prefix_ab':(((1,3,3),(3,2,3),(2,2,2),(3,3,3)),(2,)),
'contains_ab':(((1,0,0),(1,2,0),(2,2,2)),(2,)),
'suffix_ab':(((1,0,0),(1,2,0),(1,0,0)),(2,)),
'equals_ab':(((1,3,3),(3,2,3),(3,3,3),(3,3,3)),(2,)),
'contains_a':(((1,0,0),(1,1,1)),(1,)),
'all_a':(((1,2,2),(1,2,2),(2,2,2)),(1,)),
'exact_two_a':(((1,0,0),(2,1,1),(3,2,2),(3,3,3)),(2,)),
'at_least_two_a':(((1,0,0),(2,1,1),(3,2,2),(3,3,3)),(2,3))}
def oracle(name,s):
    if name=='prefix_ab':return s.startswith('ab')
    if name=='contains_ab':return 'ab' in s
    if name=='suffix_ab':return s.endswith('ab')
    if name=='equals_ab':return s=='ab'
    if name=='contains_a':return 'a' in s
    if name=='all_a':return bool(s) and s.strip('a')==''
    if name=='exact_two_a':return s.count('a')==2
    if name=='at_least_two_a':return s.count('a')>=2
    raise ValueError(name)
def domain():
    return [''.join(t) for n in range(6) for t in itertools.product('abc',repeat=n)]
def calc(w,accept,text,table):
    seq=tuple('abc'.index(c) for c in text)
    tr,_=rollout(w,0,seq,len(seq)+2)
    state=0;expected=[]
    for i in range(len(seq)+3):
        if i and i<=len(seq):state=table[state][seq[i-1]]
        expected.append([int(j==state) for j in range(len(table))]+[int(j==min(i,len(seq))) for j in range(6)]+[int(i>len(seq))])
    state_valid=bool(np.array_equal(tr,expected))
    return bool(sum(tr[-1,i] for i in accept)==1),state_valid
def run():
    strings=domain();out={};dp={};times=collections.Counter();faults=0
    for name,(tab,accept) in BANK.items():
        t=time.process_time();native=[int(oracle(name,x)) for x in strings];times['native']+=time.process_time()-t
        for dtype in (np.float32,np.float16):
            dn=np.dtype(dtype).name;t=time.process_time()
            w=compile_program(Program(tab,0,5),dtype);times['compile']+=time.process_time()-t
            t=time.process_time();rows=[calc(w,accept,x,tab) for x in strings];times['forward_and_trace_check']+=time.process_time()-t
            bits=[int(b) for b,_ in rows];out[name+'/'+dn]={'truth':bits,'exact':bits==native,'traces_exact':sum(ok for _,ok in rows),'digest':w.digest(),'bytes':sum(x.nbytes for x in w.tensors())}
            corrupt=replace(w,second=np.zeros_like(w.second))
            if any(not calc(corrupt,accept,x,tab)[1] for x in ('a','ab')):faults+=1
        dp[name]=native
    return {'domain':strings,'oracles':dp,'bank':out,'faults_detected':faults,'cpu':dict(times)}
if __name__=='__main__':print(json.dumps(run(),indent=2))
