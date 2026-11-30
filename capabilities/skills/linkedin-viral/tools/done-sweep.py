"""Run every step's done test on a good and a planted-bad fixture.
Fixtures live in fixtures/done/<step>/good.<ext> and bad.<ext> (SYNTHETIC; built by --make from the rule).
Writes receipts/done-sweep.json {steps, good_pass, bad_fail, failures}.
Usage: python3 tools/done-sweep.py [--make]
"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from done_rules import R
EXT = {'json': 'json', 'jsonl': 'jsonl', 'md': 'md'}

def good_obj(step, r):
    d = {'label': 'SYNTHETIC'}
    for k in r.get('req', []): d[k] = 'value-for-' + k
    for k, (mn, fl) in r.get('lists', {}).items():
        n = r.get('exact', {}).get(k, max(mn, 1))
        n = min(n, r.get('maxlist', {}).get(k, n))
        d[k] = [{x: ('c%d' % i if x == 'class' else 'packet' if x == 'terminal' else 'draft' if x == 'terminal' else 'v%d-%s' % (i, x)) for x in fl} or 'item%d' % i for i in range(n)]
        if not fl: d[k] = ['draft', 'held'] if k == 'allowed_states' else ['item%d' % i for i in range(n)]
    for k, (fl, v) in r.get('all_eq', {}).items():
        for x in d[k]: x[fl] = v
    for k, v in r.get('eq', {}).items(): d[k] = v
    for k, v in r.get('val_in', {}).items(): d[k] = v[0] if k != 'choice' else 'none'
    for k, v in r.get('geq', {}).items(): d[k] = v
    for k, v in r.get('same', {}).items(): d[k] = d.get(v) or 'same-value'; d[v] = d[k]
    for k, v in r.get('ge', {}).items(): d[k] = 30; d[v] = 20
    for k, v in r.get('match', {}).items(): d[v] = len(d[k])
    if r.get('held'): d['decision_id'] = 'jev-SYNTHETIC-1'; d['status'] = 'awaiting_approval'
    if r.get('value_or_reason'):
        for x in d['rows']: x['value'] = None; x['no_source_reason'] = 'surface lacks field'
    if r.get('brier_or_insufficient'): d['insufficient'] = True; d['brier'] = None
    if r.get('route_rule'): d['class'] = 'peer'; d['route'] = 'network'
    if r.get('slot_lint'):
        d['slots'] = [{'date': '2026-11-11', 'lane': 'personal', 'pillar': 'sitcom throwbacks', 'state': 'planned', 'hook_line': ''}]
    if r.get('note_lint'):
        d['text'] = 'thanks for the post on montage music.'; d['source_facts'] = ['montage music']
        d['verified_name'] = 'SYNTHETIC person'
    return d

def bad_obj(step, r, g):
    b = json.loads(json.dumps(g))
    if r.get('held'):
        b.pop('decision_id', None); b['deferred'] = True; b['status'] = 'awaiting_approval'; return b, 'deferred but not held'
    if r.get('eq'):
        k = list(r['eq'])[0]; v = r['eq'][k]
        b[k] = 'sent' if isinstance(v, str) else (not v if isinstance(v, bool) else 99); return b, 'wrong %s' % k
    ls = [k for k, (mn, _) in r.get('lists', {}).items() if mn > 0]
    if ls:
        k = ls[0]; b[k] = []; return b, 'empty %s' % k
    k = r['req'][0]; b[k] = ''; return b, 'empty %s' % k

def make():
    for step, r in R.items():
        d = os.path.join('fixtures/done', step); os.makedirs(d, exist_ok=True)
        e = EXT[r['fmt']]
        if r['fmt'] == 'md':
            g = '# SYNTHETIC fixture for %s\n\n' % step + ''.join('%s section\n\nbody n=3 changes_file: plan/pillars.json Expires 2026-11-20\n\n' % h for h in r['heads'])
            b = '# SYNTHETIC bad fixture for %s\n\nNo required headings here.\n' % step
            why = 'missing headings'
        else:
            go = good_obj(step, r); bo, why = bad_obj(step, r, go)
            if r['fmt'] == 'jsonl':
                g = json.dumps(go) + '\n' + json.dumps(go) + '\n'; b = json.dumps(go) + '\n' + json.dumps(bo) + '\n'
            else:
                g = json.dumps(go, indent=1); b = json.dumps(bo, indent=1)
        open(os.path.join(d, 'good.' + e), 'w').write(g)
        open(os.path.join(d, 'bad.' + e), 'w').write(b)
        open(os.path.join(d, 'WHY-BAD.txt'), 'w').write(why + '\n')
    # Gate records the score and packet fixtures re-check (built from the record steps' own good fixtures).
    recs = {'slop.json': 'lv-gate-slop', 'claim-lint.json': 'lv-gate-claim-lint', 'register-fit.json': 'lv-gate-register-fit'}
    for dest in ('fixtures/done/lv-gate-score', 'fixtures/done/drafts/value-for-draft_id'):
        os.makedirs(dest, exist_ok=True)
        for fn, st in recs.items():
            g = json.load(open('fixtures/done/%s/good.json' % st)); g['sha12'] = 'value-for-sha12'
            if st == 'lv-gate-register-fit': g['label'] = 'PASS'
            json.dump(g, open(os.path.join(dest, fn), 'w'), indent=1)
    json.dump(json.load(open('fixtures/done/lv-gate-score/good.json')), open('fixtures/done/drafts/value-for-draft_id/score.json', 'w'), indent=1)

def run(step, path):
    p = subprocess.run([sys.executable, 'tools/check-artifact.py', step, path], capture_output=True, text=True)
    return p.returncode, p.stdout.strip().splitlines()[-1] if p.stdout.strip() else ''

if __name__ == '__main__':
    if '--make' in sys.argv: make()
    gp = bf = 0; fails = []
    for step, r in R.items():
        e = EXT[r['fmt']]; base = os.path.join('fixtures/done', step)
        rc, out = run(step, os.path.join(base, 'good.' + e))
        if rc == 0: gp += 1
        else: fails.append({'step': step, 'fixture': 'good', 'out': out})
        rc, out = run(step, os.path.join(base, 'bad.' + e))
        if rc == 1: bf += 1
        else: fails.append({'step': step, 'fixture': 'bad', 'out': out})
    res = {'steps': len(R), 'good_pass': gp, 'bad_fail': bf, 'checker': 'tools/check-artifact.py', 'failures': fails}
    json.dump(res, open('receipts/done-sweep.json', 'w'), indent=1)
    print('steps=%d good_pass=%d bad_fail=%d' % (len(R), gp, bf))
    for x in fails: print(x)
    sys.exit(0 if gp == bf == len(R) else 1)
