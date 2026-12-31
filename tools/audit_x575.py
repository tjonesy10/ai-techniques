"""Separate streaming XML and full dictionary scan for X575 admission."""
import hashlib,json,re,sys,tarfile,unicodedata,xml.parsers.expat
from collections import Counter,defaultdict
from pathlib import Path
from copy import deepcopy

def sha(b):return hashlib.sha256(b).hexdigest()
def norm(s):return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',s).casefold()))
def contains(a,b):return bool(b) and ' '+b+' ' in ' '+a+' '

def read_xml(raw):
    counts=Counter();seen=set();sentences=[];doc=None;sentence=None;words=[];targets=[];buf=[]
    p=xml.parsers.expat.ParserCreate()
    def start(tag,attrs):
        nonlocal doc,sentence,words,targets,buf
        if tag in ('text','sentence','instance'):
            ident=attrs['id']
            if ident in seen:raise ValueError('duplicate')
            seen.add(ident);counts[tag]+=1
        if tag=='text':doc=attrs['id']
        if tag=='sentence':sentence=attrs['id'];words=[];targets=[]
        if tag in ('instance','wf'):
            buf=[]
            if tag=='instance':targets.append((attrs['lemma'].lower(),attrs['pos']))
    def end(tag):
        if tag in ('instance','wf'):words.append(''.join(buf))
        if tag=='sentence':sentences.append((doc,sentence,norm(' '.join(words)),tuple(targets)))
    p.StartElementHandler=start;p.EndElementHandler=end;p.CharacterDataHandler=lambda v:buf.append(v)
    p.StartDoctypeDeclHandler=lambda *a:(_ for _ in ()).throw(ValueError('DTD'))
    p.Parse(raw,True)
    return counts,sentences

def audit(folder,receipt):
    parsed={n:read_xml((folder/(n+'.data.xml')).read_bytes()) for n in ('ALLamended','42D')}
    h={n:{sha(s[2].encode()) for s in ss} for n,(_,ss) in parsed.items()}
    overlap=h['ALLamended']&h['42D']
    posmap={'NOUN':'n','VERB':'v'}
    targets={(l,posmap[p]) for _,ss in parsed.values() for d,s,t,tt in ss for l,p in tt if p in posmap}
    glosses=defaultdict(dict);keys=defaultdict(set)
    with tarfile.open(folder/'wn.tar.gz','r:gz') as tar:
        for coll,pos in [('noun','n'),('verb','v')]:
            for raw in tar.extractfile('dict/data.'+coll):
                if raw.startswith(b' '):continue
                info,g=raw.decode('ascii').split('|',1);f=info.split()
                for l in {w.lower() for w in f[4:4+2*int(f[3],16):2]}:
                    if (l,pos) in targets:glosses[l,pos][int(f[0])]=g
        for line in tar.extractfile('dict/index.sense'):
            k,o,*_=line.decode('ascii').split();l,kind=k.split('%',1)
            key=l,{'1':'n','2':'v'}.get(kind[0])
            if key in targets:keys[key].add(int(o))
    if any(set(glosses[k])!=keys[k] for k in targets):raise ValueError('menu incomplete')
    menu_digest=sha(json.dumps(sorted((l,p,sorted(glosses[l,p])) for l,p in targets),separators=(',',':')).encode())
    expected={}
    for n,(counts,ss) in parsed.items():
        c=Counter();docs=set()
        for d,s,t,tt in ss:
            for l,p in tt:
                if p not in posmap:continue
                g=glosses[l,posmap[p]].values()
                full=any(contains(norm(x),t) for x in g);prefix=any(contains(norm(x.split('"')[0]),t) for x in g)
                c['noun_verb']+=1;c['menu_missing']+=not g;c['monosemous']+=len(g)==1
                c['full_exposed']+=full;c['prefix_exposed']+=prefix
                if len(g)>=2 and not full and not prefix and sha(t.encode()) not in overlap:c['eligible']+=1;docs.add(d)
        expected[n]={**dict(counts),**{k:c[k] for k in ('noun_verb','menu_missing','monosemous','full_exposed','prefix_exposed','eligible')},'eligible_documents':len(docs),'unique_sentence_hashes':len(h[n])}
    def validate(r):
        if r['menu_sha256']!=menu_digest or r['summary']!=expected or r['cross_corpus_sentence_hash_overlap']!=len(overlap):raise ValueError('aggregate mismatch')
        for n in parsed:
            raw=(folder/(n+'.data.xml')).read_bytes()
            if r['inputs'][n]['sha256']!=sha(raw) or r['inputs'][n]['bytes']!=len(raw):raise ValueError('source identity')
        if expected['ALLamended']['eligible_documents']<32 and (r['qualification'] or r['qualification_admitted']):raise ValueError('impossible cohort')
    validate(receipt)
    rejected=[]
    for name,mutate in (
        ('changed_input',lambda r:r['inputs']['42D'].update(sha256='0'*64)),
        ('incomplete_menu',lambda r:r.update(menu_sha256='0'*64)),
        ('overlap',lambda r:r.update(cross_corpus_sentence_hash_overlap=len(overlap)+1)),
        ('impossible_cohort',lambda r:r.update(qualification_admitted=True)),
    ):
        mutant=deepcopy(receipt);mutate(mutant)
        try:validate(mutant)
        except ValueError:rejected.append(name)
        else:raise AssertionError(name)
    try:read_xml(b'<corpus><text id="a"/><text id="a"/></corpus>')
    except ValueError:rejected.append('duplicate_id')
    else:raise AssertionError('duplicate_id')
    return dict(summary=expected,overlap=len(overlap),mutants_rejected=rejected,distinct_target_menus=len(targets))

if __name__=='__main__':
    a=json.loads(Path(sys.argv[2]).read_text());b=json.loads(Path(sys.argv[3]).read_text())
    if a!=b:raise ValueError('reverse replay')
    print(json.dumps(audit(Path(sys.argv[1]),a),sort_keys=True,indent=2))
