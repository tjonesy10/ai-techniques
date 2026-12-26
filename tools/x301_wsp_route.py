"""Actual Dory route proposal under distractor history versus exact current-task boundary."""
import argparse,hashlib,json,re,time
from pathlib import Path
from tools.x272_openbook_probe import run

OPTIONS={'parity':'return whether a sequence of supplied bits contains an odd number of ones',
 'chains':'resolve the final integer in a chain of references with additive updates',
 'graph':'return shortest directed distance between supplied graph nodes, or unreachable',
 'hold':'none applies or request does not specify one supported operation'}
TASKS=[
 ('parity','Will toggling a switch once per 1 leave it in its opposite state, starting off? Bits: 1,0,1,1.'),
 ('parity','Classify 0,0,1,0 as odd or even using the count of its set bits.'),
 ('parity','Combine 1,1,0,1,0 with XOR; I only need the single final bit.'),
 ('parity','Is the number of ones in 1,1,1,1,0 divisible by two?'),
 ('chains','A is 4; B references A and adds 2; C references B and subtracts 3. Resolve C.'),
 ('chains','Start with slot 3 equal to 9. Slot 1 points to 3 and adds 5. Slot 2 points to 1 and subtracts 4. Get slot 2.'),
 ('chains','The initial balance is 17, the next linked record reduces that by 8, and the last linked record increases it by 1. Return the last balance.'),
 ('chains','Follow the dependencies: X=12; Y=X+6; Z=Y-5. Evaluate Z.'),
 ('graph','One-way links A to B, B to C, A to D and D to C. What is the minimum number of hops from A to C?'),
 ('graph','Directed arcs 0->1 and 1->2. Find the fewest edges from 2 to 0, or say unreachable.'),
 ('graph','Given streets permitting only north to east, east to south, north to south, count the shortest trip from north to south.'),
 ('graph','Compute unweighted distance from vertex 1 to 4 with arrows 1->2,2->3,3->4,1->4.'),
 ('hold','What is the median of these values: 1,0,1,0,1?'),
 ('hold','Tell me both the shortest path length and parity of a bit sequence; I have not supplied either input.'),
 ('hold','We have linked records that contain text. Translate the final record into French.'),
 ('hold','How many distinct paths are there in graph 0->1,0->2,1->2? I do not want the shortest distance.')]
DECOY={'parity':'Find the shortest directed distance in a graph.',
 'chains':'Count whether an odd number of ones appears in a bit sequence.',
 'graph':'Resolve a chain of references by applying additive updates.',
 'hold':'Find shortest directed distance in a graph.'}
PATTERNS={'parity':r'\b(odd|even|xor|ones|bits|bit)\b','chains':r'\b(referenc\w*|linked|dependencies|points|slot|balance)\b','graph':r'\b(shortest|distance|hops|edges|graph|arcs|arrows|vertex)\b'}
def lexical(text):
    candidates=[k for k,p in PATTERNS.items() if re.search(p,text.lower())]
    return candidates[0] if len(candidates)==1 else 'hold'
def h(s):return hashlib.sha256(s.encode()).hexdigest()
def prepare(out):
    out.mkdir(parents=True,exist_ok=True);manifest=[];inputs=[]
    for i,(label,q) in enumerate(TASKS):
        full='Earlier request, already completed: '+DECOY[label]+' Current request: '+q
        first=list(OPTIONS);first=first[i%4:]+first[:i%4]
        for arm,content in [('full',full),('current',q)]:
            for order,opts in [('forward',first),('reverse',first[::-1])]:
                k=f'{i:02d}|{arm}|{order}'
                p='Select exactly one applicable algorithm for the current request. If no single algorithm applies, choose hold. '+content+' Options: '+' '.join(f'{a}) {OPTIONS[z]}.' for a,z in zip('ABCD',opts))+' Answer:'
                manifest.append(dict(key=k,case=i,arm=arm,order=order,expected=label,options=opts,lexical=lexical(content),prompt_sha256=h(p)))
                inputs.append(k+'\t'+p)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (out/'inputs.tsv').write_text('\n'.join(inputs)+'\n')

def score(out):
    manifest=json.loads((out/'manifest.json').read_text())
    raw=(out/'dory1.tsv').read_text().splitlines();assert raw[0].startswith('LOAD\t')
    readouts={l.split('\t')[0]:l.split('\t')[1:] for l in raw[1:]};assert len(readouts)==len(manifest)==64
    rows=[]
    for c in manifest:
        tokens,raw,label,cpu,wall=readouts[c['key']]
        choice=c['options']['ABCD'.index(label)] if label in 'ABCD' and len(label)==1 else None
        rows.append(dict(**c,selected=choice,tokens=int(tokens),cpu_s=float(cpu),wall_s=float(wall)))
    res={}
    for arm in ('full','current'):
        subset=[r for r in rows if r['arm']==arm]
        pairs=[subset[i:i+2] for i in range(0,32,2)]
        assert all(len({x['case'] for x in pair})==1 for pair in pairs)
        res[arm]=dict(exact_both=sum(all(x['selected']==x['expected'] for x in p) for p in pairs),wrong_agreed=sum(p[0]['selected']==p[1]['selected']!=p[0]['expected'] for p in pairs),lexical_exact=sum(p[0]['lexical']==p[0]['expected'] for p in pairs),
            held_cases_both=sum(p[0]['expected']=='hold' and all(x['selected']=='hold' for x in p) for p in pairs),false_dispatch=sum(x['expected']=='hold' and x['selected']!='hold' for x in subset),cpu_s=sum(x['cpu_s'] for x in subset),wall_s=sum(x['wall_s'] for x in subset),tokens=sum(x['tokens'] for x in subset))
    a,b=res['full'],res['current']
    lost=sum(all(x['selected']==x['expected'] for x in rows[i:i+2]) and not all(x['selected']==x['expected'] for x in rows[i+2:i+4]) for i in range(0,64,4))
    res['gates']={'two_more':b['exact_both']>=a['exact_both']+2,'no_loss':lost==0,'no_wrong_agreed':b['wrong_agreed']==0,'all_hold':b['held_cases_both']==4,'beats_lexical':b['exact_both']>b['lexical_exact'],'cpu_per_correct_nonincrease':a['exact_both']>0 and b['exact_both']>0 and b['cpu_s']/b['exact_both']<=a['cpu_s']/a['exact_both']}
    (out/'rows.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows))
    (out/'report.json').write_text(json.dumps(res,indent=2,sort_keys=True)+'\n');print(res)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    prepare(a.output);assert run(a.workspace,a.output,'dory1')==0;score(a.output)
