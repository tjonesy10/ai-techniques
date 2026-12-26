"""X99 frozen local retrieval comparison. Install optional pinned runtime; see protocol."""
import argparse
import csv
import hashlib
import json
import math
import re
import time
from collections import Counter
from pathlib import Path

import numpy as np
import onnxruntime as ort
import pyarrow.parquet as pq
from sklearn.feature_extraction.text import TfidfVectorizer
from tokenizers import Tokenizer

ARMS = ('bm25', 'tfidf', 'mini', 'modern', 'hybrid_mini', 'hybrid_modern')
SEED_QUERY = 'X99-q:'
SEED_DOC = 'X99-d:'
ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / 'runs/X99-heldout-001/assets.json'


def check_assets(directory):
    for key, entry in json.loads(MANIFEST.read_text()).items():
        p = directory / key
        with p.open('rb') as f:
            seen = hashlib.file_digest(f, 'sha256').hexdigest()
        if seen != entry['sha256'] or p.stat().st_size != entry['bytes']:
            raise ValueError(f'asset mismatch: {key}')


def hash_key(prefix, key):
    return hashlib.sha256((prefix + key).encode()).digest(), key


def read_data(directory):
    corpus = {str(x['_id']): ' '.join((x['title'] + ' ' + x['text']).split()[:120])
              for x in pq.read_table(directory / 'corpus.parquet').to_pylist()}
    queries = {str(x['_id']): ' '.join(x['text'].split()[:120])
               for x in pq.read_table(directory / 'queries.parquet').to_pylist()}
    rel = {}
    with (directory / 'test.tsv').open() as f:
        for x in csv.DictReader(f, delimiter='\t'):
            if int(x['score']) > 0:
                rel.setdefault(x['query-id'], set()).add(x['corpus-id'])
    chosen = sorted(sorted(rel, key=lambda k: hash_key(SEED_QUERY, k))[:80])
    positive = set().union(*(rel[q] for q in chosen))
    distractors = sorted(corpus.keys() - positive, key=lambda k: hash_key(SEED_DOC, k))[:512]
    docs = sorted(positive | set(distractors))
    assert len(chosen) == 80 and len(distractors) == 512 and positive <= corpus.keys()
    return chosen, docs, [queries[q] for q in chosen], [corpus[d] for d in docs], {q: sorted(rel[q]) for q in chosen}


def words(s):
    return re.findall(r'[a-z0-9]+', s.lower())


class BM25:
    def __init__(self, docs):
        self.docs = [Counter(words(d)) for d in docs]
        self.length = np.array([sum(c.values()) for c in self.docs], dtype=float)
        self.norm = 1.2 * (.25 + .75 * self.length / self.length.mean())
        self.post = {}
        for i, c in enumerate(self.docs):
            for w, n in c.items():
                self.post.setdefault(w, []).append((i, n))
        self.post = {w: np.array(p, dtype=np.int32) for w, p in self.post.items()}
        self.payload = sum(a.nbytes + len(w.encode()) for w, a in self.post.items()) + self.length.nbytes + self.norm.nbytes

    def scores(self, query):
        v = np.zeros(len(self.docs), dtype=np.float64)
        for w in sorted(set(words(query))):
            if w not in self.post:
                continue
            p = self.post[w]
            i, n = p[:, 0], p[:, 1]
            idf = math.log1p((len(self.docs) - len(p) + .5) / (len(p) + .5))
            v[i] += idf * n * 2.2 / (n + self.norm[i])
        return v


class TFIDF:
    def __init__(self, docs):
        self.vecs = [TfidfVectorizer(analyzer='word', ngram_range=(1, 2), sublinear_tf=True,
                                    min_df=1, dtype=np.float32),
                     TfidfVectorizer(analyzer='char', ngram_range=(3, 5), sublinear_tf=True,
                                    min_df=1, dtype=np.float32)]
        self.mats = [v.fit_transform(docs) for v in self.vecs]
        self.payload = sum(m.data.nbytes + m.indices.nbytes + m.indptr.nbytes
                           + v.idf_.nbytes + sum(len(w.encode()) + 4 for w in v.vocabulary_)
                           for v, m in zip(self.vecs, self.mats))

    def scores(self, query):
        out = [np.asarray((v.transform([query]) @ m.T).toarray()[0], dtype=np.float64)
               for v, m in zip(self.vecs, self.mats)]
        return .5 * (out[0] + out[1])


