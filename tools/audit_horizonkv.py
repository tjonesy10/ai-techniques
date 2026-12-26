"""Independently read author receipts and illustrate the limits of box ranking.
No import/execution of upstream code; not a model or hardware replication.
Usage: python tools/audit_horizonkv.py /path/to/HKV
"""
import hashlib
import json
import pathlib
import re
import sys


def audit(root):
    paths = [
        "reports/phase8_qwen4_35b_stock_1m_receipt.json",
        "reports/phase8_qwen4_35b_1m_receipt.json",
        "reports/phase9_groundbreaking_receipt.json",
        "scripts/44_eval_groundbreaking_proofs.py",
        "palimpsest/mlx_x0/l4_archive.py",
    ]
    raw = {p: (root / p).read_bytes() for p in paths}
    stock, hkv, phase9 = [json.loads(raw[p]) for p in paths[:3]]
    signature = lambda r: [(p["pos"], p["key"], p["expected"]) for p in r["probes"]]
    assert signature(stock) == signature(hkv)
    def leading_hits(receipt):
        return sum(bool(re.match(r"^\s*" + re.escape(p["expected"]) + r"(?!\d)", p["pred"]))
                   for p in receipt["probes"])
    assert leading_hits(stock) == stock["hits"] == 8
    assert leading_hits(hkv) == hkv["hits"] == 8
    assert all(x["full_attn_gpu_kv_mib"] == 10.0 for x in hkv["telemetry"])
    # Exact arithmetic. A's independently maximal coordinates cannot coexist.
    # A outranks B by upper bound; C outranks B by midpoint; B has the true top key.
    blocks = (((10, -10), (-10, 10)), ((7, 7), (-8, -8)), ((6, 6), (6, 6)))
    q = (1, 1)
    dot = lambda k: sum(a*b for a,b in zip(q,k))
    bounds = []
    for i, block in enumerate(blocks):
        lo, hi = [min(x) for x in zip(*block)], [max(x) for x in zip(*block)]
        ub = sum(v * (h if v >= 0 else l) for v,l,h in zip(q,lo,hi))
        midpoint_twice = sum(v*(l+h) for v,l,h in zip(q,lo,hi))
        exact = max(map(dot,block))
        assert ub >= exact
        bounds.append({"block": i, "upper": ub, "midpoint_times_two": midpoint_twice, "true_max": exact})
    selected = sorted({max(bounds,key=lambda x:x["upper"])["block"],
                       max(bounds,key=lambda x:x["midpoint_times_two"])["block"]})
    winner = max(bounds,key=lambda x:x["true_max"])["block"]
    assert winner not in selected
    h2h = phase9["offload_head_to_head"]
    return {
        "scope": "Author-receipt arithmetic and synthetic exact-integer counterexample only",
        "source_sha256": {p:hashlib.sha256(raw[p]).hexdigest() for p in paths},
        "identical_paired_probes": len(signature(stock)),
        "stock_leading_hits": leading_hits(stock),
        "hkv_leading_hits": leading_hits(hkv),
        "full_attention_kv_ratio": stock["stock_full_attn_kv_gib"]*1024/hkv["full_attn_gpu_kv_mib"],
        "peak_device_ratio": stock["peak_gpu_gib"]/hkv["peak_gpu_gib"],
        "decode_speed_ratio": hkv["decode_tok_s"]/stock["decode_tok_s"],
        "hkv_ssm_plus_full_attention_mib": hkv["linear_ssm_gpu_mib"] + hkv["full_attn_gpu_kv_mib"],
        "disk_gib": hkv["l4_nvme_gib"],
        "author_offload_proxy": {k: h2h[k] for k in ("shadowkv_svd32_pre_rope","horizonkv_nvme_box_bound_l4")},
        "counterexample": {"query":q, "blocks":blocks, "scores":bounds, "selected":selected, "true_winner":winner},
    }


if __name__ == "__main__":
    print(json.dumps(audit(pathlib.Path(sys.argv[1])), indent=2, sort_keys=True))
