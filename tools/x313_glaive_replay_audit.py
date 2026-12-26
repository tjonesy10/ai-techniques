"""Check alternate reference envelope and unchanged prior model reads."""
import argparse,hashlib,json
from pathlib import Path
from tools.x312_glaive_generate import rows,project
from tools.x313_glaive_reference_replay import reparse,tokenize_envelope,ast_envelope
from tools.x312_glaive_score import first_reference
def audit(src,prev,out):
    import tools.x312_glaive_audit as base
    prior=list(map(json.loads,(prev/'rows.jsonl').read_text().splitlines()))
    new=list(map(json.loads,(out/'rows.jsonl').read_text().splitlines()))
    raw=rows(src);cases=project(src)[0];assert len(cases)==len(prior)==len(new)==24
    recovered=0;unscorable=0
    for (i,q,fs),old,current in zip(cases,prior,new):
        assert old['id']==current['id']==i
        for key in ('raw_sha256','model_digest','valid_model','explicit_hold','mixed_digests','baseline_digests','schema_digest','query_digest','prompt_sha256','cpu_s','wall_s','generated_tokens','input_tokens','stop'):
            assert old[key]==current[key]
        a=reparse(raw[i]['chat'],fs,ast_envelope);b=reparse(raw[i]['chat'],fs,tokenize_envelope);assert a==b and a[0]==current['reference_kind']
        original=first_reference(raw[i]['chat'],fs)
        if original[0]=='no_call':assert a==original and current==old
        if original[0]=='unscorable' and a[0]=='call':recovered+=1
        if a[0]=='unscorable':unscorable+=1
    base.first_reference=lambda chat,fs:reparse(chat,fs,tokenize_envelope)
    base.audit(src,out)
    result=json.loads((out/'audit.json').read_text());result.update(reference_parser_shared=False,alternate_reference_envelope=True,recovered_calls=recovered,remaining_unscorable=unscorable,unchanged_readouts=24)
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--previous',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();audit(a.source,a.previous,a.output)
