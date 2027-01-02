"""Retrospective X670 error census; deliberately not a new rule or evaluation."""
import argparse
from collections import Counter
import json
from pathlib import Path
from tools import x664_sciq as b, x669_sciq_veto as v, x670_sciq_train_diagnostic as x

MANIFEST_SHA = "8bba217af2f2172346fb8a8dbb699c32c8e0548c450fe3d5102d1e65bd270c96"
# Same-author reading of each observed failure; categories are not gold labels.
TAGS = {
    "unrelated_passage": {
        930: "Plant question paired with animal circulation.",
        6994: "Isotope question paired with motion.",
        2547: "Insect anatomy question paired with optics.",
        3932: "Metabolic organ question paired with amphibian respiration.",
        8113: "Reproduction question paired with cell structure.",
    },
    "related_but_insufficient": {
        3490: "Example of a fluid does not identify the requested state category explicitly.",
        2103: "Physical quantity appears, but the requested alternate term is not supplied.",
    },
    "label_or_question_issue": {
        7008: "Question conflates electron sharing and ionic bonding; target is not a compound class.",
    },
    "contrast_or_condition": {
        8396: "Confuses two different phase transitions.",
        9212: "Rare exception chosen instead of typical outcome.",
        5924: "Reaction under added ignition chosen for ambient conditions.",
        11190: "Opposite illumination comparison selected.",
        9366: "Low mass contribution selected instead of concentrated mass.",
        1253: "Exceptional comparator selected instead of typical class.",
        4190: "Explanatory category selected instead of descriptive regularity.",
    },
    "relation_or_slot": {
        6673: "Constituent selected instead of the containing unit.",
        11372: "Premise action repeated instead of its consequence.",
        8528: "Part supported selected instead of supporting structure.",
        10158: "Quantity in premise selected instead of requested output quantity.",
        2742: "Attraction center selected instead of likely-location region.",
        10997: "Example organism selected instead of food-chain role.",
        9089: "Structure formed at nodes selected instead of alternate name.",
        5044: "Incidental surface feature selected instead of major source.",
        5919: "Protein with a different function selected.",
        9638: "Production location selected instead of storage location.",
        8066: "Downstream mechanism selected instead of origin of variation.",
        10301: "Comparison particle selected instead of described particle.",
        1295: "Cellular process selected instead of length change.",
        6128: "Generic object selected instead of specific constructed category.",
    },
    "implicit_or_paraphrased": {
        9341: "Different biological process selected; correct process expressed in adjectival form.",
        38: "Material destination selected instead of functional role implied by decomposition.",
        9150: "Triggering interaction selected instead of charge-state mechanism.",
    },
}

CONTROL_NOTES = {
    6748: "Explicit developmental outcome; premise contains other life stages.",
    1014: "Direct definition despite adjacent compound category.",
    3580: "Explicit definition despite other cellular structures.",
    3603: "Explicit final member of a list repeats premise vocabulary.",
    2875: "Explicit shared-by relation repeats premise participants.",
    6080: "Explicit classification; related word already in question.",
    6733: "Explicit supported component; repeated terminology is legitimate.",
    8853: "Explicit majority versus minority contrast.",
    8193: "Explicit chemical versus mechanical process distinction.",
}

def audit(rows, frozen):
    if len(frozen["records"]) != 9922 or frozen["arms"] != list(v.ARMS):
        raise ValueError("wrong roster shape")
    annotations = {r: (k, n) for k, group in TAGS.items() for r, n in group.items()}
    if len(annotations) != sum(map(len, TAGS.values())):
        raise ValueError("duplicate failure annotation")
    misses = []
    controls = []
    counts = Counter()
    correct_withheld = Counter()
    seen = set()
    for r, *p in frozen["records"]:
        if r in seen or not 0 <= r < len(rows):
            raise ValueError("roster row identity")
        seen.add(r)
        q, s, opts = b.fields(rows[r])
        if p != [v.audit_choices(q,s,opts)[a] for a in v.ARMS]:
            raise ValueError("choice mismatch")
        if p[1] is None:
            continue
        target = opts.index(rows[r]["correct_answer"])
        group = "both" if p[2] is None and p[3] is None else "expanded_only" if p[2] is None else "echo_only" if p[3] is None else "escape"
        if p[1] != target:
            category, note = annotations[r]
            counts[(category, group == "escape")] += 1
            misses.append(dict(row=r, content_sha256=b.canonical(q,s,opts),category=category,
                               disposition=group, note=note, target_expanded_match=(" "+v.expanded(opts[target])+" " in " "+v.expanded(s)+" ")))
        elif p[4] is None:
            correct_withheld[group] += 1
            if correct_withheld[group] <= 3:
                controls.append(dict(row=r, content_sha256=b.canonical(q,s,opts), disposition=group, note=CONTROL_NOTES[r]))
    if {m["row"] for m in misses} != set(annotations) or len(misses)!=32 or {c["row"] for c in controls} != set(CONTROL_NOTES):
        raise ValueError("annotation coverage")
    if sum(counts[(c,True)] for c in TAGS)!=18 or correct_withheld != {"expanded_only":103,"echo_only":46,"both":4}:
        raise ValueError("recount disagreement")
    return dict(scope="posthoc same-author diagnostic, no generalization claim",
                manifest_sha256=MANIFEST_SHA,source_sha256=x.SHA,
                errors=misses,valid_counterparts=controls,
                categories={k:dict(escaped=counts[(k,True)],vetoed=counts[(k,False)]) for k in TAGS},
                correct_withheld=dict(correct_withheld),
                target_expanded_match=sum(m["target_expanded_match"] for m in misses))

def main():
    p=argparse.ArgumentParser()
    for name in ("train","manifest","output"):p.add_argument(name,type=Path)
    a=p.parse_args()
    if b.digest(a.manifest)!=MANIFEST_SHA:raise ValueError("manifest identity")
    b.write(a.output,audit(x.load(a.train),json.loads(a.manifest.read_text())))

if __name__=="__main__":main()
