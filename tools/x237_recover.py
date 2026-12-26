"""Conservative complete-member observation; no claim of full result validity."""
import json,re
MARK=re.compile(r'\s*… \[(?:[1-9]\d{0,2}(?:,\d{3})+|[1-9]\d*) more characters\]$')
DEC=json.JSONDecoder()
class Duplicate(ValueError):pass
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise Duplicate(k)
        d[k]=v
    return d
def full(s):
    if not isinstance(s,str):return None
    try:d=json.loads(s,object_pairs_hook=unique)
    except (ValueError,TypeError):return None
    return d if isinstance(d,dict) else None
def idval(d):
    v=d.get('id') if isinstance(d,dict) else None
    return v if isinstance(v,str) and v else None
def recover(s):
    d=full(s)
    if d is not None:return idval(d)
    if not isinstance(s,str):return None
    mark=MARK.search(s)
    if not mark:return None
    s=s[:mark.start()];n=len(s);i=0;seen=set();found=None
    def ws(i):
        while i<n and s[i].isspace():i+=1
        return i
    i=ws(i)
    if i>=n or s[i]!='{':return None
    i+=1;after_comma=False
    while True:
        i=ws(i)
        if i>=n:return found
        if s[i]=='}':
            if after_comma:return None
            return found if not s[i+1:].strip() else None
        if s[i]!='"':return None
        try:key,i=DEC.raw_decode(s,i)
        except ValueError:return found
        if key in seen:return None
        seen.add(key);i=ws(i)
        if i>=n:return found
        if s[i]!=':':return None
        i=ws(i+1)
        if i>=n:return found
        # If the visible value fails decoding, a cut may be inside it. Only
        # previously complete and terminated members remain observations.
        try:value,i=DEC.raw_decode(s,i)
        except ValueError:return found
        i=ws(i)
        if i>=n:return found
        if s[i] not in ',}':return None
        if key=='id':found=value if isinstance(value,str) and value else None
        if s[i]=='}':return found if not s[i+1:].strip() else None
        i+=1;after_comma=True
