"""Build registered weight-only MatMulNBits graph, no calibration data."""
import argparse,hashlib,json,pathlib,resource,time
import onnx,onnxruntime as ort
from onnxruntime.quantization.matmul_4bits_quantizer import MatMul4BitsQuantizer
from onnxruntime.quantization import QuantFormat

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    p=argparse.ArgumentParser()
    for name in ('source','wheel','output'):p.add_argument(name,type=pathlib.Path)
    a=p.parse_args();start=time.monotonic();a.output.mkdir(parents=True,exist_ok=True)
    m=json.loads(pathlib.Path('runs/X209-heldout-001/source-manifest.json').read_text())
    assert sha(a.source)==m['fp32_sha256'] and sha(a.wheel)==m['onnx_wheel_sha256']
    assert (ort.__version__,onnx.__version__)==('1.21.0','1.17.0')
    q=MatMul4BitsQuantizer(str(a.source),block_size=128,is_symmetric=True,accuracy_level=1,quant_format=QuantFormat.QOperator,op_types_to_quantize=('MatMul',))
    q.process();out=a.output/'weight-only.onnx';q.model.save_model_to_file(str(out),use_external_data_format=False)
    result=dict(model_sha256=sha(out),model_bytes=out.stat().st_size,source_sha256=m['fp32_sha256'],config=m['weight_only_config'],total_s=time.monotonic()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,status='completed')
    assert result['total_s']<300 and result['peak_rss_kib']<4*1024**2
    (a.output/'build.json').write_text(json.dumps(result,indent=2)+'\n');print(result,flush=True)
if __name__=='__main__':main()
