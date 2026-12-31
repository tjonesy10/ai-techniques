"""Frozen label-blind binary WSD cohort and local label admission."""
import json
import sys
from pathlib import Path
import xml.etree.ElementTree as ET
from tools.x575_wsd_admission import bounded, corpus, dictionary, menus, meta, digest
from tools.x574_inventory import tokens, contains

POS = {'NOUN':'n','VERB':'v'}

def prompt(terms, position, lemma, definitions):
    marked = list(terms)
    marked[position] = '['+marked[position]+']'
    return ' '.join(('Which definition fits the bracketed word '+lemma+' in this passage? '
            +' '.join(marked)+' A: '+definitions[0]+' B: '+definitions[1]+' Answer:').split())

def prepare(folder, reverse=False):
    raw = bounded(folder/'ALLamended.data.xml')
    other = corpus(bounded(folder/'42D.data.xml'))[2]
    if not bounded(folder/'LICENSE.txt').startswith(b'Attribution-NonCommercial 4.0 International'):
        raise ValueError('license')
    rows, _, _ = corpus(raw)
    files, archive = dictionary(folder/'wn.tar.gz')
    inventory = menus(files, {(r[3],POS[r[4]]) for r in rows if r[4] in POS})
    sentences = {s.get('id'):[w.text for w in s] for s in ET.fromstring(raw).iter('sentence')}
    eligible = []
    for doc,sid,i,lemma,pos,h,t,position in rows:
        if pos not in POS or h in other:continue
        menu = inventory[lemma,POS[pos]]
        if len(menu)!=2 or any(contains(tokens(g),t) for g in menu.values()):continue
        defs = [g.split('"',1)[0].strip() for g in menu.values()]
        if not all(defs) or defs[0]==defs[1]:continue
        terms = sentences[sid]
        prompts = [prompt(terms,position,lemma,defs[::step]) for step in (1,-1)]
        context = set(tokens(' '.join(terms))) - set(tokens(lemma))
        overlap = [len(context & set(tokens(g))) for g in defs]
        rec = dict(id=i,doc_sha256=digest(doc.encode()),lemma_sha256=digest(lemma.encode()),
                   sentence_sha256=h,target_sha256=digest((str(position)+'|'+lemma+'|'+pos).encode()),
                   menu_offsets=list(menu),definition_sha256=[digest(g.encode()) for g in defs],
                   prompt_sha256=[digest(p.encode()) for p in prompts],
                   lexical_choice=int(overlap[1]>overlap[0]))
        eligible.append((doc,lemma,h,i,rec,prompts))
    if reverse:eligible.reverse()
    chosen=[]; ds=set();ls=set();hs=set()
    for doc,lemma,h,i,rec,prompts in sorted(eligible,key=lambda v:(digest(v[0].encode()),digest(v[3].encode()))):
        if doc in ds or lemma in ls or h in hs:continue
        ds.add(doc);ls.add(lemma);hs.add(h);chosen.append((rec,prompts))
        if len(chosen)==16:break
    if len(chosen)!=16:raise ValueError('cohort quota')
    return dict(source=meta(raw),archive=archive,eligible=len(eligible),
                rows=[r for r,_ in chosen]),chosen

def admit_gold(folder, frozen):
    again, _ = prepare(folder)
    if again!=frozen:raise ValueError('frozen mismatch')
    raw=(folder/'ALLamended.gold.key.txt').read_bytes()
    tree=json.loads((folder/'tree.json').read_text())
    path='wsd_hard_benchmark/ALLamended/ALLamended.gold.key.txt'
    entries=[x for x in tree['tree'] if x['path']==path and x['type']=='blob']
    ident=meta(raw)
    if len(entries)!=1 or entries[0]['sha']!=ident['git_blob'] or entries[0]['size']!=ident['bytes']:raise ValueError('gold source')
    labels={}
    for line in raw.decode('ascii').splitlines():
        i,*keys=line.split()
        if i in labels or not keys or len(set(keys))!=len(keys):raise ValueError('gold row')
        labels[i]=keys
    rows,_,_=corpus(bounded(folder/'ALLamended.data.xml'))
    if set(labels)!={r[2] for r in rows}:raise ValueError('gold coverage')
    files,_=dictionary(folder/'wn.tar.gz')
    senses={}
    for line in files['index.sense'].decode('ascii').splitlines():
        k,o,n,_=line.split();senses[k]=(int(o),int(n))
    # Verify every label's key existence; selected rows additionally require exact menu/lemma/POS.
    if any(k not in senses for keys in labels.values() for k in keys):raise ValueError('unknown key')
    by_id={r[2]:r for r in rows}
    outcomes=[]
    for r in frozen['rows']:
        _,_,i,lemma,pos,*_=by_id[r['id']]
        keys=labels[i]
        if any(k.split('%')[0]!=lemma or k.split('%')[1][0]!={'n':'1','v':'2'}[POS[pos]] for k in keys):raise ValueError('label identity')
        offsets={senses[k][0] for k in keys}
        if not offsets<=set(r['menu_offsets']):raise ValueError('label menu')
        choices=[j for j,o in enumerate(r['menu_offsets']) if o in offsets]
        outcomes.append(dict(id=i,allowed_choices=choices,first_correct=0 in choices,lexical_correct=r['lexical_choice'] in choices))
    return dict(gold=ident,all_gold_rows=len(labels),rows=outcomes,
                first_correct=sum(r['first_correct'] for r in outcomes),
                lexical_correct=sum(r['lexical_correct'] for r in outcomes),
                ambiguous=sum(len(r['allowed_choices'])>1 for r in outcomes))

if __name__=='__main__':
    mode,folder,dest=sys.argv[1:4];folder=Path(folder);dest=Path(dest)
    if mode=='prepare':
        rec,chosen=prepare(folder,'--reverse' in sys.argv)
        for v in (0,1):
            (folder/f'input-{v}.tsv').write_text(''.join(f"{r['id']}-{v}\t2\t{' '.join(p[v].split())}\n" for r,p in chosen))
    elif mode=='gold':rec=admit_gold(folder,json.loads(Path(sys.argv[4]).read_text()))
    else:raise ValueError(mode)
    dest.write_text(json.dumps(rec,sort_keys=True,indent=2)+'\n')
