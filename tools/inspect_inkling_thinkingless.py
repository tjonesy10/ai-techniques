"""Inspect the two pinned, small, standalone GGUF adapters; never load model code."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct

EXPECTED = {
    "thinkingless_lora.gguf": "4f5fe0c24f1f129ad275f05c7601a97b4de94b2ec438ca53905d6e5d0134778c",
    "thinkingless_control.gguf": "f9744cc0b22654a960661fd47e8ccf0461b31a14886178e796a0de1b0e7281df",
}
LAYERS = (0, 11, 12, 16, 17)


def read_adapter(path):
    raw = path.read_bytes()
    assert len(raw) == 108512 and hashlib.sha256(raw).hexdigest() == EXPECTED[path.name]
    with path.open("rb") as f:
        def unpack(fmt):
            return struct.unpack("<" + fmt, f.read(struct.calcsize("<" + fmt)))
        def string():
            return f.read(unpack("Q")[0]).decode()
        assert f.read(4) == b"GGUF"
        version, count, keys = unpack("IQQ")
        assert (version, count, keys) == (3, 10, 5)
        md = {}
        for _ in range(keys):
            key, kind = string(), unpack("I")[0]
            md[key] = string() if kind == 8 else unpack("f")[0] if kind == 6 else None
            assert md[key] is not None
        assert md["general.architecture"] == "inkling2_loop"
        assert md["general.type"] == "adapter" and md["adapter.type"] == "lora"
        assert md["adapter.lora.alpha"] == 8.0
        tensors = {}
        for _ in range(count):
            name = string()
            dims = tuple(unpack("Q")[0] for _ in range(unpack("I")[0]))
            kind, offset = unpack("IQ")
            assert kind == 0 and name not in tensors
            tensors[name] = (dims, offset)
        start = (f.tell() + 31) // 32 * 32
        result = {}
        for name, (dims, offset) in tensors.items():
            size = math.prod(dims)
            assert offset % 32 == 0 and start + offset + size * 4 <= len(raw)
            f.seek(start + offset)
            result[name] = (dims, unpack("f" * size))
    assert len(result) == 10
    return md, result


def norm(x):
    return math.sqrt(math.fsum(i * i for i in x))


def inspect(directory):
    (metadata, a), (control_md, b) = [read_adapter(directory / p) for p in EXPECTED]
    rows = []
    for layer in LAYERS:
        name = f"blk.{layer}.attn_output.weight.lora_"
        dims_a, left = a[name + "a"]
        dims_b, right = a[name + "b"]
        assert dims_a == (3072, 1) == b[name + "a"][0]
        assert dims_b == (1, 2304) == b[name + "b"][0]
        assert left == b[name + "a"][1]
        control = b[name + "b"][1]
        ratio = norm(control) / norm(right)
        cosine = math.fsum(x * y for x, y in zip(right, control)) / norm(right) / norm(control)
        assert abs(ratio - 1) < 1e-7 and abs(cosine) < 1e-7
        rows.append({"layer": layer, "input_factor_identical": True,
                     "output_norm_ratio": ratio, "output_cosine": cosine,
                     "alpha_scaled_update_frobenius": 8 * norm(left) * norm(right)})
    return {"sha256": EXPECTED, "bytes_each": 108512, "metadata": metadata,
            "control_metadata": control_md, "rows": rows,
            "scope": "artifact structure and directional control only; no model inference"}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("directory", type=Path)
    args = p.parse_args()
    print(json.dumps(inspect(args.directory), indent=2))
