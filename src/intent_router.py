"""Read-only route candidates for one authorized, already-resolved memory key.
Natural language never establishes authorization or changes state.
"""
import re
from src.retraction import coarse

LABELS=("latest","prior","clarify")
DIRECT={
    "latest":(r"what is (?:the )?(?:current|latest|present) status",r"what is (?:the )?status (?:now|currently)",
              r"(?:show|give|tell) me (?:the )?(?:current|latest|present) status",r"current status",r"status now"),
    "prior":(r"what was (?:the )?(?:previous|prior|preceding) status",r"what was (?:the )?status before (?:the )?(?:last|latest) change",
             r"(?:show|give|tell) me (?:the )?(?:previous|prior|preceding) status",r"(?:previous|prior) status"),
}
def normalize(text):
    return " ".join(text.lower().strip().rstrip("?!.").split())

def direct(text):
    text=normalize(text)
    matches=[label for label,patterns in DIRECT.items() if any(re.fullmatch(p,text) for p in patterns)]
    return matches[0] if len(matches)==1 else "clarify"

def keywords(text):
    text=normalize(text)
    if re.search(r"\b(?:delete|change to|update|set|remove|since|tomorrow|yesterday|every|all|always|both|compare|ignore|not|except|unless)\b",text):
        return "clarify"
    latest=bool(re.search(r"\b(?:current|latest|now|currently|present|today)\b",text))
    prior=bool(re.search(r"\b(?:previous|prior|preceding|before|earlier|last change)\b",text))
    return "latest" if latest and not prior else "prior" if prior and not latest else "clarify"

def resolve(route,events,key):
    if route not in LABELS:raise ValueError("invalid route")
    if route=="clarify":return {"status":"clarify","value":None,"evidence":[]}
    q={"key":key,"allowed_keys":[key],"kind":"snapshot" if route=="latest" else "prior",
       "as_of":100,"known_through":100}
    return coarse(events,q)
