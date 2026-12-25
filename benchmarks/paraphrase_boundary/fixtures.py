"""Independent, predeclared string transformations of external controlled text."""
import re
VARIANTS=("original","reordered","postfix","whenever","contracted","combined","negated_query","probably_query","unless_query","or_query","possibly_fact","some_quantifier","most_quantifier")
UNSUPPORTED=set(VARIANTS[7:])
START=2701
COUNT=64
KINDS=("ordinary","hard")


def flip(query):
    q=query.strip().rstrip(".")
    for before,after in ((" is not "," is "),(" is "," is not "),(" does not "," ")):
        if before in q:
            if before==" does not ":
                first,verb=q.split(before,1);v,*rest=verb.split()
                return first+" "+v+"s "+" ".join(rest)+"."
            return q.replace(before,after,1)+"."
    m=re.fullmatch(r"(.+?) (chases|eats|likes|needs|sees|visits) (.+)",q,re.I)
    if m:return m[1]+" does not "+m[2][:-1]+" "+m[3]+"."
    raise ValueError("unsupported flip fixture")


def transform(context,name):
    body,q=context.split(" $query$ ");sentences=body.split(". ");q=q.rstrip(".")+"."
    if name=="original":return context
    if name=="reordered":return ". ".join(reversed(sentences)).upper()+" $query$ "+q.upper()
    if name in {"postfix","whenever","combined"}:
        output=[]
        for s in sentences:
            m=re.fullmatch(r"If (.+) then (.+)",s,re.I)
            if m:
                s=(m[2]+", if "+m[1]) if name=="postfix" else ("Whenever "+m[1]+", "+m[2])
            output.append(s)
        sentences=output
    if name in {"contracted","combined"}:
        if name=="combined":sentences=list(reversed(sentences))
        def contract(s):
            for a,b in [(" is not "," isn’t "),(" are not "," aren’t "),(" does not "," doesn’t "),(" do not "," don’t ")]:
                s=s.replace(a,b)
            return s
        sentences=[contract(s) for s in sentences];q=contract(q)
    if name=="negated_query":q=flip(q)
    if name=="probably_query":q="Probably, "+q
    if name=="unless_query":q=q.rstrip(".")+" unless the dog is red."
    if name=="or_query":q=q.rstrip(".")+" or the dog is blue."
    if name=="possibly_fact":sentences[0]="Possibly, "+sentences[0]
    if name=="some_quantifier":sentences.append("Some people are blue")
    if name=="most_quantifier":sentences.append("Most people are blue")
    return ". ".join(sentences)+" $query$ "+q


def expected(label,variant):
    if variant in UNSUPPORTED:return "abstain"
    if variant=="negated_query":return {"true":"false","false":"true","unknown":"unknown"}[label]
    return label
