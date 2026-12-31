"""Separate streaming source reconstruction; no producer imports."""
import hashlib,json,re,sys,tarfile,unicodedata
from collections import defaultdict
from copy import deepcopy
from pathlib import Path
from xml.parsers.expat import ParserCreate

def h(s):return hashlib.sha256(s.encode()).hexdigest()
def norm(s):return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',s).casefold()))
def read(path):
    p=ParserCreate()
    doc=None; words=[]; targets=[]; rows=[]; hashes=set();buf=[]
    def start(tag,a):
        nonlocal doc,words,targets,buf
        if tag=='text':doc=a['id']
        if tag=='sentence':words=[];targets=[]
        if tag in ('wf','instance'):
            buf=[]
            if tag=='instance':targets.append((a['id'],a['lemma'].lower(),a['pos'],len(words)))
    def end(tag):
        if tag in ('wf','instance'):words.append(''.join(buf))
        if tag=='sentence':
            normalized=norm(' '.join(words));hashes.add(h(normalized))
            for i,l,pos,j in targets:rows.append((doc,i,l,pos,j,tuple(words),normalized))
    p.StartElementHandler=start;p.EndElementHandler=end;p.CharacterDataHandler=lambda s:buf.append(s)
    p.StartDoctypeDeclHandler=lambda *a:(_ for _ in ()).throw(ValueError('DTD'))
    p.Parse(path.read_bytes(),True)
    return rows,hashes

def audit(folder,rec):
    rows,_=read(folder/'ALLamended.data.xml')
    _,other=read(folder/'42D.data.xml')
    posmap={'NOUN':'n','VERB':'v'}
    targets={(l,posmap[p]) for _,_,l,p,*_ in rows if p in posmap}
    gloss=defaultdict(dict); senses=defaultdict(dict)
    with tarfile.open(folder/'wn.tar.gz','r:gz') as tar:
        for coll,p in [('noun','n'),('verb','v')]:
            for raw in tar.extractfile('dict/data.'+coll):
                if raw.startswith(b' '):continue
                info,g=raw.decode('ascii').split('|',1);f=info.split()
                for l in f[4:4+2*int(f[3],16):2]:
                    if (l.lower(),p) in targets:gloss[l.lower(),p][int(f[0])]=g.strip()
        for raw in tar.extractfile('dict/index.sense'):
            k,o,n,_=raw.decode('ascii').split()
            l,kind=k.split('%')
            key=l,{'1':'n','2':'v'}.get(kind[0])
            if key in targets:senses[key][int(n)]=int(o)
    pool=[]
    for d,i,l,p,j,words,s in rows:
        if p not in posmap or h(s) in other:continue
        key=l,posmap[p]
        if len(gloss[key])!=2:continue
        if set(senses[key])!={1,2}:raise ValueError('sense order')
        offsets=[senses[key][n] for n in (1,2)]
        if set(offsets)!=set(gloss[key]):raise ValueError('incomplete menu')
        if any(' '+s+' ' in ' '+norm(g)+' ' for g in gloss[key].values()):continue
        defs=[gloss[key][o].split('"')[0].strip() for o in offsets]
        if not all(defs) or defs[0]==defs[1]:continue
        marked=' '.join(w if k!=j else f'[{w}]' for k,w in enumerate(words))
        contexts=set(s.split())-set(norm(l).split())
        scores=[len(contexts&set(norm(g).split())) for g in defs]
        prompts=[]
        for a,b in (defs,defs[::-1]):
            prompts.append(h(' '.join(f'Which definition fits the bracketed word {l} in this passage? {marked} A: {a} B: {b} Answer:'.split())))
        r=dict(id=i,doc_sha256=h(d),lemma_sha256=h(l),sentence_sha256=h(s),
               target_sha256=h(f'{j}|{l}|{p}'),menu_offsets=offsets,definition_sha256=[h(g) for g in defs],
               prompt_sha256=prompts,lexical_choice=int(scores[1]>scores[0]))
        pool.append(r)
    expected=[];used=[set(),set(),set()]
    for r in sorted(pool,key=lambda r:(r['doc_sha256'],h(r['id']))):
        ks=[r['doc_sha256'],r['lemma_sha256'],r['sentence_sha256']]
        if any(k in st for k,st in zip(ks,used)):continue
        for k,st in zip(ks,used):st.add(k)
        expected.append(r)
        if len(expected)==16:break
    def validate(v):
        if v['rows']!=expected or len(expected)!=16 or v['eligible']!=len(pool):raise ValueError('cohort differs')
        if v['source']['sha256']!=hashlib.sha256((folder/'ALLamended.data.xml').read_bytes()).hexdigest():raise ValueError('source')
    validate(rec)
    for v in (0,1):
        inputs=(folder/f'input-{v}.tsv').read_text().splitlines()
        if len(inputs)!=16:raise ValueError('input length')
        for line,r in zip(inputs,expected):
            i,n,p=line.split('\t')
            if i!=f"{r['id']}-{v}" or n!='2' or h(p)!=r['prompt_sha256'][v]:raise ValueError('prompt')
    rejects=[]
    for name,fn in (
        ('wrong_source',lambda x:x['source'].update(sha256='0'*64)),
        ('wrong_target',lambda x:x['rows'][0].update(target_sha256='0'*64)),
        ('wrong_menu',lambda x:x['rows'][0]['menu_offsets'].reverse()),
        ('wrong_prompt',lambda x:x['rows'][0]['prompt_sha256'].reverse()),
        ('duplicated_doc',lambda x:x['rows'].__setitem__(1,x['rows'][0])),
    ):
        copy=deepcopy(rec);fn(copy)
        try:validate(copy)
        except ValueError:rejects.append(name)
        else:raise AssertionError(name)
    return {'eligible':len(pool),'reconstructed':len(expected),'validated_prompt_hashes':32,'mutants_rejected':rejects}

