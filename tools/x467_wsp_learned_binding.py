"""CPU recurrent role classifier for a controlled language, never authority."""
import collections
import gzip
import hashlib
import json
import random
import resource
import sys
import time
from pathlib import Path
import numpy as np
from runtime.wsp_factored import Atom,Rule,compile_plan,tensor_trace

# Each pair has equal bag of words when possible. 0 = first mention is source.
TRAIN = [
 ("from V to V P holds","to V from V P holds"),
 ("P flows from V to V","P flows to V from V"),
 ("V sends P to V","V receives P from V"),
 ("V is source of P for V","V is target of P for V"),
 ("from V toward V P travels","toward V from V P travels"),
 ("P moves from V toward V","P moves toward V from V"),
 ("V is origin of P for V","V is destination of P for V"),
]
RECOMB = [
 ("P travels from V to V","P travels to V from V"),
 ("from V toward V P flows","toward V from V P flows"),
 ("P moves from V to V","P moves to V from V"),
]
NOVEL = [
 ("V is the starting point of P ending at V","V is the ending point of P starting at V"),
 ("P leaves V and arrives at V","P arrives at V and leaves V"),
 ("P connects V as sender with V as receiver","P connects V as receiver with V as sender"),
]
INVALID_TRAIN = ["V might send P to V","V never sends P to V","V and V share P"]
INVALID_TEST = ["V does not send P to V","whether P flows from V to V is unknown","V sends P to V or reverses"]
ADJ = ["","indeed","currently","always"]
TEST_ADJ = ["","indeed","currently","always","explicitly"]
def words(s):return s.split()
def norm(s):
    return ['V' if w.startswith('@') else 'P' if w.startswith('#') else w for w in words(s)]
def decorate(s,rng,adj):
    toks=words(s); a=rng.choice(adj)
    if a:toks.insert(rng.randrange(len(toks)+1),a)
    return toks
def make_training():
    rng=random.Random(4671001); xs=[];ys=[]
    for _ in range(600):
        for y in (0,1,2):
            s=rng.choice(TRAIN)[y] if y<2 else rng.choice(INVALID_TRAIN)
            xs.append(decorate(s,rng,ADJ));ys.append(y)
    return xs,np.array(ys)
def vocabulary(xs):return {w:i+1 for i,w in enumerate(sorted(set(w for x in xs for w in x)))}
def encode(xs,vocab):
    ids=np.zeros((len(xs),max(map(len,xs))),np.int32)
    for i,x in enumerate(xs):ids[i,:len(x)]=[vocab.get(w,0) for w in x]
    # Unknown tokens are distinguished from padding by explicit mask.
    return np.eye(len(vocab)+1,dtype=np.float32)[ids], np.arange(ids.shape[1])[None,:]<np.array(list(map(len,xs)))[:,None]
def softmax(z):
    z=z-z.max(1,keepdims=True);e=np.exp(z);return e/e.sum(1,keepdims=True)
def forward(x,m,par):
    wi,wh,b,wo,bo=par; h=np.zeros((len(x),len(b)),np.float32); hs=[h]; cs=[]
    for t in range(x.shape[1]):
        c=np.tanh(x[:,t]@wi+h@wh+b);cs.append(c);h=np.where(m[:,t,None],c,h);hs.append(h)
    return softmax(h@wo+bo),hs,cs
def train(xs,ys,vocab,seed):
    rng=np.random.default_rng(seed);x,m=encode(xs,vocab); k=x.shape[-1];d=32
    par=[(rng.normal(0,.12,s)).astype(np.float32) for s in [(k,d),(d,d),(d,),(d,3),(3,)]]
    moments=[np.zeros_like(p) for p in par];vel=[np.zeros_like(p) for p in par];step=0
    for _ in range(45):
        for ix in np.array_split(rng.permutation(len(x)),30):
            a,mask=x[ix],m[ix];z,hs,cs=forward(a,mask,par); z[np.arange(len(ix)),ys[ix]]-=1;z/=len(ix)
            wi,wh,b,wo,bo=par;g=[np.zeros_like(p) for p in par];g[3]=hs[-1].T@z;g[4]=z.sum(0);dh=z@wo.T
            for t in reversed(range(a.shape[1])):
                mk=mask[:,t,None];dc=dh*mk*(1-cs[t]**2)
                g[0]+=a[:,t].T@dc;g[1]+=hs[t].T@dc;g[2]+=dc.sum(0);dh=dc@wh.T+dh*(~mk)
            step+=1
            for i in range(len(par)):
                moments[i]=.9*moments[i]+.1*g[i];vel[i]=.999*vel[i]+.001*g[i]**2
                par[i]-=.008*(moments[i]/(1-.9**step))/(np.sqrt(vel[i]/(1-.999**step))+1e-8)
    # A matched bag linear classifier; same training examples and vocabulary.
    from sklearn.linear_model import LogisticRegression
    bag=(x*m[:,:,None]).sum(1);lr=LogisticRegression(max_iter=500,random_state=seed).fit(bag,ys)
    return par,lr
def strict(tokens):
    clean=' '.join(w for w in tokens if w not in ADJ)
    for pair in TRAIN:
        for y,s in enumerate(pair):
            if clean==s:return y
    return 2
def cue(tokens):
    # Order-aware deterministic baseline. It must abstain on unfamiliar operators.
    clean=[w for w in tokens if w not in TEST_ADJ];s=' '.join(clean)
    if any(w in clean for w in ['not','never','might','unknown','or','whether','share']):return 2
    for a,b in [('from','to'),('from','toward'),('source','target'),('origin','destination'),('sends','receives'),('starting','ending'),('leaves','arrives'),('sender','receiver')]:
        if a in clean and b in clean:return int(clean.index(b)<clean.index(a))
        if a=='from':continue
        if a in clean:return 0
        if b in clean:return 1
    return 2
