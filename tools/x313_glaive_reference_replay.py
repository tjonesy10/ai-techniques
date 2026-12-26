"""Repair legacy single-quoted Glaive reference envelope only, never model output."""
import argparse,ast,io,json,tokenize,shutil,hashlib
from pathlib import Path
from tools.x312_glaive_score import first_reference,score
from tools.x312_glaive_generate import ROOT
from tools.x310_bfcl_model_score import unique,typed
def outer_payload(chat):
    if 'ASSISTANT:' not in chat:return None
    text=chat.split('ASSISTANT:',1)[1]
    for sep in ('<|endoftext|>','\nUSER:','\nFUNCTION RESPONSE:','\nASSISTANT:'):text=text.split(sep,1)[0]
    if text.count('<functioncall>')!=1:return None
    payload=text.split('<functioncall>',1)[1].strip()
    return payload if 0<len(payload)<=4096 else None
def ast_envelope(payload):
    tree=ast.parse(payload,mode='eval').body
    if not isinstance(tree,ast.Dict) or len(tree.keys)!=2:raise ValueError('not two-key literal dict')
    if any(not isinstance(x,ast.Constant) or type(x.value)is not str for x in tree.keys+tree.values):raise ValueError('not string literal pairs')
    d=unique([(k.value,v.value) for k,v in zip(tree.keys,tree.values)])
    if set(d)!={'name','arguments'}:raise ValueError('wrong key names')
    return d
def tokenize_envelope(payload):
    # Separate narrow grammar, no evaluation of compound Python expressions.
    ts=[x for x in tokenize.generate_tokens(io.StringIO(payload).readline) if x.type not in (tokenize.NL,tokenize.NEWLINE,tokenize.ENDMARKER)]
    if len(ts)!=9 or [ts[i].string for i in (0,2,4,6,8)]!=['{',':',',',':','}']:raise ValueError('wrong grammar')
    if any(ts[i].type!=tokenize.STRING for i in (1,3,5,7)):raise ValueError('not string')
    vals=[ast.literal_eval(ts[i].string) for i in (1,3,5,7)]
    if any(type(x)is not str for x in vals):raise ValueError('not string values')
    d=unique([(vals[0],vals[1]),(vals[2],vals[3])])
    if set(d)!={'name','arguments'}:raise ValueError('wrong key names')
    return d
def reparse(chat,fs,decoder=ast_envelope):
    initial=first_reference(chat,fs)
    if initial[0]!='unscorable':return initial
    payload=outer_payload(chat)
    if not payload:return initial
    try:
        d=decoder(payload);args=json.loads(d['arguments'],object_pairs_hook=unique)
        props=next(f['parameters']['properties'] for f in fs if f['name']==d['name'])
        if type(args)is not dict or set(args)!=set(props) or not all(typed(v,props[k]['type']) for k,v in args.items()):return initial
        return 'call',dict(tool=d['name'],arguments=args)
    except (ValueError,TypeError,SyntaxError,StopIteration,OverflowError,tokenize.TokenError):return initial

def replay(source,previous,out):
    import tools.x312_glaive_score as base
    frozen=ROOT/'runs/X312-heldout-001/manifest.json'
    assert (previous/'manifest.json').read_bytes()==frozen.read_bytes()
    out.mkdir(parents=True,exist_ok=True)
    for name in ('manifest.json','baseline-private.jsonl','inputs.tsv','dory1-private.tsv','dory1.receipt.json'):
        shutil.copyfile(previous/name,out/name)
    # Same frozen X312 scoring logic, except reference decoder.
    base.first_reference=reparse
    base.score(source,out)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--previous',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();replay(a.source,a.previous,a.output)
