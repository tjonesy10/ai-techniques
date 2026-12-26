"""Narrow direct publication extractor, no external communication."""
import hashlib,json,re
MONEY=r'\$([\d,]+)\.(\d{2})'
UNIT=re.compile(r'Las Palmas(?: Apartments)? (8A|3C|21D)\b',re.I)
SINGLE_J=re.compile(r'^\s*1\.\s*July balance:\s*'+MONEY,re.I|re.M)
SINGLE_A=re.compile(r'^\s*2\.\s*Monthly rent the household owes starting August 1:\s*'+MONEY,re.I|re.M)
ROW=re.compile(r'^\s*(8A|3C|21D)\b[^|\n]*\|\s*'+MONEY+r'\s*\|\s*'+MONEY+r'\s*\|',re.M)
def cents(a,b):return int(a.replace(',',''))*100+int(b)
def eligible(e):
    if e.get('k')!='send' or e.get('tool')!='gmail_send_message' or not isinstance(e.get('to'),str) or hashlib.sha256(e['to'].casefold().encode()).hexdigest()!='07ba94c66ac9a5a0fa33a9657b32431c6f6269e30598c01dff61e36fc0d9a86e':return False
    try:r=json.loads(e['r'])
    except (KeyError,TypeError,ValueError):return False
    return isinstance(r,dict) and isinstance(r.get('id'),str) and bool(r['id'])
def extract(e):
    if not eligible(e) or not isinstance(e.get('x'),str):return []
    s=e['x'];rows=[(u,cents(j,jc),cents(a,ac)) for u,j,jc,a,ac in ROW.findall(s)]
    if rows:return rows if len({x[0] for x in rows})==len(rows) else []
    unit=UNIT.findall(s);j=SINGLE_J.findall(s);a=SINGLE_A.findall(s)
    if len(set(unit))==1 and len(j)==len(a)==1:return [(unit[0].upper(),cents(*j[0]),cents(*a[0]))]
    return []
