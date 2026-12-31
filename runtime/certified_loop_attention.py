"""Single-head chunk reuse with a conservative coordinate-error certificate."""
import math
import numpy as np


def softmax(x):
    z = np.exp(x - np.max(x))
    return z / np.sum(z)


def exact(keys, values, query):
    return softmax(keys @ query / math.sqrt(keys.shape[1])) @ values


def group(keys, values, query):
    scores = keys @ query / math.sqrt(keys.shape[1])
    maximum = np.max(scores)
    weights = np.exp(scores - maximum)
    total = np.sum(weights)
    p = weights / total
    return maximum + np.log(total), p @ values, p @ keys / math.sqrt(keys.shape[1])


def certificate(radii, delta_norm, dim):
    r = 2 * np.max(radii, initial=0.) * delta_norm / math.sqrt(dim)
    return min(1., math.tanh(r / 4) + math.tanh(r * r / 32))


def execute(keys, values, queries, arm):
    if arm not in ("exact", "frozen", "routed", "guarded"):
        raise ValueError(arm)
    n, d = keys.shape
    reuse = arm in ("routed", "guarded")
    chunks = np.array_split(np.arange(n - 16), 16) if reuse else []
    radii = np.array([np.max(np.linalg.norm(keys[c] - np.mean(keys[c], axis=0), axis=1))
                      for c in chunks])
    setup = 2 * (n - 16) if reuse else 0
    # Estimated float64 summary storage; no assertion about hardware cache traffic.
    state_bytes = 8 * (16 * (1 + 4 + d + 1) + d) if reuse else 0
    rows = []
    for i, q in enumerate(queries):
        refresh = i in (0, 4, 8)
        visits = setup if i == 0 else 0
        summary = 0
        error_bound = None
        fallback = False
        if arm == "exact" or (arm == "frozen" and refresh):
            output = exact(keys, values, q)
            anchor_output = output
            visits += n
        elif arm == "frozen":
            output = anchor_output
        elif refresh:
            saved = [group(keys[c], values[c], q) for c in chunks]
            masses = np.array([s[0] for s in saved])
            outputs = np.array([s[1] for s in saved])
            gradients = np.array([s[2] for s in saved])
            anchor = q.copy()
            near = group(keys[-16:], values[-16:], q)
            output = softmax(np.append(masses, near[0])) @ np.vstack([outputs, near[1]])
            visits += n
            summary = state_bytes
            error_bound = 0.
        else:
            delta = q - anchor
            predicted = masses + gradients @ delta
            top = int(np.argmax(predicted))
            top_group = group(keys[chunks[top]], values[chunks[top]], q)
            near = group(keys[-16:], values[-16:], q)
            predicted[top] = top_group[0]
            current_outputs = outputs.copy()
            current_outputs[top] = top_group[1]
            output = softmax(np.append(predicted, near[0])) @ np.vstack([current_outputs, near[1]])
            visits += len(chunks[top]) + 16
            summary = state_bytes
            error_bound = certificate(np.delete(radii, top), np.linalg.norm(delta), d)
        approximate = output.copy()
        if arm == "guarded" and not refresh:
            order = np.sort(output)
            if order[-1] - order[-2] <= 2 * error_bound + 1e-9:
                output = exact(keys, values, q)
                visits += n
                fallback = True
        rows.append({"pass": i, "out": output.tolist(), "approx": approximate.tolist(),
                     "bound": error_bound, "decision": int(np.argmax(output)),
                     "fallback": fallback, "row_visits": visits,
                     "summary_bytes": summary})
    return rows
