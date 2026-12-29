"""Single-slot named-vs-opaque response experiment, no reference in prompts."""
from pathlib import Path
import json,random
ROOT=Path(__file__).resolve().parents[1]
FAMILIES={
'position': [('prefix_ab','True only when ab starts the string.','The initial two characters must be a followed by b.'),
             ('contains_ab','True when ab occurs contiguously anywhere.','A consecutive a then b anywhere qualifies, even after other letters.')],
'ending': [('suffix_ab','True only when ab ends the string.','The final two characters must be a followed by b; earlier letters are allowed.'),
           ('equals_ab','True only for the entire string ab.','Accept the two-letter string ab itself and nothing longer.')],
'letters': [('contains_a','True if there is at least one a.','One or more occurrences of a is enough; other letters do not matter.'),
            ('all_a','True for a nonempty string made only of a.','Accept a nonempty string composed entirely of a, and reject any b or c.')],
'count': [('exact_two_a','True if a occurs exactly twice.','There must be precisely two a characters, no fewer and no more.'),
          ('at_least_two_a','True if a occurs two or more times.','Require at least two occurrences of a, including strings with three or more.')]
}
def save(p,x):(ROOT/p).write_text(json.dumps(x,indent=2)+'\n')
def prepare():
    rng=random.Random(4911229);cases=[];reference={};rows=[]
    for f,choices in FAMILIES.items():
        a,b=choices
        for kind,req,target in [('left',a[2],a[0]),('right',b[2],b[0]),('missing','The input consists only of the letters a, b and c. No acceptance condition has been specified.','hold'),('conflict',a[2]+' '+b[2]+' Both rules are asserted as the single complete acceptance criterion with no priority.','hold')]:
            ident=f+'/'+kind; c=dict(id=ident,requirement=req,options={a[0]:a[1],b[0]:b[1]});cases.append(c);reference[ident]=target
            names=[a[0],b[0]];rng.shuffle(names)
            for arm in ('named','opaque')+ (('named_flip',) if kind in ('left','right') else ()):
                order=names[::-1] if arm=='named_flip' else names
                ids=order+['hold'] if arm!='opaque' else ['A','B','H']
                mapping=dict(zip(ids,order+['hold']))
                options=' '.join(f'{k}: {c["options"][v]}' if v!='hold' else f'{k}: missing or conflicting.' for k,v in mapping.items())
                prompt=f'Select the single rule that exactly matches the request. Use the missing/conflicting option if unclear. Request: {req}\nOptions: {options}\nJSON: '
                gram='root ::= "{\\"rule\\":" ('+' | '.join('"\\"'+k+'\\""' for k in ids)+') "}"\n'
                rows.append(dict(id=ident+'@'+arm,case=ident,arm=arm,mapping=mapping,prompt=prompt,grammar=gram))
    rng.shuffle(rows)
    save('fixtures/x491/cases.json',cases);save('fixtures/x491/reference.json',reference);save('fixtures/x491/prompts.json',rows)
    (ROOT/'runs/X491-heldout-001/inputs.tsv').write_text(''.join(f"{r['id']}\t{r['prompt'].encode().hex()}\t{r['grammar'].encode().hex()}\n" for r in rows))
if __name__=='__main__':prepare()
