"""Read-only cached controlled query responses, keyed by all current matching evidence."""
import collections,json,sqlite3
try:
    from .claim_expression import digest
    from .research_query import REFERENCE,FAMILY,query
except ImportError:
    from claim_expression import digest
    from research_query import REFERENCE,FAMILY,query

class ReferenceIndex:
    def __init__(self,points):
        self.points=points
        self.point={i.casefold():(i,digest(p)) for i,p in points.items()}
        self.alias=collections.defaultdict(list)
        for i,p in points.items():
            key=(p['experiment_id'].casefold(),p['label'].casefold())
            entry=(i,self.point[i.casefold()][1])
            self.alias[key+(None,)].append(entry)
            self.alias[key+(p['family'],)].append(entry)
        for bucket in self.alias.values():bucket.sort()
    def dependency(self,text):
        families=list(FAMILY.finditer(text));family=families[0].group(1) if len(families)==1 else None
        refs=[]
        for m in REFERENCE.finditer(text):
            if m.group(1):
                k=m.group(1).casefold()
                refs.append(['id',k,self.point.get(k)])
            else:
                exp,label=(m.group(2),m.group(3)) if m.group(2) else (m.group(5),m.group(4))
                k=(exp.casefold(),label.casefold(),family)
                refs.append(['alias',list(k),self.alias.get(k,[])])
        return digest(['controlled-query-v1',text,refs])
    def selected_key(self,text,output):
        # Deliberately insufficient comparison baseline: cannot detect new aliases or missing arrivals.
        ids=sorted(set(output['point_ids']+output['options']))
        return digest([text,[(i,self.point.get(i.casefold())) for i in ids]])

class QueryBoard:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS responses (text TEXT PRIMARY KEY, dependency TEXT NOT NULL, selected TEXT NOT NULL, created INTEGER NOT NULL, output TEXT NOT NULL)')
    def close(self):
        self.db.commit();self.db.close()
    def get(self,text,index,wave,policy='dependency'):
        current=index.dependency(text)
        previous=self.db.execute('SELECT dependency,selected,created,output FROM responses WHERE text=?',(text,)).fetchone()
        if previous:
            dep,selected,created,payload=previous;output=json.loads(payload)
            hit=dep==current if policy=='dependency' else selected==index.selected_key(text,output)
            if hit:
                return dict(hit=True,dependency=dep,current=current,created=created,output=output)
        output=query(text,index.points)
        self.db.execute('INSERT OR REPLACE INTO responses VALUES (?,?,?,?,?)',(text,current,index.selected_key(text,output),wave,json.dumps(output,sort_keys=True)))
        return dict(hit=False,dependency=current,current=current,created=wave,output=output)
