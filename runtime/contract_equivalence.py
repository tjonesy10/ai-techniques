"""Finite typed contract comparison; not an authority or source-truth verifier."""
import hashlib
import json

WIDTH = 8
SIZE = 1 << WIDTH
ALL = (1 << SIZE) - 1


def literal_masks():
    return tuple(sum(1 << row for row in range(SIZE) if row & (1 << i))
                 for i in range(WIDTH))


def truth_mask(expr, masks):
    op, *args = expr
    if op == "lit" and len(args) == 2:
        idx, sign = args
        if type(idx) is not int or not 0 <= idx < WIDTH or type(sign) is not bool:
            raise ValueError("literal")
        return masks[idx] if sign else ALL ^ masks[idx]
    if op in ("and", "or") and args:
        acc = ALL if op == "and" else 0
        for arg in args:
            value = truth_mask(arg, masks)
            acc = acc & value if op == "and" else acc | value
        return acc
    raise ValueError("expression")


def witness(mask):
    return (mask & -mask).bit_length() - 1 if mask else None


def compare(reference, candidate):
    missing = reference & (ALL ^ candidate)
    extra = candidate & (ALL ^ reference)
    return witness(missing), witness(extra)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def receipt(policy, revision, source, expr, mask):
    body = dict(policy=policy, revision=revision, source=source, expr=expr, mask=mask)
    return dict(body, digest=digest(body))


def verify(record, policy, revision, source, expr, masks):
    return record == receipt(policy, revision, source, expr, truth_mask(expr, masks))
