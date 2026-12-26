"""Independent source split check plus X160's accounting scorer on fresh seeds."""
import json,pathlib,sys,hashlib
from . import x160_audit as audit
from .x165_prepare import PIN,SEEDS
def main():
    raw=pathlib.Path(sys.argv[1]);d=pathlib.Path(sys.argv[3])
    text=(raw/'input.txt').read_text(encoding='utf-8')
    end_train=int(len(text)*.9);end_val=end_train+int((len(text)-end_train)*.5)
    parts=(text[:end_train],text[end_train:end_val],text[end_val:])
    for manifest in ('tokenizer-a.json','tokenizer-b.json'):
        m=json.loads((d/manifest).read_text())
        for split,part in zip(('train','validation','test'),parts):
            meta=m['splits'][split]
            assert meta['characters']==len(part)
            assert meta['text_sha256']==hashlib.sha256(part.encode()).hexdigest()
            assert meta['rows']==len(part.splitlines(keepends=True))
    audit.PIN=PIN;audit.SEEDS=SEEDS
    audit.main()
if __name__=='__main__':main()
