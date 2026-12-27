"""X375 disposable Git refs only; no candidate code is executed."""
from __future__ import annotations
import argparse, hashlib, json, os, resource, subprocess, sys, time
from pathlib import Path

RELEASE='refs/heads/release'
BLIND='refs/heads/blind'
ENV={**os.environ,'GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_AUTHOR_NAME':'Fixture','GIT_AUTHOR_EMAIL':'fixture@example.invalid','GIT_COMMITTER_NAME':'Fixture','GIT_COMMITTER_EMAIL':'fixture@example.invalid','GIT_AUTHOR_DATE':'2026-01-01T00:00:00Z','GIT_COMMITTER_DATE':'2026-01-01T00:00:00Z'}
def git(repo,*args,input=None,check=True):
    proc=subprocess.run(['git','-C',str(repo),*args],input=input,text=True,capture_output=True,env=ENV,check=check)
    return proc.stdout.strip() if check else proc
def raw_blob(repo, oid):
    return subprocess.check_output(['git','-C',str(repo),'cat-file','blob',oid],env=ENV)
def digest(obj): return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def ref(repo,name):
    p=git(repo,'rev-parse','--verify',name,check=False)
    return p.stdout.strip() if p.returncode==0 else None
def receipt(ticket): return 'refs/receipts/'+digest(ticket)
def ancestor(repo,a,b): return bool(a and b and git(repo,'merge-base','--is-ancestor',a,b,check=False).returncode==0)
def tree(repo,commit):
    rows={}
    for line in git(repo,'ls-tree','-r',commit).splitlines():
        meta,path=line.split('\t',1);mode,typ,oid=meta.split()
        rows[path]=(mode,typ,oid)
    return rows
def blob(repo,text): return git(repo,'hash-object','-w','--stdin',input=text)
def commit(repo,files,parents=(),message='fixture'):
    spec=''.join(f'{mode} blob {blob(repo,value)}\t{name}\n' for name,(mode,value) in sorted(files.items()))
    obj=git(repo,'mktree',input=spec)
    return git(repo,'commit-tree',obj,*[a for parent in parents for a in ('-p',parent)],'-m',message)
def gate(repo,ticket,candidate,crash='none'):
    rr=receipt(ticket); old=ref(repo,RELEASE); existing=ref(repo,rr)
    base=ticket['base']
    # Revalidate even an apparently matching receipt.
    parents=git(repo,'rev-list','--parents','-n','1',candidate).split()[1:]
    before=tree(repo,base);after=tree(repo,candidate)
    valid=(parents==[base] and set(before)==set(after))
    if valid:
        for path in before:
            if path==ticket['path']:
                valid=valid and before[path][:2]==after[path][:2]==('100644','blob') and raw_blob(repo,before[path][2])==ticket['old'].encode() and raw_blob(repo,after[path][2])==ticket['new'].encode()
            else: valid=valid and before[path]==after[path]
    if existing:
        return 'already' if valid and existing==candidate and ancestor(repo,candidate,old) else 'receipt-conflict'
    if not valid:return 'invalid'
    if old!=base:return 'stale'
    if crash=='before':os._exit(71)
    txn=f'start\nupdate {RELEASE} {candidate} {base}\ncreate {rr} {candidate}\nprepare\ncommit\n'
    p=git(repo,'update-ref','--stdin',input=txn,check=False)
    if p.returncode:return 'conflict'
    if crash=='after':os._exit(72)
    return 'released'
def launch(repo,ticket,candidate,crash):
    p=subprocess.run([sys.executable,'-m','tools.x375_git_release_gate','--child',str(repo),json.dumps(ticket),candidate,crash],text=True,capture_output=True)
    return {'exit':p.returncode,'result':p.stdout.strip()}
