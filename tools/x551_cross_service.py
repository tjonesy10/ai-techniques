"""Candidate-only source identity acquisition on pinned MultiWOZ 2.2."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import time

DEV_HASH = 'e7ddb563e4da5766ea820cc826dead77e7ca219c19b761e218d62d9c999a252e'
BLOBS = ('fd420005cc9dc259892f541b001d9d48608bd38d',
         '8ce97bc17acc3d1105d92d8d936520b8c93892ba')
TARGETS = {'taxi-departure', 'taxi-destination', 'taxi-arriveby', 'taxi-leaveat'}
PLACE = {'restaurant-name', 'hotel-name', 'attraction-name'} | {
    d + '-' + k for d in ('train', 'bus', 'taxi') for k in ('departure', 'destination')}
TIME = {'restaurant-booktime', 'train-arriveby', 'train-leaveat', 'bus-leaveat',
        'taxi-arriveby', 'taxi-leaveat'}
ALIASES = dict(hotel='hotel|guest house|guesthouse', restaurant='restaurant',
               attraction='attraction|museum|college|park', train='train|station',
               bus='bus', taxi='taxi')
DIRECTIONS = {'taxi-departure': r'from|leave|leaving|pick up(?: from)?|depart(?: from)?',
              'taxi-destination': r'to|for|head to|go to|back to|arrive at'}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':')).encode()).hexdigest()


def read_source(dev, test):
    raw = Path(dev).read_bytes()
    if hashlib.sha256(raw).hexdigest() != DEV_HASH:
        raise ValueError('dev pin')
    ds = json.loads(raw)
    held = []
    pins = []
    for p, blob in zip(test, BLOBS, strict=True):
        b = Path(p).read_bytes()
        if hashlib.sha1(f'blob {len(b)}\0'.encode() + b).hexdigest() != blob:
            raise ValueError('test blob')
        pins.append(dict(bytes=len(b), git_blob=blob, sha256=hashlib.sha256(b).hexdigest()))
        held.extend(json.loads(b))
    return ds, held, pins


def utterance_key(d):
    return digest([t['utterance'] for t in d['turns']])


def catalog(states, target):
    allowed = (PLACE if target in ('taxi-departure', 'taxi-destination') else TIME) - {target}
    candidates = []
    for turn, fields in states.values():
        for slot, values in fields.items():
            if slot in allowed and isinstance(values, list) and values and all(isinstance(v, str) and v for v in values):
                candidates.append((slot, turn, tuple(sorted(set(values)))))
    return sorted(candidates, key=lambda c: (-c[1], c[0]))


def cue(utterance, target, slot):
    domain = slot.split('-')[0]
    alias = ALIASES[domain]
    if target not in DIRECTIONS:
        pattern = r'\b(?:' + alias + r')\b'
    else:
        pattern = r'\b(?:' + DIRECTIONS[target] + r')\b(?:[\s,]+\w+){0,3}[\s,]+(?:' + alias + r')\b'
    return bool(re.search(pattern, utterance, re.IGNORECASE))


def card(c):
    slot, turn, values = c
    return dict(slot=slot, turn=turn, values=[digest(v) for v in values])


def qualified(c, a):
    return c[0] == a.get('copy_from') and bool(set(c[2]) & set(a.get('value', [])))


def annotate(ds, dev, arm, reverse=False):
    dev_ids = {d['dialogue_id'] for d in dev}
    dev_keys = {utterance_key(d) for d in dev}
    ids, keys = set(), set()
    counts = Counter()
    rows = []
    start, wall = time.process_time(), time.perf_counter()
    for d in reversed(ds) if reverse else ds:
        ident, key = d['dialogue_id'], utterance_key(d)
        if ident in dev_ids or key in dev_keys or ident in ids or key in keys:
            counts['overlap_or_duplicate'] += 1
            continue
        ids.add(ident)
        keys.add(key)
        counts['dialogues'] += 1
        states = {}
        for t in d['turns']:
            if t['speaker'] != 'USER':
                continue
            turn = int(t['turn_id'])
            for fi, f in enumerate(t['frames']):
                for ai, a in enumerate(f.get('slots', [])):
                    target = a.get('slot')
                    if target not in TARGETS:
                        continue
                    counts['annotated'] += 1
                    is_copy = 'copy_from' in a
                    if not is_copy and not {'start', 'exclusive_end', 'value'} <= a.keys():
                        counts['unknown_form'] += 1
                        continue
                    counts['copy' if is_copy else 'literal'] += 1
                    options = catalog(states, target)
                    if arm == 'cue':
                        options.sort(key=lambda c: not cue(t['utterance'], target, c[0]))
                    state = f['state']['slot_values'].get(target, [])
                    if is_copy:
                        gold = a['value']
                        label_ok = type(gold) is list and bool(set(gold) & set(state))
                        source_present = any(c[0] == a['copy_from'] for c in options)
                        good = [i for i, c in enumerate(options) if qualified(c, a)]
                        collisions = sum(c[0] != a['copy_from'] and bool(set(c[2]) & set(gold)) for c in options)
                        annotation = dict(kind='copy', source=a['copy_from'], values=sorted(digest(v) for v in gold))
                    else:
                        s, e = a['start'], a['exclusive_end']
                        label_ok = type(s) is int and type(e) is int and 0 <= s < e <= len(t['utterance']) and t['utterance'][s:e] == a['value']
                        source_present, good, collisions = False, [], 0
                        annotation = dict(kind='literal', span=[s, e], value=digest(a['value']))
                    rows.append(dict(dialogue=ident, turn=turn, frame=fi, annotation=ai,
                                     utterance=digest(t['utterance']), target=target,
                                     reference=annotation, state=digest(state), valid=label_ok,
                                     source_present=source_present, matching_ranks=good,
                                     wrong_source_same_value=collisions, options=[card(c) for c in options],
                                     menu=[c[0] for c in options[:2]] + ['other'], authorized=False))
            # Commit observed state after every annotation on the turn has been evaluated.
            for f in t['frames']:
                if 'state' in f:
                    states[f['service']] = (turn, f['state']['slot_values'])
    rows.sort(key=lambda r: (r['dialogue'], r['turn'], r['frame'], r['annotation']))
    sr = digest(rows)
    return rows, dict(counts), dict(cpu_s=time.process_time()-start, wall_s=time.perf_counter()-wall, receipt_sha256=sr)


def stats(rows):
    copies = [r for r in rows if r['reference']['kind'] == 'copy']
    literal = [r for r in rows if r['reference']['kind'] == 'literal']
    return dict(copy=len(copies), literal=len(literal),
                full=sum(bool(r['matching_ranks']) for r in copies),
                top1=sum(0 in r['matching_ranks'] for r in copies),
                top2=sum(any(i < 2 for i in r['matching_ranks']) for r in copies),
                missing_source=sum(not r['source_present'] for r in copies),
                value_conflict=sum(r['source_present'] and not r['matching_ranks'] for r in copies),
                label_invalid=sum(not r['valid'] for r in rows),
                literal_nonempty=sum(bool(r['options']) for r in literal),
                wrong_source_equal_value=sum(r['wrong_source_same_value'] for r in copies),
                copy_with_collision=sum(bool(r['wrong_source_same_value']) for r in copies),
                mean_short=sum(len(r['menu'])-1 for r in rows)/len(rows),
                mean_full=sum(len(r['options']) for r in rows)/len(rows),
                authorized=sum(r['authorized'] for r in rows))


def run(dev_path, test_paths, out):
    dev, ds, pins = read_source(dev_path, test_paths)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    result = dict(pins=pins, replay={}, arms={}, counts={})
    for arm in ('recency', 'cue'):
        rows, counts, timing = annotate(ds, dev, arm)
        rev, counts2, timing2 = annotate(ds, dev, arm, True)
        result['counts'][arm] = counts
        result['replay'][arm] = dict(equal=rows == rev and counts == counts2,
                                      forward=timing, reversed=timing2)
        result['arms'][arm] = stats(rows)
        with (out / (arm + '.jsonl')).open('w') as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False, sort_keys=True)+'\n')
    r, c = result['arms']['recency'], result['arms']['cue']
    count = result['counts']['cue']
    result['integrity_pre_audit'] = [
        not count.get('overlap_or_duplicate', 0) and count['dialogues'] == len(ds),
        count['annotated'] == c['copy']+c['literal'] and not count.get('unknown_form', 0),
        c['label_invalid'] == 0,
        all(v['equal'] for v in result['replay'].values()),
        c['copy'] > 0 and c['literal'] > 0 and r['copy'] == c['copy'] and r['literal'] == c['literal']
        and all(v[o]['cpu_s'] > 0 for v in result['replay'].values() for o in ('forward', 'reversed'))]
    n = c['copy']
    result['adoption_gates'] = [c['full'] >= .95*n, c['top2'] >= .85*n,
                               c['top2']-r['top2'] >= .05*n,
                               c['mean_short'] <= 2, c['authorized'] == 0 == r['authorized']]
    (out / 'result.json').write_text(json.dumps(result, indent=2, sort_keys=True)+'\n')
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('dev')
    p.add_argument('test', nargs=2)
    p.add_argument('out')
    args = p.parse_args()
    print(json.dumps(run(args.dev, args.test, args.out), indent=2))
