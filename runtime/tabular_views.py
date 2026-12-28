"""Versioned, non-lossy views of mixed source columns for schema_reports.

Only the trusted source adapter may call install. View identities do not depend
on observed values; otherwise a new nonnumeric cell could silently change the
meaning of an already approved plan.
"""
import re
import unicodedata
from runtime import schema_reports as reports
from runtime.persistent_worker import hash_of

POLICY="raw-nfkc-lower-space-ascii-int-v1"
VIEWS=("raw","text","int")

def view_id(column,view):
    if not reports.string(column,96) or view not in VIEWS:
        raise ValueError("invalid column/view")
    return f"{view}:{column}"

def normalized(value):
    return " ".join(unicodedata.normalize("NFKC",value).lower().split())

def strict_integer(value):
    if not re.fullmatch(r"[+-]?[0-9]+",value):
        return None
    n=int(value)
    return n if reports.integer(n) else None

def expand(table,columns,rows):
    """Columns are trusted [stable_id, display_label] pairs, in source order.

    Cells must be exact source strings (including empty strings) or None.
    Raw strings remain unchanged. Text and integer views are explicitly
    different fields. Empty normalized text and invalid integers are null.
    No unit stripping, rounding, placeholder replacement or guessed decimals.
    """
    if not reports.string(table,128) or type(columns) is not list or not 1<=len(columns)<=21:
        raise ValueError("invalid table or column count")
    if not all(type(c) is list and len(c)==2 and reports.string(c[0],96) and type(c[1]) is str and len(c[1])<=1000 for c in columns):
        raise ValueError("invalid source column")
    if len({c[0] for c in columns})!=len(columns):
        raise ValueError("duplicate column")
    if type(rows) is not list or len(rows)>reports.MAX_ROWS:
        raise ValueError("invalid source rows")
    # Table name is a digest of the schema declaration and view semantics,
    # not inferred row content. Labels are bound to avoid ambiguous rename.
    schema=dict(table=hash_of([POLICY,table,columns]),columns=[
        [view_id(column,view),"int" if view=="int" else "text"]
        for column,_ in columns for view in VIEWS])
    out=[]
    for row in rows:
        if type(row) is not list or len(row)!=len(columns):
            raise ValueError("invalid source row")
        cells=[]
        for raw in row:
            if raw is None:
                cells.extend([None,None,None]);continue
            if type(raw) is not str or len(raw)>1000:
                raise ValueError("invalid source cell")
            text=normalized(raw)
            if len(text)>1000:
                raise ValueError("normalized cell exceeds bound")
            cells.extend([raw,text or None,strict_integer(text)])
        out.append(cells)
    if not reports.schema_ok(schema) or not reports.rows_ok(schema,out):
        raise ValueError("invalid derived view")
    return schema,out

def install(path,version,table,columns,rows):
    """Source digest includes raw cells, all typed views and policy identity."""
    schema,projected=expand(table,columns,rows)
    return reports.install(path,version,schema,projected)