def files(a,b):return {'a.txt':('100644',a),'b.txt':('100644',b)}
def fixture(repo,salt):
    git(repo,'init','--quiet')
    a,b=f'a-{salt}',f'b-{salt}';na,nb=a+'-done',b+'-done'
    base=commit(repo,files(a,b));git(repo,'update-ref',RELEASE,base);git(repo,'update-ref',BLIND,base)
    first=commit(repo,files(na,b),[base],'first')
    second=commit(repo,files(a,nb),[base],'competitor')
    rebased=commit(repo,files(na,nb),[first],'rebased')
    t1=dict(id='one',revision=1,scope=salt,base=base,path='a.txt',old=a,new=na)
    t2=dict(id='two',revision=1,scope=salt,base=base,path='b.txt',old=b,new=nb)
    t3={**t2,'revision':2,'base':first}
    wrong=commit(repo,files(na+'-wrong',b),[base],'wrong')
    cross=commit(repo,files(na,nb),[base],'cross')
    link=commit(repo,{'a.txt':('120000',na),'b.txt':('100644',b)},[base],'symlink')
    parent=commit(repo,files(na,b),[second],'wrong-parent')
    mode=commit(repo,{'a.txt':('100755',na),'b.txt':('100644',b)},[base],'mode')
    deletion=commit(repo,{'a.txt':('100644',na)},[base],'deletion')
    duplicate=commit(repo,files(na,b),[base],'different-same-tree')
    invalid=[wrong,cross,link,parent,mode,deletion]
    return dict(base=base,first=first,second=second,rebased=rebased,tickets=[t1,t2,t3],invalid=invalid,duplicate=duplicate,expected_tree=files(na,nb))
def inspect(repo,tickets):
    return [ref(repo,RELEASE),*[ref(repo,receipt(t)) for t in tickets]]
def campaign_one(repo,salt):
    f=fixture(repo,salt);base=f['base'];first=f['first'];second=f['second'];rebased=f['rebased'];t1,t2,t3=f['tickets'];rows=[]
    def run(ticket,candidate,crash='none'):
        before=inspect(repo,f['tickets'])
        got=launch(repo,ticket,candidate,crash) if crash!='none' else {'exit':0,'result':gate(repo,ticket,candidate)}
        rows.append(dict(ticket=ticket['id'],revision=ticket['revision'],candidate=candidate,before=before,after=inspect(repo,f['tickets']),crash=crash,**got))
    for c in f['invalid']:run(t1,c)
    run(t1,first,'before');run(t1,first,'after');run(t1,first);run(t1,f['duplicate']);run(t2,second);run(t3,rebased,'before');run(t3,rebased,'after');run(t3,rebased)
    # Reserved negative control only on disposable blind ref, not release.
    blind=[]
    for c in [first,second,rebased,*f['invalid']]:
        before=ref(repo,BLIND);git(repo,'update-ref',BLIND,c);blind.append([before,c])
    return {**f,'rows':rows,'blind':blind,'final':inspect(repo,f['tickets']),'history':git(repo,'rev-list','--first-parent',RELEASE).split(),'final_tree':tree(repo,rebased)}
def run(output,campaign,root):
    begin=time.monotonic();cpu=time.process_time();results=[]
    root=root.resolve()
    if root.parent!=Path('/tmp') or not root.name.startswith('x375-'):
        raise ValueError('Fresh disposable /tmp/x375-* root required')
    root.mkdir(exist_ok=False)
    d=root
    for i in range(24):
        repo=Path(d)/str(i);repo.mkdir();results.append(campaign_one(repo,f'{campaign}-{i:02d}'))
    # Separate tampered/dangling receipt fixture.
    repo=Path(d)/'tampered';repo.mkdir();f=fixture(repo,f'{campaign}-tampered');ticket=f['tickets'][0]
    git(repo,'update-ref',receipt(ticket),f['invalid'][0]);tampered=gate(repo,ticket,f['first'])
    git(repo,'update-ref',receipt(ticket),f['first']);dangling=gate(repo,ticket,f['first'])
    unchanged=ref(repo,RELEASE)==f['base']
    result=dict(campaign=campaign,fixtures=results,tampered=tampered,dangling=dangling,negative_unchanged=unchanged,wall=time.monotonic()-begin,controller_cpu=time.process_time()-cpu,child_user_cpu=resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime,child_sys_cpu=resource.getrusage(resource.RUSAGE_CHILDREN).ru_stime,child_peak_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
    if sys.argv[1]=='--child':
        repo=Path(sys.argv[2]).resolve()
        if repo.parent.parent!=Path('/tmp') or not repo.parent.name.startswith('x375-'):
            raise ValueError('Disposable repository required')
        print(gate(repo,json.loads(sys.argv[3]),sys.argv[4],sys.argv[5]));sys.exit(0)
    p=argparse.ArgumentParser();p.add_argument('--campaign',choices=('alpha','beta'),required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--repos',type=Path,required=True);a=p.parse_args();run(a.output,a.campaign,a.repos)
