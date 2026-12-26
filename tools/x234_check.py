"""Apply preregistered transfer gate to the output of the unchanged recovery adapter."""
import json,pathlib,sys

def check(path):
    result=json.loads(path.read_text());counts=result['counts']
    unconfirmed=counts['eligible']-counts['old_strict']
    result['gates']['newly_confirmed_10pct']=(10*counts['new_confirmed']>=unconfirmed) if unconfirmed else None
    result['previously_unconfirmed']=unconfirmed
    result['gate_pass']=all(v is True for v in result['gates'].values())
    path.write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':check(pathlib.Path(sys.argv[1]))