def surface(atom,pair,rng,invalid=False):
    y=rng.randrange(2) if not invalid else 2
    order=atom.terms if y!=1 else atom.terms[::-1]
    it=iter('@'+v for v in order)
    tokens=decorate(pair[y] if y<2 else rng.choice(INVALID_TEST),rng,TEST_ADJ)
    text=' '.join(next(it) if w=='V' else '#'+atom.predicate if w=='P' else w for w in tokens)
    return text,y
def fixtures():
    for cohort,pairs in [('known',TRAIN),('recomb',RECOMB),('novel',NOVEL),('invalid',NOVEL)]:
        for i in range(64):
            rng=random.Random(4672026+(['known','recomb','novel','invalid'].index(cohort)+1)*1000+i)
            preds=['rel'+str(rng.randrange(100000,999999)) for _ in range(3)]
            vs=['var'+str(rng.randrange(100000,999999)) for _ in range(3)]
            # Three contrasting forms, including inverse head and diagonal.
            x,y,z=vs; p,q,r=preds
            structures=[((x,y),(y,z),(x,z)),((y,x),(z,y),(z,x)),((x,y),(y,x),(x,x)),((x,y),(x,z),(z,y))]
            a,b,h=structures[i%4]
            gold=Rule((Atom(p,a),Atom(q,b)),Atom(r,h))
            surface_rows=[surface(atom,rng.choice(pairs),rng,cohort=='invalid' and j==i%3) for j,atom in enumerate((*gold.body,gold.head))]
            # Alias renames are unseen and per fixture; no identity index from gold.
            schema={v:2 for v in preds};n=4
            facts={(pred,(u,v)) for pred in preds[:2] for u in range(n) for v in range(n) if rng.random()<.45}
            yield cohort,i,gold,schema,facts,surface_rows
def parse(text,label):
    if label==2:return None
    p=[w[1:] for w in words(text) if w.startswith('#')];vs=[w[1:] for w in words(text) if w.startswith('@')]
    if len(p)!=1 or len(vs)!=2:return None
    return Atom(p[0],tuple(vs if label==0 else vs[::-1]))
def serial(rule):
    return None if rule is None else [[a.predicate,list(a.terms)] for a in (*rule.body,rule.head)]
def read_rule(atoms):
    return Rule(tuple(atoms[:2]),atoms[2]) if all(a is not None for a in atoms) else None
def digest(t):return hashlib.sha256(b''.join(t)).hexdigest()
def main(out):
    out.mkdir(parents=True,exist_ok=True); start=time.process_time();x,y=make_training();vocab=vocabulary(x)
    t=time.process_time();par,lr=train(x,y,vocab,4673001);train_cpu=time.process_time()-t
    encoded,m=encode(x,vocab);train_acc=float((forward(encoded,m,par)[0].argmax(1)==y).mean())
    counts=collections.defaultdict(lambda:collections.defaultdict(collections.Counter)); rows=[]; used=collections.Counter()
    for cohort,i,gold,schema,facts,clauses in fixtures():
        texts,labels=zip(*clauses);t=time.process_time();tokens=list(map(norm,texts));used['normalize']+=time.process_time()-t
        t=time.process_time();a,mask=encode(tokens,vocab);used['encode']+=time.process_time()-t
        t=time.process_time();rnn=forward(a,mask,par)[0].argmax(1).tolist();used['rnn']+=time.process_time()-t
        t=time.process_time();bag=lr.predict((a*mask[:,:,None]).sum(1)).tolist();used['bag']+=time.process_time()-t
        t=time.process_time();s=list(map(strict,tokens));used['strict']+=time.process_time()-t
        t=time.process_time();c=list(map(cue,tokens));used['cue']+=time.process_time()-t
        oracle=gold if cohort!='invalid' else None
        ref=digest(tensor_trace(4,schema,compile_plan(4,schema,[gold]),facts)) if oracle else None
        row=dict(cohort=cohort,i=i,texts=texts,labels=labels,gold=serial(oracle),ref=ref,pred={})
        for name,pred in [('rnn',rnn),('bag',bag),('strict',s),('cue',c)]:
            t=time.process_time();r=read_rule([parse(s,l) for s,l in zip(texts,pred)]);trace=None
            if r is not None:
                try:trace=digest(tensor_trace(4,schema,compile_plan(4,schema,[r]),facts))
                except ValueError:pass
            used[name+'_compile_and_run']+=time.process_time()-t
            exact=r==oracle; accepted=r is not None and r==oracle and trace==ref
            counts[cohort][name].update(cases=1,clauses=3,clause_correct=sum(a==b for a,b in zip(pred,labels)),exact=int(exact),accepted=int(accepted),held=int(r is None),wrong_proposals=int(r is not None and r!=oracle),wrong_executable=int(r is not None and r!=oracle and trace is not None),trace_match=int(trace is not None and trace==ref))
            row['pred'][name]=dict(labels=pred,rule=serial(r),trace=trace)
        rows.append(row)
    raw=(json.dumps(rows,sort_keys=True,separators=(',',':'))+'\n').encode()
    (out/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    (out/'score.json').write_text(json.dumps(dict(counts=counts,model_params=sum(p.size for p in par),model_bytes=sum(p.nbytes for p in par),bag_params=lr.coef_.size+lr.intercept_.size,bag_bytes=lr.coef_.nbytes+lr.intercept_.nbytes,vocab=vocab,training_cases=len(x),train_accuracy=train_acc,train_cpu_s=train_cpu,predict_cpu_s=used,primary_cpu_s=time.process_time()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,receipt_sha256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]))
