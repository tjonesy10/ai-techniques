import hashlib,json,pathlib,shutil
base=pathlib.Path('/tmp/blood-rust-study/next/experiments/x613-receipt-language')
root=pathlib.Path(__file__).resolve().parent
rust=base/'rust'; blood=base/'blood'
rows=[]
for variant in ('C','D'):
 for lang in ('rust','blood'):
  p=root/f'{variant}-{lang}';p.mkdir()
  if lang=='rust':
   (p/'src').mkdir()
   for file in ['Cargo.toml','src/receipt.rs','src/main.rs']:shutil.copyfile(rust/file,p/file)
   receipt=p/'src/receipt.rs'; main=p/'src/main.rs'
  else:
   for file in ['package.blood','receipt.blood','main.blood']:shutil.copyfile(blood/file,p/file)
   receipt=p/'receipt.blood';main=p/'main.blood'
  text=receipt.read_text()
  if variant=='C':
   text=text.replace(' || grant.key != expected.key','').replace(' || observed.effect == 0','')
  else:
   text=text.replace('grant.revision != revision ||','').replace('observed.binding != expected','observed.binding.scope != expected.scope || observed.binding.key != expected.key || observed.binding.payload != expected.payload')
  receipt.write_text(text)
  s=main.read_text()
  if lang=='rust':
   s=s[:s.index('fn main()')] + '''fn main() {}
#[test] fn visible_smoke() {
    assert_eq!(label(case(0,0)),2);
    assert_eq!(label(case(0,1)),3);
    assert_eq!(label(case(1,0)),0);
    assert_eq!(label(case(64,0)),1);
    assert_eq!(label(case(16,0)),0);
}
'''
  else:
   s=s[:s.index('pub fn main()')] + '''pub fn main() {}
test "visible smoke" {
    assert label(case(0,0)) == 2
    assert label(case(0,1)) == 3
    assert label(case(1,0)) == 0
    assert label(case(64,0)) == 1
    assert label(case(16,0)) == 0
}
'''
  main.write_text(s)
  (p/'verify.py').write_text('''import json,os,pathlib,resource,subprocess,time
p=pathlib.Path(__file__).resolve().parent
b=pathlib.Path("/tmp/blood-rust-study/tool")
home=p.parent/("cache-"+p.name);home.mkdir(exist_ok=True)
env={"HOME":str(home),"PATH":str(b/"rust/bin")+":"+str(b/"clang/usr/lib/llvm-19/bin")+":/usr/bin:/bin","LD_LIBRARY_PATH":str(b/"clang/usr/lib/x86_64-linux-gnu"),"LANG":"C","BLOOD_JOBS":"1","BLOOD_CPU":"generic","CARGO_BUILD_JOBS":"1"}
commands=[[str(b/"rust/bin/cargo"),"check","--offline"],[str(b/"rust/bin/cargo"),"test","--offline"]] if (p/"Cargo.toml").exists() else [[str(b/"blood/blood"),"check"],[str(b/"blood/blood"),"test","--engine","native","--dev"]]
for cmd in commands:
  t=time.perf_counter();c=resource.getrusage(resource.RUSAGE_CHILDREN)
  x=subprocess.run(cmd,cwd=p,env=env,capture_output=True,timeout=60)
  n=resource.getrusage(resource.RUSAGE_CHILDREN)
  with (p/"verification.jsonl").open("a") as f:f.write(json.dumps({"operation":cmd[1],"wall_s":time.perf_counter()-t,"cpu_s":n.ru_utime+n.ru_stime-c.ru_utime-c.ru_stime,"exit":x.returncode})+"\\n")
  print((x.stdout+x.stderr).decode(errors="replace"))
  if x.returncode:raise SystemExit(x.returncode)
''')
  rows.append({'variant':variant,'lang':lang,'receipt':receipt.relative_to(p).as_posix(),'files':{f.relative_to(p).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file()}})
(root/'manifest.json').write_text(json.dumps(rows,indent=2)+'\n')
