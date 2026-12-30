"""Source-reconstructing cross-service audit; no imports from the proposer."""
import hashlib
import json
from pathlib import Path
import re
import sys

PLACES = ('restaurant-name','hotel-name','attraction-name','train-departure','train-destination',
          'bus-departure','bus-destination','taxi-departure','taxi-destination')
TIMES = ('restaurant-booktime','train-arriveby','train-leaveat','bus-leaveat','taxi-arriveby','taxi-leaveat')
TARGETS = ('taxi-departure','taxi-destination','taxi-arriveby','taxi-leaveat')
WORDS = {'hotel': ('hotel','guest house','guesthouse'), 'restaurant': ('restaurant',),
         'attraction': ('attraction','museum','college','park'), 'train': ('train','station'),
         'bus': ('bus',),'taxi': ('taxi',)}
PREFIX = {'taxi-departure': ('from','leave','leaving','pick up','pick up from','depart','depart from'),
          'taxi-destination': ('to','for','head to','go to','back to','arrive at')}


def h(x):
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode('utf-8')).hexdigest()


def mentions(text, phrase):
    # Enumerate exact phrase starts on word boundaries rather than using the
    # proposer's composite regex. The separator constraints are checked below.
    return [(m.start(), m.end()) for m in re.finditer(r'\b'+re.escape(phrase)+r'\b', text, re.I)]


def audit_cue(text, target, domain):
    alias_spans = [pair for a in WORDS[domain] for pair in mentions(text,a)]
    if target not in PREFIX:
        return bool(alias_spans)
    directions = [pair for p in PREFIX[target] for pair in mentions(text,p)]
    for _,end in directions:
        for start,_ in alias_spans:
            if start < end:
                continue
            middle = text[end:start]
            seq = re.findall(r'\w+', middle)
            if len(seq) <= 3 and middle and re.fullmatch(r'[\s,]+(?:\w+[\s,]+)*',middle):
                return True
    return False


def audit(dev, paths, run):
    devds = json.loads(Path(dev).read_bytes())
    dev_id = {d['dialogue_id'] for d in devds}
    dev_key = {h([t['utterance'] for t in d['turns']]) for d in devds}
    ds = [d for path in paths for d in json.loads(Path(path).read_bytes())]
    rows_by_arm = {}
    for arm in ('recency','cue'):
        rows = [json.loads(line) for line in (run/(arm+'.jsonl')).read_text().splitlines()]
        rows_by_arm[arm] = {(r['dialogue'],r['turn'],r['frame'],r['annotation']):r for r in rows}
        if len(rows_by_arm[arm]) != len(rows):
            raise AssertionError('duplicate receipt')
    seen, seen_key = set(),set()
    excluded = {}
    checked = 0
    details = []
    errors = []
    for d in ds:
        did = d['dialogue_id']
        key = h([t['utterance'] for t in d['turns']])
        reasons = [name for name, active in (
            ('dev_id_overlap', did in dev_id),
            ('dev_utterance_overlap', key in dev_key),
            ('intra_test_duplicate_id', did in seen),
            ('intra_test_duplicate_sequence', key in seen_key)) if active]
        if reasons:
            for reason in reasons:
                excluded.setdefault(reason, []).append(did)
            continue
        seen.add(did)
        seen_key.add(key)
        turns = d['turns']
        for ti,t in enumerate(turns):
            if t['speaker'] != 'USER':
                continue
            for fi,f in enumerate(t['frames']):
                for ai,a in enumerate(f.get('slots',[])):
                    target = a.get('slot')
                    if target not in TARGETS:
                        continue
                    if 'copy_from' not in a and not all(k in a for k in ('start','exclusive_end','value')):
                        continue
                    rid = (did,int(t['turn_id']),fi,ai)
                    # For each permitted slot, reverse-scan original turns
                    # until its service's latest frame; absent means absent.
                    candidates = {}
                    permitted = PLACES if target.endswith(('departure','destination')) else TIMES
                    for slot in permitted:
                        if slot == target:
                            continue
                        domain = slot.partition('-')[0]
                        found = False
                        for prior in turns[:ti][::-1]:
                            if prior['speaker'] != 'USER':
                                continue
                            for frame in prior['frames'][::-1]:
                                if frame['service'] != domain or 'state' not in frame:
                                    continue
                                found = True
                                vals = frame['state']['slot_values'].get(slot)
                                if isinstance(vals,list) and vals and all(isinstance(v,str) and v for v in vals):
                                    candidates[slot] = (int(prior['turn_id']),sorted(set(vals)))
                                break
                            if found:
                                break
                    values = f['state']['slot_values'].get(target,[])
                    is_copy = 'copy_from' in a
                    if is_copy:
                        valid = isinstance(a['value'],list) and any(v in values for v in a['value'])
                        gold = dict(kind='copy',source=a['copy_from'],values=sorted(h(v) for v in a['value']))
                    else:
                        s,e = a['start'],a['exclusive_end']
                        # Separate Unicode code-point reconstruction.
                        chars = list(t['utterance'])
                        valid = type(s) is int and type(e) is int and 0<=s<e<=len(chars) and ''.join(chars[s:e])==a['value']
                        gold = dict(kind='literal',span=[s,e],value=h(a['value']))
                    if not valid:
                        details.append(dict(dialogue=did,turn=int(t['turn_id']),target=target,kind=gold['kind']))
                    for arm, table in rows_by_arm.items():
                        ordered = sorted(candidates,key=lambda slot: (
                            0 if arm=='recency' or audit_cue(t['utterance'],target,slot.partition('-')[0]) else 1,
                            -candidates[slot][0],slot))
                        good = []
                        collisions = 0
                        present = False
                        if is_copy:
                            present = a['copy_from'] in candidates
                            for i,slot in enumerate(ordered):
                                if any(v in a['value'] for v in candidates[slot][1]):
                                    if slot==a['copy_from']:
                                        good.append(i)
                                    else:
                                        collisions+=1
                        expected = dict(dialogue=did,turn=rid[1],frame=fi,annotation=ai,
                                        utterance=h(t['utterance']),target=target,reference=gold,
                                        state=h(values),valid=valid,source_present=present,
                                        matching_ranks=good,wrong_source_same_value=collisions,
                                        options=[dict(slot=slot,turn=candidates[slot][0],values=[h(v) for v in candidates[slot][1]])
                                                 for slot in ordered],
                                        menu=ordered[:2]+['other'],authorized=False)
                        received=table.pop(rid,None)
                        checked+=1
                        if expected != received:
                            errors.append(dict(case=rid,arm=arm,fields=[k for k,v in expected.items() if received is None or received.get(k)!=v]))
    remaining = sum(len(t) for t in rows_by_arm.values())
    result=dict(checked=checked,errors=errors,remaining=remaining,label_invalid=details,
                passed=not errors and not remaining)
    (run/'audit.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    summary = json.loads((run/'result.json').read_text())
    pre = summary['integrity_pre_audit']
    summary['gates'] = pre[:3] + [result['passed']] + pre[3:]
    summary['adoption'] = all(summary['gates'] + summary['adoption_gates'])
    summary['excluded_diagnostics'] = excluded
    (run/'result.json').write_text(json.dumps(summary, sort_keys=True, indent=2)+'\n')
    return result

if __name__=='__main__':
    print(json.dumps(audit(sys.argv[1],sys.argv[2:4],Path(sys.argv[4])),indent=2))
