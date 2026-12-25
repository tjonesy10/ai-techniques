"""Development-only scoped reversible statistics, with logical withdrawal."""
import gzip
import json
import numpy as np
from scipy import sparse
from src.sparse_nb import DIM, SparseNB, vectorizer

class ReversibleNB:
    def __init__(self, texts, labels, scope):
        self.model = SparseNB()
        self.model.labels = sorted(set(labels))
        self.scope = scope
        self.receipts = {}
        x = vectorizer().transform(texts)
        lookup = {label:i for i,label in enumerate(self.model.labels)}
        y = sparse.csr_matrix((np.ones(len(labels),dtype=np.int64),
            ([lookup[l] for l in labels], np.arange(len(labels)))), shape=(len(lookup), len(labels)))
        self.model.counts = (y @ x).tocsr()
        self.model.counts.sort_indices()
        self.model.docs = np.asarray(y.sum(axis=1)).ravel()
        self.observations = {}
        for i,label in enumerate(labels):
            row=x.getrow(i)
            self.observations[str(i)] = [label, 0, row.indices.tolist(), row.data.tolist()]

    def apply(self, op_id, scope, target, revision, label):
        request = [scope,target,revision,label]
        if op_id in self.receipts:
            if self.receipts[op_id] != request:
                raise ValueError("operation collision")
            return "retry"
        if scope != self.scope or target not in self.observations:
            raise ValueError("scope or target")
        old,version,indices,values = self.observations[target]
        if old is None or version != revision:
            raise ValueError("inactive or stale revision")
        if label is not None and label not in self.model.labels:
            raise ValueError("unknown label")
        # This pilot maintains a fixed class vocabulary and does not remove its last observation.
        old_pos = self.model.labels.index(old)
        new_pos = self.model.labels.index(label) if label is not None else None
        if label != old:
            if self.model.docs[old_pos] <= 1:
                raise ValueError("last class observation")
            rows=[old_pos]*len(indices)
            cols=list(indices)
            vals=[-v for v in values]
            if new_pos is not None:
                rows.extend([new_pos]*len(indices));cols.extend(indices);vals.extend(values)
            delta=sparse.csr_matrix((np.array(vals,dtype=np.int64),(rows,cols)),shape=self.model.counts.shape)
            updated=(self.model.counts+delta).tocsr()
            updated.eliminate_zeros();updated.sort_indices()
            if any(updated.data<0):
                raise ValueError("negative count")
            self.model.counts=updated
            self.model.docs[old_pos]-=1
            if new_pos is not None:self.model.docs[new_pos]+=1
        self.observations[target]=[label,version+1,indices,values]
        self.receipts[op_id]=request
        return "applied"

    def checkpoint(self):
        model=json.loads(gzip.decompress(self.model.checkpoint()))
        return gzip.compress(json.dumps({"model":model,"scope":self.scope,
            "observations":self.observations,"receipts":self.receipts},
            sort_keys=True,separators=(",",":")).encode(),mtime=0)
