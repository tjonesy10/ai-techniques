"""Repeat X106 50-label training from the original checkpoint and compare recorded logits.

Same implementation and seed, not independent replication or new held-out evaluation.
"""
import argparse
import json
from pathlib import Path
import time
import resource
import torch
from transformers import AutoTokenizer
from tools.few_label_specialization import CODES,SEED,rows,choose_support,train,score,prompt

def main():
    p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('receipt',type=Path);p.add_argument('output',type=Path)
    z=p.parse_args()
    first=json.loads(z.receipt.read_text())
    ref=next(a for a in first['arms'] if a['arm']=='lora' and a['budget']==50)
    torch.set_num_threads(4);torch.set_num_interop_threads(1)
    torch.manual_seed(SEED);torch.use_deterministic_algorithms(True)
    start=time.perf_counter()
    t=AutoTokenizer.from_pretrained(z.model,local_files_only=True,trust_remote_code=False);t.padding_side='right'
    ids=torch.tensor([t.encode(' '+c,add_special_tokens=False)[0] for c in CODES])
    support,test=rows();s=choose_support(support,50)
    assert [x['id'] for x in s]==ref['support']
    model,info=train(z.model,t,s,ids)
    raw,logits,lengths=score(model,t,[prompt(x['text']) for x in test],ids)
    reference=ref['predictions']
    result=dict(n=len(test),same_raw=sum(p==r['raw'] for p,r in zip(raw,reference,strict=True)),
        same_logits=sum(l==r['logits'] for l,r in zip(logits,reference,strict=True)),
        same_adapter=info['adapter_sha256_after']==ref['info']['adapter_sha256_after'],
        same_frozen=info['frozen_sha256_after']==ref['info']['frozen_sha256_after'],
        same_tokens=lengths==[r['tokens'] for r in reference],
        elapsed_s=time.perf_counter()-start,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        info=info,scope='same seed, same implementation, separate process')
    z.output.write_text(json.dumps(result,indent=2)+'\n');print(result)
    if not (result['same_raw']==result['same_logits']==len(test) and result['same_adapter'] and result['same_frozen'] and result['same_tokens']):raise SystemExit(1)
if __name__=='__main__':main()
