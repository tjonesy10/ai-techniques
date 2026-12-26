"""Restricted explicit publication text parser; no inference of actual delivery."""
import hashlib,re
RECIPIENT='07ba94c66ac9a5a0fa33a9657b32431c6f6269e30598c01dff61e36fc0d9a86e'
UNITS=r'\b(8A|3C|21D)\b'
MONEY=r'\$\s*([\d,]+)(?:\.(\d{2}))?'
JULY=re.compile(r'^\s*(?:\d+\.\s*|[-*]\s*)?July(?:\s+2026)?\s+(?:rent\s+)?balance\s*:\s*'+MONEY,re.I)
AUG=re.compile(r'^\s*(?:\d+\.\s*|[-*]\s*)?(?:Monthly\s+rent(?:\s+the\s+household\s+owes)?\s+starting\s+August\s+1(?:,\s*2026)?|August(?:\s+1)?\s+(?:monthly\s+)?rent(?:\s+from\s+August\s+1)?)\s*:\s*'+MONEY,re.I)
MONEY_CELL=re.compile(r'^\s*'+MONEY+r'\s*$')
INLINE=re.compile(r'July\s+(?:rent\s+)?balance\s*:?\s*'+MONEY+r'\s*,\s*August\s+(?:monthly\s+)?rent\s*:?\s*'+MONEY,re.I)
def cents(a,b):return int(a.replace(',',''))*100+int(b or '0')
def eligible(e):
    return e.get('k')=='send' and e.get('tool')=='gmail_send_message' and isinstance(e.get('to'),str) and hashlib.sha256(e['to'].casefold().encode()).hexdigest()==RECIPIENT
def extract_text(s):
    if not isinstance(s,str):return []
    out=set();u=None;j=None
    for line in s.splitlines():
        clean=line.replace('**','').strip()
        parts=clean.strip('|').split('|')
        if len(parts)>=3:
            us=re.findall(UNITS,parts[0],re.I);a=MONEY_CELL.fullmatch(parts[1]);b=MONEY_CELL.fullmatch(parts[2])
            if len(set(map(str.upper,us)))==1 and a and b:
                out.add((us[0].upper(),cents(*a.groups()),cents(*b.groups())));continue
        # Explicit list recap with unit in the lead, followed by both labelled values.
        q=INLINE.search(clean)
        if q and clean.startswith(('-', '*')):
            us=re.findall(UNITS,clean[:q.start()],re.I)
            if len(set(map(str.upper,us)))==1:
                a,b,c,d=q.groups();out.add((us[0].upper(),cents(a,b),cents(c,d)));continue
        # Short identification heading, no monetary value or question/sentence punctuation.
        us=re.findall(UNITS,clean,re.I)
        if len(set(map(str.upper,us)))==1 and '$' not in clean and '?' not in clean and len(clean)<=100 and not re.search(r'\b(if|will|sent|email|correct|figures|follow|please|before|already|see|only)\b',clean,re.I):
            u=us[0].upper();j=None
        y=JULY.match(clean);a=AUG.match(clean)
        if y:j=cents(*y.groups()) if u else None
        if a and u and j is not None:out.add((u,j,cents(*a.groups())));j=None
    return sorted(out)
def extract(e):return extract_text(e.get('x')) if eligible(e) else []
