"""Build drafts/<id>/register-fit.json from raw rig-s1gate --json sample files (cache off), and point score.json at them.
Usage: python3 tools/register-fit-record.py <drafts/<id> dir> <sample.json> [<sample.json> ...]
Rule: every sample must be a live read (cache_hit false) on the same text sha; the record governs as the set.
label = PASS only if every sample is PASS, else the worst label (BLOCK > ESCALATE > PASS). Exit 0 on PASS, 1 otherwise."""
import hashlib, json, os, sqlite3, sys
# The s1gate ledger (same path rules as rig_capabilities/s1gate.py:66-67), opened read only.
DB = os.path.expanduser('~/.rig/s1gate/decisions.db')  # fixed on purpose: S1GATE_DB / S1GATE_STATE_DIR are ignored so a fake ledger cannot vouch for a sample
def ledger(i):
    try:
        c = sqlite3.connect(DB, timeout=10); c.execute('pragma query_only=1')
        r = c.execute('select rubric, subject, state_sha256, verdict, cache_hit from decisions where id=?', (i,)).fetchone(); c.close(); return r
    except Exception as e: return ('ERR', str(e))
d = sys.argv[1]; dr = json.load(open(os.path.join(d, 'draft.json'))); s12 = dr['sha12']
rank = {'PASS': 0, 'ESCALATE': 1, 'BLOCK': 2}; samples = []; errs = []; seen_files = set(); seen_ids = set()
for p in sys.argv[2:]:
    rp = os.path.realpath(p); fh = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    if rp in seen_files or fh in seen_files: errs.append('%s given more than once (same file or same bytes)' % p)
    seen_files.update((rp, fh))
    x = json.load(open(p))
    if x.get('decision_id') in seen_ids: errs.append('%s repeats decision_id %s' % (p, x.get('decision_id')))
    seen_ids.add(x.get('decision_id'))
    if x.get('cache_hit') is not False: errs.append('%s not a live read' % p)
    lg = ledger(x.get('decision_id'))
    if lg is None: errs.append('%s decision_id %s not in the s1gate ledger %s' % (p, x.get('decision_id'), DB))
    elif lg[0] == 'ERR': errs.append('ledger unreadable: %s' % lg[1])
    else:
        rb, subj, ssha, verd, ch = lg
        if rb != 'post.eden' or not str(ssha).startswith(s12) or verd != x.get('verdict') or ('@' + s12) not in str(subj):
            errs.append('%s decision_id %s ledger row differs (rubric %s, subject %s, verdict %s)' % (p, x.get('decision_id'), rb, subj, verd))
    if not str(x.get('state_sha256', '')).startswith(s12): errs.append('%s judged other text' % p)
    samples.append({'file': os.path.basename(p), 'decision_id': x['decision_id'], 'label': x['verdict'], 'cache_hit': x['cache_hit'],
                    'answers': {k: v.get('noul', v.get('score')) for k, v in x['answers'].items()}, 'reasons': x.get('reasons')})
if len({s['decision_id'] for s in samples}) < 3: errs.append('need at least 3 distinct live samples, got %d' % len({s['decision_id'] for s in samples}))
label = max((s['label'] for s in samples), key=lambda l: rank.get(l, 2)) if samples else 'BLOCK'
if errs: label = 'BLOCK'
rec = {'subject_id': dr['draft_id'], 'sha12': s12, 'rubric': 'post.eden', 'label': label, 'governs': 'the set of %d live samples below; a single earlier read is superseded' % len(samples),
       'decision_id': samples[-1]['decision_id'] if samples else None, 'decision_ids': [s['decision_id'] for s in samples], 'samples': samples, 'errors': errs,
       'status': 'draft' if label == 'PASS' else 'held', 'emitted_by': 'tools/register-fit-record.py', 'ledger': DB, 'ledger_checked': True}
old = os.path.join(d, 'register-fit.json')
if os.path.exists(old):
    prev = json.load(open(old)); rec['superseded'] = {'decision_id': prev.get('decision_id'), 'decision_ids': prev.get('decision_ids'), 'label': prev.get('label')}
json.dump(rec, open(old, 'w'), indent=1)
sp = os.path.join(d, 'score.json')
sc = json.load(open(sp)) if os.path.exists(sp) else {'subject_id': dr['draft_id'], 'inputs': {}}
sc['inputs']['register_fit'] = '%s on %d live samples, decision_ids %s (cache off)' % (label, len(samples), rec['decision_ids'])
sc['register_fit_decision_ids'] = rec['decision_ids']
fails = [k for k, v in sc['inputs'].items() if isinstance(v, str) and v.split(' ')[0].lower() in ('fail', 'held', 'block', 'escalate')]
sc['verdict'] = 'fail' if fails or label != 'PASS' else 'pass'
json.dump(sc, open(sp, 'w'), indent=1)
print('register_fit %s decision_ids=%s score=%s errors=%d' % (label, rec['decision_ids'], sc['verdict'], len(errs)))
sys.exit(0 if label == 'PASS' else 1)
