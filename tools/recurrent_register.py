"""X97 frozen numpy RNN and exact baselines; no external model or data."""
import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np

SEEDS = range(970, 973)
LENGTHS = (16, 64, 256)
WIDTHS = (8, 32)


def events(rng, batch, length):
    return rng.integers(0, 16, size=(length, batch), dtype=np.int64)


def targets(e, window=None):
    state = np.zeros((e.shape[1], 8), dtype=np.uint8)
    states = []
    for row in e[-window:] if window else e:
        state[np.arange(len(row)), row // 2] = row % 2
        states.append(state.copy())
    return np.stack(states)


def train(seed, width):
    rng = np.random.default_rng(seed + 10000)
    p = dict(W=rng.normal(0, 1/np.sqrt(16), (16, width)),
             R=rng.normal(0, 1/np.sqrt(width), (width, width)),
             O=rng.normal(0, 1/np.sqrt(width), (width, 8)),
             b=np.zeros(width), c=np.zeros(8))
    m = {k: np.zeros_like(v) for k, v in p.items()}
    v = {k: np.zeros_like(x) for k, x in p.items()}
    stream = np.random.default_rng(seed)
    for step in range(1, 601):
        e = events(stream, 64, 16)
        y = targets(e)
        h = [np.zeros((64, width))]
        for row in e:
            h.append(np.tanh(p['W'][row] + h[-1] @ p['R'] + p['b']))
        hh = np.stack(h[1:])
        z = hh @ p['O'] + p['c']
        dz = (1/(1+np.exp(-z)) - y) / y.size
        grad = {k: np.zeros_like(x) for k, x in p.items()}
        grad['O'] = hh.reshape(-1, width).T @ dz.reshape(-1, 8)
        grad['c'] = dz.sum(axis=(0, 1))
        carry = np.zeros_like(h[0])
        for t in reversed(range(len(e))):
            da = (dz[t] @ p['O'].T + carry) * (1-h[t+1]**2)
            np.add.at(grad['W'], e[t], da)
            grad['R'] += h[t].T @ da
            grad['b'] += da.sum(axis=0)
            carry = da @ p['R'].T
        for k in p:
            m[k] = .9*m[k]+.1*grad[k]
            v[k] = .999*v[k]+.001*grad[k]**2
            p[k] -= .003*(m[k]/(1-.9**step))/(np.sqrt(v[k]/(1-.999**step))+1e-8)
    assert all(np.isfinite(z).all() for z in p.values())
    return p


def recurrent(p, e, reset=False):
    h = np.zeros((e.shape[1], len(p['b'])))
    for t, row in enumerate(e):
        if reset and t == len(e)//2:
            h.fill(0)
        h = np.tanh(p['W'][row] + h @ p['R'] + p['b'])
    return (h @ p['O'] + p['c'] >= 0).astype(np.uint8)


def exact(e, window=None):
    state = np.zeros((e.shape[1], 8), dtype=np.uint8)
    for row in e[-window:] if window else e:
        state[np.arange(len(row)), row//2] = row % 2
    return state


def score(pred, truth):
    return dict(bits=int((pred == truth).sum()), vectors=int(np.all(pred == truth, axis=1).sum()), n=len(truth))


def run():
    receipt = {'models': {}, 'rows': []}
    times = {'train': {}, 'inference': {}}
    for seed in SEEDS:
        models = {}
        for w in WIDTHS:
            start = time.perf_counter()
            p = train(seed, w)
            key = f'{seed}/{w}'
            times['train'][key] = time.perf_counter()-start
            models[w] = p
            receipt['models'][key] = {k: v.tolist() for k, v in p.items()}
        for length in LENGTHS:
            e = events(np.random.default_rng(seed + 20000 + length), 128, length)
            truth = exact(e)
            row = {'seed': seed, 'length': length, 'events_sha256': hashlib.sha256(e.astype('<i8').tobytes()).hexdigest(),
                   'truth': truth.tolist(), 'predictions': {}, 'metrics': {}}
            arms = {'exact': lambda: exact(e), 'window16': lambda: exact(e, 16)}
            for w,p in models.items():
                arms[f'rnn{w}'] = lambda p=p: recurrent(p,e)
                arms[f'reset{w}'] = lambda p=p: recurrent(p,e,True)
            for name, f in arms.items():
                pred = f()
                row['predictions'][name] = pred.tolist()
                row['metrics'][name] = score(pred,truth)
                t=[]
                for _ in range(5):
                    start=time.perf_counter(); f(); t.append(time.perf_counter()-start)
                times['inference'][f'{seed}/{length}/{name}'] = float(np.median(t))
            receipt['rows'].append(row)
    return receipt, times


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('receipt', type=Path)
    parser.add_argument('timing', type=Path)
    args=parser.parse_args()
    result, times=run()
    args.receipt.write_text(json.dumps(result,sort_keys=True,separators=(',',':'))+'\n')
    args.timing.write_text(json.dumps(times,indent=2)+'\n')
