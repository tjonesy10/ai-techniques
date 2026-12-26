"""Label-to-value binding, distinct from source ID and outcome authorization."""
import collections,re
from tools.x238_extract import eligible
UNIT=re.compile(r'\b(8A|3C|21D)\b',re.I)
MONEY=re.compile(r'\$\s*([\d,]+)(?:\.(\d{2}))?')
JULY=re.compile(r'\bjuly\b[^$;|\n]{0,55}\b(?:balance|due|owed|outstanding)\b|\bjuly\s*:',re.I)
AUG=re.compile(r'\baugust\b[^$;|\n]{0,55}\b(?:rent|share|due|amount)\b|\b(?:monthly|lease)\s+(?:lease\s+)?rent\b[^$;|\n]{0,60}\baugust\b|\baugust\s*:',re.I)
UNSAFE=re.compile(r'\b(?:if|whether|hypothetical|previously|originally|previous|original|old|wrong|not)\b|\?',re.I)
def value(m):return int(m.group(1).replace(',',''))*100+int(m.group(2) or '0')
def units(s):return {u.upper() for u in UNIT.findall(s)}
def role(s):
    j=bool(JULY.search(s));a=bool(AUG.search(s));return 'j' if j and not a else 'a' if a and not j else None
def extract_text(s):
    if not isinstance(s,str):return []
    facts=collections.defaultdict(lambda:collections.defaultdict(set));u=None;columns=None
    for raw in s.splitlines():
        line=raw.replace('**','').strip()
        if not line:continue
        if '|' in line:
            cells=[x.strip() for x in line.strip('|').split('|')];roles=[role(x) for x in cells]
            if 'j' in roles and 'a' in roles and not MONEY.search(line):
                columns={r:roles.index(r) for r in ('j','a')};continue
            if columns and len(cells)>max(columns.values()):
                ids=units(' '.join(x for i,x in enumerate(cells) if i not in columns.values()))
                j=MONEY.fullmatch(cells[columns['j']]);a=MONEY.fullmatch(cells[columns['a']])
                if len(ids)==1 and j and a:
                    v=next(iter(ids));facts[v]['j'].add(value(j));facts[v]['a'].add(value(a));continue
        ids=units(line)
        if len(ids)>1:u=None;continue
        if len(ids)==1:
            # unit on a clear heading or explicitly labelled amount line;
            # a prose reference does not reset previous unit.
            if (len(line)<=115 and not MONEY.search(line) and not UNSAFE.search(line) and not re.search(r'\b(?:will|please|already|sent|send|figures|notice)\b',line,re.I)) or (MONEY.search(line) and role(line) is not None) or (MONEY.search(line) and JULY.search(line) and AUG.search(line)):
                u=next(iter(ids))
            else:
                u=None
        if not u:continue
        # Split role clauses before searching. For prose rows with both roles,
        # each numeric candidate is governed by the nearest preceding label.
        for clause in re.split(r'[;|]',line):
            if UNSAFE.search(clause.split('$',1)[0]):continue
            money=list(MONEY.finditer(clause))
            if not money:continue
            start=0
            for m in money:
                lead=clause[start:m.start()];start=m.end()
                r=role(lead)
                if r and not UNSAFE.search(lead):facts[u][r].add(value(m))
    return sorted((u,next(iter(d['j'])),next(iter(d['a']))) for u,d in facts.items() if len(d['j'])==len(d['a'])==1)
def extract(e):return extract_text(e.get('x')) if eligible(e) else []
