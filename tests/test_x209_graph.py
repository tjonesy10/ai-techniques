import pathlib,tempfile,unittest
class WeightOnlyGraphTest(unittest.TestCase):
    def test_graph_contract(self):
        try:
            import onnx,numpy as np
            from onnxruntime.quantization.matmul_4bits_quantizer import MatMul4BitsQuantizer
        except ImportError:self.skipTest('optional pinned ONNX dependency')
        from tools.x209_audit import check_graph
        with tempfile.TemporaryDirectory() as root:
            a=pathlib.Path(root)/'a.onnx';b=a.with_name('b.onnx')
            h=onnx.helper;T=onnx.TensorProto
            w=onnx.numpy_helper.from_array(np.arange(256,dtype=np.float32).reshape(128,2)/256,'w')
            g=h.make_graph([h.make_node('MatMul',['x','w'],['y'],name='m')],'g',[h.make_tensor_value_info('x',T.FLOAT,[1,128])],[h.make_tensor_value_info('y',T.FLOAT,[1,2])],[w])
            onnx.save(h.make_model(g,opset_imports=[h.make_opsetid('',17)]),a)
            q=MatMul4BitsQuantizer(str(a),block_size=128,is_symmetric=True,accuracy_level=1,op_types_to_quantize=('MatMul',));q.process();q.model.save_model_to_file(str(b),use_external_data_format=False)
            self.assertEqual(check_graph(a,b)['quantized_matmuls'],1)
            model=onnx.load(b);next(v for v in model.graph.node[0].attribute if v.name=='accuracy_level').i=4;onnx.save(model,b)
            with self.assertRaises(AssertionError):check_graph(a,b)
