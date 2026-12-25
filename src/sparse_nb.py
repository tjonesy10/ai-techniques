"""Append-only learned sufficient statistics for a multinomial intent specialist.
Not a transcript store; no per-observation deletion without separate provenance.
"""
import gzip
import json
import numpy as np
from scipy import sparse
from sklearn.feature_extraction.text import HashingVectorizer

DIM=32768
def vectorizer():
    return HashingVectorizer(n_features=DIM,alternate_sign=False,norm=None,ngram_range=(1,2),dtype=np.int64)

class SparseNB:
    def __init__(self):
        self.labels=[]
        self.counts=sparse.csr_matrix((0,DIM),dtype=np.int64)
        self.docs=np.zeros(0,dtype=np.int64)

    def update(self,texts,labels):
        if len(texts)!=len(labels) or not labels:raise ValueError("nonempty paired batch")
        new=sorted(set(self.labels)|set(labels))
        old={label:i for i,label in enumerate(self.labels)}
        pos={label:i for i,label in enumerate(new)}
        x=vectorizer().transform(texts)
        y=sparse.csr_matrix((np.ones(len(labels),dtype=np.int64),
                             ([pos[l] for l in labels],np.arange(len(labels)))),
                            shape=(len(new),len(labels)))
        batch=y@x
        existing=sparse.vstack([self.counts[old[l]] if l in old else sparse.csr_matrix((1,DIM),dtype=np.int64) for l in new],format="csr")
        self.counts=(existing+batch).tocsr()
        self.counts.sort_indices()
        self.docs=np.asarray(y.sum(axis=1)).ravel()+np.array([self.docs[old[l]] if l in old else 0 for l in new],dtype=np.int64)
        self.labels=new

    def score(self,x):
        if not self.labels:raise ValueError("empty model")
        weights=self.counts.astype(np.float64).copy()
        weights.data=np.log1p(weights.data)
        total=np.asarray(self.counts.sum(axis=1)).ravel()
        length=np.asarray(x.sum(axis=1)).ravel()
        return (x@weights.T).toarray()-length[:,None]*np.log(total+DIM)[None,:]-np.log(len(self.labels))

    def checkpoint(self):
        record={"version":1,"dimension":DIM,"labels":self.labels,"docs":self.docs.tolist(),
                "indptr":self.counts.indptr.tolist(),"indices":self.counts.indices.tolist(),"counts":self.counts.data.tolist()}
        return gzip.compress(json.dumps(record,separators=(",",":"),sort_keys=True).encode(),mtime=0)

    @classmethod
    def from_checkpoint(cls,blob):
        d=json.loads(gzip.decompress(blob))
        if d["version"]!=1 or d["dimension"]!=DIM:raise ValueError("wrong checkpoint contract")
        obj=cls();obj.labels=d["labels"];obj.docs=np.array(d["docs"],dtype=np.int64)
        if obj.labels!=sorted(set(obj.labels)) or len(obj.labels)!=len(obj.docs) or any(obj.docs<=0):raise ValueError("invalid labels")
        obj.counts=sparse.csr_matrix((np.array(d["counts"],dtype=np.int64),d["indices"],d["indptr"]),shape=(len(obj.labels),DIM))
        if not obj.counts.has_canonical_format or any(obj.counts.data<=0):raise ValueError("invalid counts")
        return obj