if __name__=='__main__':
    folder=Path(sys.argv[1]);a=json.loads(Path(sys.argv[2]).read_text());b=json.loads(Path(sys.argv[3]).read_text())
    if a!=b:raise ValueError('replay')
    print(json.dumps(audit(folder,a),indent=2,sort_keys=True))

def audit_gold(folder,cohort,result):
    """Recount selected gold by scanning exact keys; no producer scorer."""
    gold_path=folder/'ALLamended.gold.key.txt'
    raw=gold_path.read_bytes()
    ident=result['gold']
    if (len(raw),hashlib.sha256(raw).hexdigest(),hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()) != (ident['bytes'],ident['sha256'],ident['git_blob']) or ident['bytes']!=231738 or ident['git_blob']!='de5bbff78a903817b67291ee1cbdfa7048d24231':
        raise ValueError('gold pin')
    selected={r['id']:r for r in cohort['rows']}
    gold={}
    for line in raw.splitlines():
        fields=line.decode('ascii').split()
        if fields[0] in gold:raise ValueError('duplicate gold')
        gold[fields[0]]=set(fields[1:])
    keys={k for i in selected for k in gold[i]}
    offsets={}
    with tarfile.open(folder/'wn.tar.gz','r:gz') as tar:
        for line in tar.extractfile('dict/index.sense'):
            k,o,*_=line.decode().split()
            if k in keys:offsets[k]=int(o)
    actual, _=read(folder/'ALLamended.data.xml')
    selected_targets={i:(l,p) for _,i,l,p,*_ in actual if i in selected}
    expected=[]
    for r in cohort['rows']:
        i=r['id'];l,p=selected_targets[i]
        for k in gold[i]:
            if k.split('%')[0]!=l or not k.startswith(l+'%'+{'NOUN':'1','VERB':'2'}[p]):raise ValueError('label binding')
        allowed=[j for j,o in enumerate(r['menu_offsets']) if o in {offsets[k] for k in gold[i]}]
        if not allowed:raise ValueError('label missing')
        expected.append({'id':i,'allowed_choices':allowed,'first_correct':0 in allowed,'lexical_correct':r['lexical_choice'] in allowed})
    def verify(v):
        if v['rows']!=expected or v['all_gold_rows']!=len(gold) or           v['first_correct']!=sum(r['first_correct'] for r in expected) or           v['lexical_correct']!=sum(r['lexical_correct'] for r in expected) or           v['ambiguous']!=sum(len(r['allowed_choices'])>1 for r in expected):raise ValueError('gold result')
    verify(result)
    rejected=[]
    for name,fn in [('wrong_gold_choice',lambda v:v['rows'][0].update(allowed_choices=[1-v['rows'][0]['allowed_choices'][0]])),
                    ('wrong_baseline',lambda v:v.update(first_correct=v['first_correct']+1))]:
        m=deepcopy(result);fn(m)
        try:verify(m)
        except ValueError:rejected.append(name)
        else:raise AssertionError(name)
    return {'recounted_gold':len(expected),'first_correct':result['first_correct'],'lexical_correct':result['lexical_correct'],'mutants_rejected':rejected}
