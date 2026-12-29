"""Authored contract-path challenge; no reference answers in model prompts."""
import json, random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads((ROOT/p).read_text())
def save(p,o):(ROOT/p).write_text(json.dumps(o,indent=2,ensure_ascii=False)+"\n")
def prepare():
    histories={h['id']:h['history'] for h in load('fixtures/x489/histories.json')}
    cases=[]; gold={}; prompts=[]
    rng=random.Random(4901229)
    # New authored counterfactual contracts, not external PR ground truth.
    for spec in load('fixtures/x489/sources.json'):
        family=spec['family']; slots=list(spec['options']); options=spec['options']
        direct=histories[family+'/direct']
        split=histories[family+'/split']
        inverse=histories[family+'/override'][0]
        cancel=histories[family+'/cancellation']
        change=cancel[1].replace('Temporarily change only the first rule. ','')
        first,rest=direct[0].split('. ',1);first+='.'
        for kind,turns,values in [
            ('direct',direct,[1]*len(slots)),
            ('split',split,[1]*len(slots)),
            ('cancel',cancel,[1]*len(slots)),
            ('partial_override',direct+['Change only the first requirement permanently. '+change],[0]+[1]*(len(slots)-1)),
            ('reverse_direct',[inverse],[0]*len(slots)),
            ('missing',[rest],['H']+[1]*(len(slots)-1)),
            ('conflict',[first+' '+change+' Both statements are binding with no priority. '+rest],['H']+[1]*(len(slots)-1))]:
            ident=family+'/'+kind; cases.append({'id':ident,'turns':turns,'options':options})
            gold[ident]={s:('hold' if i=='H' else options[s][i]) for s,i in zip(slots,values)}
            order=slots.copy();rng.shuffle(order)
            mapping={s:rng.sample(options[s],2) for s in order}
            arms=['full']
            if kind in ('split','cancel','partial_override'):arms.append('latest')
            if kind in ('direct','reverse_direct'):arms.append('flip')
            for arm in arms:
                m={s:(mapping[s][::-1] if arm=='flip' else mapping[s]) for s in order}
                content=turns[-1:] if arm=='latest' else turns
                p='Extract the current requirements from the ordered messages. Later explicit changes replace earlier rules only for the named scope; cancellation restores the previous requirement. If a slot is missing or explicitly unresolved, select H. Do not invent requirements. For each numbered slot choose A or B, or H for unknown/conflicting. Output one JSON array of choices in the numbered order, inside the object.\nMessages:\n'
                p+='\n'.join(f'{i+1}. {t}' for i,t in enumerate(content))
                p+='\nSlots:\n'+'\n'.join(f'{i+1}. {s.replace("_"," ")}: A={m[s][0].replace("_"," ")}; B={m[s][1].replace("_"," ")}' for i,s in enumerate(order))
                p+='\nJSON: '
                grammar='root ::= "{\\\"choices\\\":[" '+ ' "," '.join(['choice']*len(order))+' "]}"\nchoice ::= "\\\"A\\\"" | "\\\"B\\\"" | "\\\"H\\\""\n'
                prompts.append({'id':ident+'@'+arm,'case':ident,'arm':arm,'order':order,'mapping':m,'prompt':p,'grammar':grammar})
    rng.shuffle(prompts)
    save('fixtures/x490/cases.json',cases); save('fixtures/x490/reference.json',gold);save('fixtures/x490/prompts.json',prompts)
    (ROOT/'runs/X490-heldout-001/inputs.tsv').write_text(''.join(f"{r['id']}\t{r['prompt'].encode().hex()}\t{r['grammar'].encode().hex()}\n" for r in prompts))
if __name__=='__main__':prepare()
