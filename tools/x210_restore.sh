#!/usr/bin/env bash
# Restore public pinned input artifacts after ephemeral workspace loss.
# Invoke from repository root: bash tools/x210_restore.sh /tmp/x210-restore
set -euo pipefail
root="${1:?restore directory required}"
mkdir -p "$root"/{scifact,model,fp32,wheels}
root="$(realpath "$root")"
python -m venv "$root/venv"
py="$root/venv/bin/python"
"$py" -m pip install numpy==2.2.6 onnxruntime==1.21.0 tokenizers==0.21.1 onnx==1.17.0
"$py" -m pip download --no-deps onnx==1.17.0 --dest "$root/wheels"
base=https://huggingface.co/cross-encoder/nli-MiniLM2-L6-H768/resolve/b95119ce93d3e065de6214e38cd4a97b0f2f2c6d
for f in README.md config.json tokenizer.json tokenizer_config.json; do
 curl -fsSL --max-time 120 "$base/$f" -o "$root/model/$f"
done
curl -fsSL --max-time 240 "$base/onnx/model_quint8_avx2.onnx" -o "$root/model/model.onnx"
curl -fsSL --max-time 240 "$base/onnx/model.onnx" -o "$root/fp32/fp32.onnx"
curl -fsSL --max-time 120 https://scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz -o "$root/scifact.tar.gz"
printf '%s  %s\n' 11c621288d41ac144d29b13b0f8503b3820b7d6e8b1f6ff24dff335c196d76be "$root/scifact.tar.gz" | sha256sum -c -
tar -xzf "$root/scifact.tar.gz" -C "$root/scifact" data/corpus.jsonl data/claims_dev.jsonl data/claims_train.jsonl
curl -fsSL --max-time 60 https://raw.githubusercontent.com/allenai/scifact/68b98a56d93e0f9da0d2aab4e6c3294699a0f72e/LICENSE.md -o "$root/scifact/LICENSE.md"
# Reject mismatched bytes before running the fixed experiment.
"$py" - "$root" <<'PY'
import pathlib,json,hashlib,sys
r=pathlib.Path(sys.argv[1]);m=json.loads(pathlib.Path('runs/X210-heldout-001/source-manifest.json').read_text())
def verify(p,h):
    with p.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h,p
for key,sub in [('data_hashes','scifact'),('model_hashes','model')]:
    for path,h in m[key].items():verify(r/sub/path,h)
verify(r/'fp32/fp32.onnx',m['fp32_sha256'])
verify(r/'wheels'/m['onnx_wheel'],m['onnx_wheel_sha256'])
PY
"$py" -m tools.x196_run "$root/scifact" "$root/retrieval"
"$py" -m tools.x209_guard "$root/fp32/fp32.onnx" "$root/wheels/onnx-1.17.0-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl" "$root/build"
"$py" - "$root" <<'PY'
import pathlib,json,sys
r=pathlib.Path(sys.argv[1]);m=json.loads(pathlib.Path('runs/X210-heldout-001/source-manifest.json').read_text())
assert json.loads((r/'retrieval/timing.json').read_text())['receipt_sha256']==m['x196_receipt_sha256']
assert json.loads((r/'build/build.json').read_text())['model_sha256']==m['weight_only_model_sha256']
PY
