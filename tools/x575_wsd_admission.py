"""Label-blind, local WSD source admission. Never accepts gold files."""
import hashlib
import json
import sys
import tarfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from tools.x574_inventory import tokens,contains,line_at

NAMES=('ALLamended','42D')
FILES=('index.noun','index.verb','data.noun','data.verb','index.sense')
LIMIT=40*1024**2
PINS={
    'ALLamended.data.xml':'7b91e0cccc6372b0482f63bf030321ed12688bc91a169d3ef81f73afcaad58b4',
    '42D.data.xml':'45ae38a0f3758c03ca4a568e5d031ac0baa09784b70cb257bbd64e3a1be5cf1a',
    'LICENSE.txt':'db2e35513dbadcdc67f5819a3bfee2777786538dd3531620cd5fbd4b6ed6e538',
    'wn.tar.gz':'658b1ba191f5f98c2e9bae3e25c186013158f30ef779f191d2a44e5d25046dc8',
}

def digest(b):
    return hashlib.sha256(b).hexdigest()

def bounded(path):
    if path.stat().st_size>LIMIT:raise ValueError('input bound')
    raw=path.read_bytes()
    if path.name not in PINS or digest(raw)!=PINS[path.name]:raise ValueError('source identity')
    return raw

def meta(raw):
    return {'bytes':len(raw),'sha256':digest(raw),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def dictionary(path):
    raw=bounded(path)
    files={}
    with tarfile.open(path,'r:gz') as tar:
        for member in tar:
            if member.name not in {'dict/'+f for f in FILES}:continue
            name=member.name[5:]
            if not member.isfile() or member.size>LIMIT or name in files:raise ValueError('archive member')
            files[name]=tar.extractfile(member).read(member.size+1)
            if len(files[name])!=member.size:raise ValueError('member size')
    if set(files)!=set(FILES) or sum(map(len,files.values()))>100*1024**2:raise ValueError('archive coverage')
    if any(b'WordNet 3.0 Copyright 2006 by Princeton University' not in b[:4096] for k,b in files.items() if k!='index.sense'):
        raise ValueError('license/version')
    return files,meta(raw)

def corpus(raw):
    if b'<!' in raw.upper():raise ValueError('unsafe XML')
    root=ET.fromstring(raw)
    if root.tag!='corpus' or root.get('lang',root.get('language'))!='en':raise ValueError('corpus root')
    seen=set()
    rows=[]; sentence_hashes=set(); counts=Counter()
    def unique(node,tag):
        ident=node.get('id')
        if node.tag!=tag or not ident or ident in seen:raise ValueError('unexpected or duplicate ID')
        seen.add(ident);counts[tag]+=1
        return ident
    for doc in root:
        did=unique(doc,'text')
        for sentence in doc:
            sid=unique(sentence,'sentence')
            if not len(sentence):raise ValueError('empty sentence')
            parts=[]
            for w in sentence:
                if w.tag not in ('wf','instance') or len(w) or not w.text or not w.text.strip() or not w.get('lemma') or not w.get('pos'):raise ValueError('token structure')
                parts.append(w.text)
                if w.tag=='instance':unique(w,'instance')
            t=tokens(' '.join(parts)); h=digest(' '.join(t).encode())
            sentence_hashes.add(h)
            for i,w in enumerate(sentence):
                if w.tag=='instance':
                    rows.append((did,sid,w.get('id'),w.get('lemma').lower(),w.get('pos'),h,t,i))
    return rows,counts,sentence_hashes

def menus(files,targets):
    out={}
    for coll,pos in [('noun','n'),('verb','v')]:
        for line in files['index.'+coll].decode('ascii').splitlines():
            if not line or line.startswith(' '):continue
            f=line.split();key=(f[0],pos)
            if key not in targets:continue
            n,p=int(f[2]),int(f[3]);offsets=list(map(int,f[6+p:]))
            if key in out or f[1]!=pos or len(offsets)!=n or len(set(offsets))!=n or int(f[4+p])!=n:raise ValueError('menu index')
            out[key]={o:line_at(files['data.'+coll],o,key[0],pos) for o in offsets}
    independent={}
    for line in files['index.sense'].decode('ascii').splitlines():
        k,o,*_=line.split();lemma,kind=k.split('%',1)
        pos={'1':'n','2':'v'}.get(kind[0]);key=(lemma,pos)
        if key in targets:independent.setdefault(key,set()).add(int(o))
    if any(set(out.get(k,{}))!=independent.get(k,set()) for k in targets):raise ValueError('sense index mismatch')
    return out

def build(folder,reverse=False):
    files,archive=dictionary(folder/'wn.tar.gz')
    license=bounded(folder/'LICENSE.txt')
    if not license.startswith(b'Attribution-NonCommercial 4.0 International'):raise ValueError('source license')
    inputs={n:bounded(folder/(n+'.data.xml')) for n in NAMES}
    parsed={n:corpus(b) for n,b in inputs.items()}
    posmap={'NOUN':'n','VERB':'v'}
    targets={(r[3],posmap[r[4]]) for rows,_,_ in parsed.values() for r in rows if r[4] in posmap}
    inventory=menus(files,targets)
    menu_digest=digest(json.dumps(sorted((l,p,sorted(inventory.get((l,p),{}))) for l,p in targets),separators=(',',':')).encode())
    overlap=parsed[NAMES[0]][2]&parsed[NAMES[1]][2]
    summary={};eligible=[]
    for n,(rows,counts,hashes) in parsed.items():
        c=Counter(); docs=set()
        for did,sid,i,lemma,pos,h,t,offset in reversed(rows) if reverse else rows:
            if pos not in posmap:continue
            c['noun_verb']+=1
            cand=inventory.get((lemma,posmap[pos]),{})
            c['menu_missing']+=not cand;c['monosemous']+=len(cand)==1
            full=sum(contains(tokens(g),t) for g in cand.values())
            prefix=sum(contains(tokens(g.split('"',1)[0]),t) for g in cand.values())
            c['full_exposed']+=bool(full);c['prefix_exposed']+=bool(prefix)
            if len(cand)<2 or full or prefix or h in overlap:continue
            c['eligible']+=1;docs.add(did)
            if n=='ALLamended':
                eligible.append((did,lemma,h,i,{'id':i,'source_sha256':digest(inputs[n]),'sentence_sha256':h,'target_sha256':digest((str(offset)+'|'+lemma+'|'+pos).encode()),'candidate_count':len(cand),'full_exposed':full,'prefix_exposed':prefix}))
        summary[n]={**dict(counts),**{k:c[k] for k in ('noun_verb','menu_missing','monosemous','full_exposed','prefix_exposed','eligible')},'eligible_documents':len(docs),'unique_sentence_hashes':len(hashes)}
    # Necessary bound established before selecting any row. Never weaken frozen quota.
    cohort=[]
    if summary['ALLamended']['eligible_documents']>=32:
        used_d=set();used_l=set();used_h=set()
        for d,l,h,i,r in sorted(eligible,key=lambda v:(digest(v[0].encode()),digest(v[3].encode()))):
            if d in used_d or l in used_l or h in used_h:continue
            cohort.append(r);used_d.add(d);used_l.add(l);used_h.add(h)
            if len(cohort)==32:break
    admitted=len(cohort)==32
    return {'inputs':{n:meta(b) for n,b in inputs.items()},'license':meta(license),'archive':archive,'members':{k:meta(v) for k,v in files.items()},'summary':summary,'menu_sha256':menu_digest,'cross_corpus_sentence_hash_overlap':len(overlap),'qualification':cohort if admitted else [],'qualification_admitted':admitted}

if __name__=='__main__':
    Path(sys.argv[2]).write_text(json.dumps(build(Path(sys.argv[1]),'--reverse' in sys.argv),sort_keys=True,indent=2)+'\n')
