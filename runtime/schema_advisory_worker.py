"""Local read-only schema work, with independently confirmed dependency."""
import os
from runtime import cross_service_dependency as dep
from runtime.persistent_worker import hash_of,canon

KINDS={'minItems':list,'maxItems':list,'minLength':str,'maxLength':str,
       'minProperties':dict,'maxProperties':dict,'minimum':(int,float),'maximum':(int,float)}

def limited_valid(schema,instance):
    import math
    if type(schema) is not dict or len(schema)!=1:raise ValueError('schema')
    k,b=next(iter(schema.items()))
    if k not in KINDS:raise ValueError('keyword')
    numerical=k in ('minimum','maximum')
    if numerical:
        if type(b) not in (int,float) or not math.isfinite(b):raise ValueError('bound')
        if type(instance) not in (int,float):return True
        n=instance
    else:
        if type(b) is not int or b<0:raise ValueError('bound')
        if type(instance) is not KINDS[k]:return True
        n=len(instance)
    return n>=b if k.startswith('min') else n<=b

def publish(path,task,revision,slot,schema,instance,key,crash=None,*,validator=limited_valid):
    from jsonschema import Draft202012Validator
    with dep.transaction(path) as c:
        pair=dep.eligible(c,task,key)
        if pair is None:return 'held',None
        r,historical=pair
        if (historical or r['rev']!=revision or r['source']!=slot
                or r['value']!=hash_of(schema) or r['target']!='schema-report:'+hash_of(instance)):
            return 'held',None
        try:
            value=validator(schema,instance)
            if Draft202012Validator(schema).is_valid(instance)!=value:return 'held',None
        except (ValueError,TypeError,OverflowError):
            return 'held',None
        c.execute('''CREATE TABLE IF NOT EXISTS schema_verdict(task TEXT,rev INTEGER,body TEXT,PRIMARY KEY(task,rev))''')
        for op in ('UPDATE','DELETE'):
            c.execute(f"CREATE TRIGGER IF NOT EXISTS schema_verdict_{op} BEFORE {op} ON schema_verdict BEGIN SELECT RAISE(ABORT,'immutable verdict'); END")
        body=dict(dependency=r,instance=hash_of(instance),valid=value)
        receipt=dict(body,digest=hash_of(body))
        old=c.execute('SELECT body FROM schema_verdict WHERE task=? AND rev=?',(task,revision)).fetchone()
        if old:return ('reuse',receipt) if old==(canon(receipt),) else ('held',None)
        c.execute('INSERT INTO schema_verdict VALUES(?,?,?)',(task,revision,canon(receipt)))
        if crash=='before':os._exit(77)
    if crash=='after':os._exit(93)
    return 'publish',receipt
