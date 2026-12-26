"""Fresh-source rerun of X294; salts, fit, labels and thresholds unmodified."""
import argparse,json
from pathlib import Path
from tools import x294_mutation_gate as original
from tools import x294_mutation_gate_audit as original_audit
from tools.sgd_preflight import preflight
from tools.x292_mutation_pins import TRAIN,TEST as T2
from tools.x291_slot import FILES as T1
from tools.x293_mutation_model import TEST as T3
from tools.x294_mutation_gate import TEST as T4
from tools.x295_rolling_state import TEST as T5
TEST={'dialogues_016.json':'b0515e87357d8537df046a38d2418257b38e16e9df1a960c9de2bd3d21e19c8b','dialogues_017.json':'ec669b6b24667e01033069827200312b9af4a182789a15784c43b4be5cf0668e','dialogues_018.json':'51e761019af71be0558667b69d917b120def65b6434f019e7e0c95584ad7fdbc','schema.json':'0b4af32e01695aec4788681fe6b22fb7ee908907269f5ac7167d01f4c4132bcb'}
def previous(train,prev):
    return [('train',train,TRAIN),*[(f'X{i}',base,pins) for i,base,pins in zip(range(291,296),prev,(T1,T2,T3,T4,T5))]]
def run(train,test,prev,out):
    receipt=preflight(test,TEST,previous(train,prev));assert receipt['dialogues']==384
    out.mkdir(parents=True,exist_ok=True);(out/'preflight.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
    original.TEST=TEST
    original.run(train,test,out)
def audit(train,test,prev,out):
    receipt=preflight(test,TEST,previous(train,prev))
    assert json.loads((out/'preflight.json').read_text())==json.loads(json.dumps(receipt))
    original_audit.TEST=TEST
    original_audit.audit(train,test,prev[:3],out)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--train',type=Path,required=True);p.add_argument('--test',type=Path,required=True);p.add_argument('--previous',type=Path,nargs=5,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--audit',action='store_true');a=p.parse_args();(audit if a.audit else run)(a.train,a.test,a.previous,a.output)
