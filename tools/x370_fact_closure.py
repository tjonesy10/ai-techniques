"""FactConsolidation typed current-state evidence closure. No reference labels in extraction or ranking."""
from __future__ import annotations
import argparse,collections,hashlib,json,math,re,time,unicodedata
from pathlib import Path
import pyarrow.parquet as pq
PIN="7ea066982b140a19337e17e60d45d4076e042faf"
SHA="24d5c3f09ce0ce15625cb9f8a98f44f0d864ca6c94d7b4ad04eb697ca3a5ff45"
PTR="a9af91839926e5e53984fcab1f00232b6117299b"
PREFIX=(
 ("author","The author of "," is "),("director","The director of "," is "),("ceo","The chief executive officer of "," is "),
 ("chair","The chairperson of "," is "),("university","The univeristy where "," was educated is "),
 ("university","The university where "," was educated is "),("capital","The capital of "," is "),
 ("headquarters","The headquarters of "," is located in the city of "),("head_state","The name of the current head of state in "," is "),
 ("head_government","The name of the current head of the "," government is "),("official_language","The official language of "," is "),
 ("broadcaster","The origianl broadcaster of "," is "),("broadcaster","The original broadcaster of "," is "),
 ("producer","The company that produced "," is "),("music","The type of music that "," plays is "),
 ("prime_minister","The Prime Minister of "," is "),
)
INFIX=(
 ("birth"," was born in the city of "),("death"," died in the city of "),("work"," worked in the city of "),
 ("position"," plays the position of "),("sport"," is associated with the sport of "),("continent"," is located in the continent of "),
 ("citizenship"," is a citizen of "),("religion"," is affiliated with the religion of "),("spouse"," is married to "),
 ("founded_city"," was founded in the city of "),("founder"," was founded by "),("creator"," was created by "),
 ("developer"," was developed by "),("performer"," was performed by "),("language"," speaks the language of "),
 ("famous"," is famous for "),("employer"," is employed by "),
 ("origin"," was created in the country of "),("child","'s child is "),("occupation"," works in the field of "),("written_language"," was written in the language of "),
)
def sha(x):return hashlib.sha256(x.encode() if isinstance(x,str) else x).hexdigest()
def norm(s):return " ".join(unicodedata.normalize("NFKC",s).casefold().split())
def parse(line):
    match=re.fullmatch(r"(\d+)\. (.+)\.",line)
    if not match:return None
    pos,s=match.groups();out=[]
    for rel,prefix,sep in PREFIX:
        if s.startswith(prefix) and s[len(prefix):].count(sep)==1:
            a,b=s[len(prefix):].split(sep);out.append((rel,a,b))
    for rel,sep in INFIX:
        if s.count(sep)==1:
            a,b=s.split(sep);out.append((rel,a,b))
    parsed=[(r,norm(a),norm(b)) for r,a,b in out if a and b]
    if len(set(parsed))!=1:return None
    r,a,b=parsed[0];return int(pos),a,r,b
def load(path,labels=False):
    raw=(path/"conflict.parquet").read_bytes();p=(path/"lfs-pointer.txt").read_bytes()
    assert len(raw)==1491588 and sha(raw)==SHA and hashlib.sha1(f"blob {len(p)}\0".encode()+p).hexdigest()==PTR
    assert f"oid sha256:{SHA}" in p.decode()
    cols=["context","questions","metadata"]+(["answers"] if labels else [])
    d=pq.read_table(path/"conflict.parquet",columns=cols).to_pylist()
    assert len(d)==8 and all(len(r["questions"])==100 for r in d)
    return d
