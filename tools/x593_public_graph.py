import json,hashlib,urllib.request,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.x592_contracts import FIELDS,digest
from tools.x591_causalds import REV,strict_json,NoRedirect
Path(sys.argv[1]).mkdir(parents=True,exist_ok=True)
a=json.load(open('runs/X592-dev-001/manifest.json'));b=json.load(open('runs/X591-dev-001/manifest.json'))
items={x['scene_id']:x for x in a['items'] if x['graph_candidate']}
for r in b['receipts']+a['receipts']:
 sid=next((s for s in items if '/'+s+'/' in r['path']),None)
 if not sid:continue
 url='https://raw.githubusercontent.com/andleb/CausalDS/'+REV+'/'+r['path']
 with urllib.request.build_opener(NoRedirect()).open(url,timeout=20) as f:
  assert f.geturl()==url
  raw=f.read(r['size']+1)
 assert hashlib.sha256(raw).hexdigest()==r['sha256'] and hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==r.get('git_blob',r.get('sha')) and len(raw)==r['size']
 name=r['path'].split('/')[-1]
 if name=='tasks.json':
  t=[t for t in strict_json(raw)['tasks'] if t['task_id']==items[sid]['task_id']]
  assert len(t)==1 and digest({k:t[0][k] for k in FIELDS})==items[sid]['task_digest']
  raw=json.dumps({k:t[0][k] for k in ('prompt','response_schema','inputs')},indent=2).encode()
 Path(sys.argv[1],sid+'-'+name).write_bytes(raw)
