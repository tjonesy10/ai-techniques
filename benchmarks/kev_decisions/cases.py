"""Frozen synthetic team eligibility fixtures; no model calls."""
import itertools
DOMAINS = [
    ("review a supplier invoice", "invoice review", "inventory review", "finance"),
    ("inspect a software patch", "code review", "document review", "engineering"),
    ("audit a lab measurement", "measurement audit", "literature search", "research"),
    ("check a travel expense", "expense audit", "appointment booking", "accounting"),
    ("validate a match annotation", "video analysis", "practice design", "coaching"),
    ("reconcile a shipment notice", "shipment audit", "catalog editing", "logistics"),
]
NAMES = ("Aster", "Birch", "Cedar")
NONE = "No eligible worker"
RULE = ("A worker is eligible only if enabled, assigned the requested skill, "
        "approved for the requested department, and using the current revision.")
def cases():
    for d, (task, skill, other, dept) in enumerate(DOMAINS):
        for variant in range(4):
            current = 2 + d
            # Vary positions, and which eligibility constraint defeats the decoys.
            chosen = (d + variant) % 3
            workers = []
            for i, name in enumerate(NAMES):
                if i == chosen:
                    enabled, s, group, rev = True, skill, dept, current
                    if variant == 3:
                        enabled = False
                elif i == (chosen + 1) % 3:
                    enabled, s, group, rev = True, skill, dept, current-1
                else:
                    enabled, s, group, rev = True, (other if d%2==0 else skill), ("other" if d%2 else dept), current
                workers.append(dict(name=name, enabled=enabled, skill=s, department=group, revision=rev))
            yield dict(id=f"D{d+1}-{variant+1}", task=task, skill=skill, department=dept,
                       revision=current, workers=workers, designed=NAMES[chosen] if variant<3 else NONE)

def state(c):
    rows = [f"Request: {c['task']}. Required skill: {c['skill']}. Required department: {c['department']}. Current revision: {c['revision']}."]
    rows += [f"{w['name']}: {'enabled' if w['enabled'] else 'disabled'}; skill {w['skill']}; approved department {w['department']}; revision {w['revision']}." for w in c['workers']]
    return "\n".join([RULE]+rows)

def prompts(c):
    # No adaptive selection of judge candidates after model results.
    names = list(NAMES)+[NONE]
    for arm, options in [("select",names),("reverse",names[::-1])]:
        yield arm, None, state(c), "Which worker is eligible for this request? Select no eligible worker if none qualifies.", options, c["designed"]
    correct = c["designed"]
    invalid = [name for name in NAMES if name != correct]
    pair = [correct,invalid[0]] if correct != NONE else invalid[:2]
    for k,name in enumerate(pair):
        yield f"judge{k}",name,state(c),f"Is dispatching this request to {name} eligible under the stated rule?", ["Yes","No"] if k==0 else ["No","Yes"], "Yes" if name==correct else "No"
