"""Proposal adapter and conservative, independently implemented admissible grammar."""
import re

RULE = re.compile(r"Report (units|amount|count)(?: for (north|south))?\.")
def current(messages):
    latest=max(m[0] for m in messages)
    return latest,[m for m in messages if m[0]==latest]
def parse_current(messages):
    """None means unknown text; ask is a determinate missing/conflicting scope."""
    rev,active=current(messages)
    specs=[]
    for _,text in active:
        match=RULE.fullmatch(text)
        if match is None:
            return None
        metric,scope=match.groups()
        specs.append((scope,metric))
    if len(set(specs))!=1 or specs[0][0] is None:
        return "ask"
    return " ".join(specs[0])
def admit(messages,proposal):
    ground=parse_current(messages)
    if ground is None:
        return "review"
    if proposal!=ground:
        return "reject"
    return "admit"