class Dense:
    def __init__(self, directory, name, docs):
        self.name = name
        self.tok = Tokenizer.from_file(str(directory / (name + '-tokenizer.json')))
        self.tok.enable_truncation(max_length=256)
        pad_id = json.loads((directory / (name + '-config.json')).read_text())['pad_token_id']
        self.tok.enable_padding(pad_id=pad_id, pad_token=self.tok.id_to_token(pad_id))
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = opts.inter_op_num_threads = 1
        self.sess = ort.InferenceSession(str(directory / (name + '.onnx')), sess_options=opts,
                                        providers=['CPUExecutionProvider'])
        self.modelbytes = (directory / (name + '.onnx')).stat().st_size
        self.truncated = {'doc': 0, 'query': 0}
        self.doc_vecs = self.encode(docs, 'doc', count=True)
        self.payload = self.doc_vecs.nbytes + self.modelbytes

    def encode(self, strings, role, count=False):
        outputs = []
        pref = ('search_document: ' if role == 'doc' else 'search_query: ') if self.name == 'modern' else ''
        for j in range(0, len(strings), 16):
            e = self.tok.encode_batch([pref + x for x in strings[j:j+16]])
            if count:
                self.truncated[role] += sum(bool(x.overflowing) for x in e)
            attr = {'input_ids': 'ids', 'attention_mask': 'attention_mask', 'token_type_ids': 'type_ids'}
            inp = {i.name: np.asarray([getattr(x, attr[i.name]) for x in e], dtype=np.int64)
                   for i in self.sess.get_inputs()}
            mask = inp['attention_mask'][:, :, None].astype(np.float32)
            h = self.sess.run([self.sess.get_outputs()[0].name], inp)[0]
            z = (h * mask).sum(axis=1) / mask.sum(axis=1)
            z /= np.maximum(np.linalg.norm(z, axis=1, keepdims=True), 1e-12)
            if not np.isfinite(z).all():
                raise ValueError('nonfinite embeddings')
            outputs.append(z.astype(np.float32))
        return np.concatenate(outputs)

    def scores(self, query):
        return (self.encode([query], 'query') @ self.doc_vecs.T)[0].astype(np.float64)


def ranks(v):
    return np.argsort(-v, kind='stable')


def fuse(a, b):
    ra, rb = np.empty(len(a), dtype=np.int64), np.empty(len(b), dtype=np.int64)
    ra[ranks(a)] = np.arange(1, len(a)+1)
    rb[ranks(b)] = np.arange(1, len(b)+1)
    return 1. / (60 + ra) + 1. / (60 + rb)


def scores_for(orders, rel):
    vals = []
    for q, top in orders.items():
        flags = [int(d in rel[q]) for d in top]
        gain = sum(b/math.log2(k+2) for k, b in enumerate(flags))
        ideal = sum(1/math.log2(k+2) for k in range(min(10, len(rel[q]))))
        vals.append([gain/ideal, sum(flags)/len(rel[q]), next((1/(k+1) for k,b in enumerate(flags) if b), 0.), int(any(flags))])
    return dict(zip(('ndcg10','recall10','mrr10','hit10'), np.mean(vals, axis=0).tolist()))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    check_assets(args.assets)
    qs, ds, queries, documents, rel = read_data(args.assets)
    timing, storage, all_scores, funcs, model_stats = {}, {}, {}, {}, {}
    for name, cls in [('bm25', BM25), ('tfidf', TFIDF), ('mini', Dense), ('modern', Dense)]:
        start = time.perf_counter()
        instance = cls(documents) if cls != Dense else cls(args.assets, name, documents)
        timing[name] = {'build_s': time.perf_counter()-start}
        storage[name] = instance.payload
        start = time.perf_counter()
        if cls == Dense:
            qv = instance.encode(queries, 'query', count=True)
            all_scores[name] = (qv @ instance.doc_vecs.T).astype(np.float64)
            model_stats[name] = {'model_bytes': instance.modelbytes, 'index_bytes': instance.doc_vecs.nbytes,
                                 'dimension': instance.doc_vecs.shape[1], 'truncated': instance.truncated}
        else:
            all_scores[name] = np.stack([instance.scores(q) for q in queries])
        timing[name]['batch_score_s'] = time.perf_counter()-start
        funcs[name] = instance.scores
    for name in ('mini','modern'):
        hybrid = 'hybrid_' + name
        start = time.perf_counter()
        all_scores[hybrid] = np.stack([fuse(a,b) for a,b in zip(all_scores['bm25'],all_scores[name])])
        fusion_time = time.perf_counter()-start
        timing[hybrid] = {'build_s': timing['bm25']['build_s']+timing[name]['build_s'],
                          'batch_score_s': timing['bm25']['batch_score_s']+timing[name]['batch_score_s']+fusion_time}
        storage[hybrid] = storage['bm25']+storage[name]
        funcs[hybrid] = lambda q, n=name: fuse(funcs['bm25'](q), funcs[n](q))
    receipt = {'query_ids': qs, 'doc_ids': ds, 'judged_positive': rel, 'arms': {}}
    for name in ARMS:
        score = all_scores[name]
        assert score.shape == (len(qs),len(ds)) and np.isfinite(score).all()
        order = {q: [ds[i] for i in ranks(v)[:10]] for q,v in zip(qs,score)}
        receipt['arms'][name] = {'top10':order,'metrics':scores_for(order,rel)}
        warm = []
        for query in queries[:20]:
            start=time.perf_counter()
            ranks(funcs[name](query))[:10]
            warm.append(time.perf_counter()-start)
        timing[name].update(p50_s=float(np.median(warm)),p95_s=float(np.quantile(warm,.95)),single_query_s=warm)
    (args.output/'receipt.json').write_text(json.dumps(receipt,separators=(',',':'),sort_keys=True)+'\n')
    np.savez_compressed(args.output/'scores.npz',**all_scores)
    (args.output/'timing.json').write_text(json.dumps({'timings':timing,'payload_bytes':storage,'models':model_stats},indent=2)+'\n')
    print(json.dumps({'queries':len(qs),'docs':len(ds),'metrics':{k:v['metrics'] for k,v in receipt['arms'].items()},'timing':timing,'models':model_stats},indent=2))


if __name__ == '__main__':
    main()
