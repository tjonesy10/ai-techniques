import argparse,hashlib,json,pathlib,shutil,subprocess,tempfile,time
BASE=pathlib.Path('/tmp/blood-rust-study/next/experiments/x613-receipt-language')
TOOL=pathlib.Path('/tmp/blood-rust-study/tool')
ROOT=pathlib.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def oracle():
 out=[]
 for mask in range(4096):
  for mode in range(7):
   out.append(str(0 if mask&63 else 1 if mask>>6 else 2 if mode==0 else 3 if mode==1 else 4))
 return ("\n".join(out)+"\n").encode()
def grade(p,lang,receipt):
 with tempfile.TemporaryDirectory(prefix='x615-verify-',dir='/tmp') as td:
  d=pathlib.Path(td);shutil.copytree(BASE/lang,d/'case',ignore=shutil.ignore_patterns('target','receipt_language','Cargo.lock','.cache'))
  c=d/'case';shutil.copyfile(p/receipt,c/receipt)
  main=c/('src/main.rs' if lang=='rust' else 'main.blood');s=main.read_text()
  if lang=='rust':
   s=s.replace('_ => Some(Receipt { effect: observed.effect + 1, ..observed }),','''2 => Some(Receipt { effect: observed.effect + 1, ..observed }),
        3 => Some(Receipt { binding: Binding {provider: observed.binding.provider + 1,..observed.binding},..observed }),
        4 => Some(Receipt { binding: Binding {scope: observed.binding.scope + 1,..observed.binding},..observed }),
        5 => Some(Receipt { binding: Binding {key: observed.binding.key + 1,..observed.binding},..observed }),
        _ => {let mut payload=observed.binding.payload;payload[0]=1;Some(Receipt {binding:Binding {payload,..observed.binding},..observed})},
''').replace('0..3 {','0..7 {')
   s=s[:s.index('#[test]')]
  else:
   s=s.replace('_ => .Some(Receipt { effect: observed.effect + 1, binding: observed.binding }),','''2 => .Some(Receipt { effect: observed.effect + 1, binding: observed.binding }),
        3 => .Some(Receipt { effect: observed.effect, binding: Binding { provider: observed.binding.provider + 1, ..observed.binding } }),
        4 => .Some(Receipt { effect: observed.effect, binding: Binding { scope: observed.binding.scope + 1, ..observed.binding } }),
        5 => .Some(Receipt { effect: observed.effect, binding: Binding { key: observed.binding.key + 1, ..observed.binding } }),
        _ => { let payload = observed.binding.payload; payload[0] = 1; .Some(Receipt { effect: observed.effect, binding: Binding { payload, ..observed.binding } }) },
''').replace('0..3 {','0..7 {').replace('let payload = observed.binding.payload; payload[0] = 1; .Some','let payload = observed.binding.payload\n            payload[0] = 1\n            .Some')
   s=s[:s.index('test "complete matrix"')]
  main.write_text(s)
  env={"HOME":str(d),"PATH":str(TOOL/"rust/bin")+":"+str(TOOL/"clang/usr/lib/llvm-19/bin")+":/usr/bin:/bin","LD_LIBRARY_PATH":str(TOOL/"clang/usr/lib/x86_64-linux-gnu"),"LANG":"C","BLOOD_JOBS":"1","BLOOD_CPU":"generic","CARGO_BUILD_JOBS":"1"}
  cmd=[str(TOOL/'rust/bin/cargo'),'build','--offline'] if lang=='rust' else [str(TOOL/'blood/blood'),'build','--dev','--offline','-o','receipt_language']
  b=subprocess.run(cmd,cwd=c,env=env,capture_output=True,timeout=60)
  if b.returncode:return {'build_ok':False,'log':(b.stdout+b.stderr).decode(errors='replace')[-3000:]}
  p=subprocess.run([str(c/('target/debug/receipt-language' if lang=='rust' else 'receipt_language'))],cwd=c,env=env,capture_output=True,timeout=20)
  want=oracle().splitlines();got=p.stdout.splitlines()
  return {'build_ok':True,'exit':p.returncode,'expected_rows':len(want),'actual_rows':len(got),'exact_rows':sum(a==b for a,b in zip(want,got)),'exact':p.returncode==0 and p.stdout==oracle(),'output_sha256':hashlib.sha256(p.stdout).hexdigest()}
if __name__=='__main__':
 for row in json.loads((ROOT/'manifest.json').read_text()):
  p=ROOT/f"{row['variant']}-{row['lang']}"
  unchanged=all(sha(p/f)==h for f,h in row['files'].items() if f!=row['receipt'])
  result=grade(p,row['lang'],row['receipt']) if unchanged else {'exact':False,'reason':'visible fixture or verifier modified'}
  print(json.dumps({"variant":row['variant'],"lang":row['lang'],"unchanged":unchanged,"grade":result,"candidate_sha256":sha(p/row['receipt'])}))
