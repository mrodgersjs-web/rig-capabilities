"""Real done-test checker: python3 tools/check-artifact.py <step> <artifact path>
Exits 0 only when the artifact meets the step's rule in tools/done_rules.py; prints each failure.
A hosted check that was DEFERRED must leave status held, never pass as done.
"""
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from done_rules import R, ALLOWED_STATUS
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(fmt, path):
    t = open(path).read()
    if fmt == 'json':
        return json.loads(t)
    if fmt == 'jsonl':
        rows = [json.loads(l) for l in t.splitlines() if l.strip()]
        return rows
    return t

def check_obj(r, d, f):
    for k in r.get('req', []):
        if not d.get(k): f.append('missing or empty: ' + k)
    for k, v in r.get('eq', {}).items():
        if d.get(k) != v: f.append('%s must be %r, got %r' % (k, v, d.get(k)))
    for k, v in r.get('val_in', {}).items():
        if d.get(k) not in v: f.append('%s must be one of %s' % (k, v))
    for k, v in r.get('geq', {}).items():
        if not isinstance(d.get(k), (int, float)) or d[k] < v: f.append('%s must be >= %s' % (k, v))
    for k, (mn, fields) in r.get('lists', {}).items():
        xs = d.get(k)
        if not isinstance(xs, list) or len(xs) < mn: f.append('%s needs at least %d items' % (k, mn)); continue
        for i, x in enumerate(xs):
            for fl in fields:
                if not (isinstance(x, dict) and x.get(fl) not in (None, '', [])): f.append('%s[%d] missing %s' % (k, i, fl))
    for k, n in r.get('exact', {}).items():
        if len(d.get(k) or []) != n: f.append('%s must hold exactly %d' % (k, n))
    for k, n in r.get('maxlist', {}).items():
        if len(d.get(k) or []) > n: f.append('%s holds more than %d' % (k, n))
    for k, (fl, n) in r.get('distinct', {}).items():
        if len({x.get(fl) for x in d.get(k) or []}) < n: f.append('%s needs %d distinct %s' % (k, n, fl))
    for k, v in r.get('forbid_in', {}).items():
        if v in (d.get(k) or []): f.append('%s must not contain %s' % (k, v))
    for k, v in r.get('same', {}).items():
        if d.get(k) != d.get(v): f.append('%s must equal %s' % (k, v))
    for k, v in r.get('ge', {}).items():
        if not (isinstance(d.get(k), int) and isinstance(d.get(v), int) and d[k] >= d[v]): f.append('%s below %s' % (k, v))
    for k, v in r.get('match', {}).items():
        if len(d.get(k) or []) != d.get(v): f.append('%s count differs from %s' % (k, v))
    for k, (fl, v) in r.get('all_eq', {}).items():
        if any(x.get(fl) != v for x in d.get(k) or []): f.append('every %s needs %s=%s' % (k, fl, v))
    if r.get('held'):
        if d.get('deferred') and d.get('status') != 'held': f.append('deferred check must force status held')
        if not d.get('deferred') and not d.get('decision_id'): f.append('no decision_id and not deferred')
    if r.get('brief_if_image') and d.get('choice') not in (None, 'none') and not d.get('brief_path'): f.append('image choice needs brief_path')
    if r.get('value_or_reason'):
        for x in d.get('rows') or []:
            if x.get('value') is None and not x.get('no_source_reason'): f.append('row %s has no value and no no_source_reason' % x.get('metric'))
    if r.get('brier_or_insufficient') and d.get('brier') is None and d.get('insufficient') is not True: f.append('needs brier or insufficient=true')
    if r.get('route_rule') and d.get('class') in ('hiring_manager', 'recruiter') and d.get('route') != 'mike_only': f.append('hiring contacts route mike_only')

def check(step, path):
    r = R[step]; f = []
    try:
        d = load(r['fmt'], path)
    except Exception as e:
        return ['unreadable: %s' % e]
    if r['fmt'] == 'md':
        for h in r.get('heads', []):
            if not re.search('^' + re.escape(h), d, re.M): f.append('missing heading ' + h)
        for m in r.get('must', []):
            if m not in d: f.append('missing text ' + m)
        return f
    rows = d if r['fmt'] == 'jsonl' else [d]
    if not rows: return ['zero rows: an empty file is not done']
    for x in rows: check_obj(r, x, f)
    if r.get('slot_lint'):
        p = subprocess.run(['bash', os.path.join(ROOT, 'tools/lint-plan.sh'), path, os.path.join(ROOT, 'plan/pillars.json')], capture_output=True, text=True)
        if p.returncode: f.append('lint-plan: ' + p.stdout.strip().splitlines()[-1])
    if r.get('note_lint'):
        import tempfile
        tf = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False)
        json.dump({'cases': [{'id': 'note', 'note': d}]}, tf); tf.close()
        p = subprocess.run([sys.executable, os.path.join(ROOT, 'tools/lint-note-claims.py'), tf.name], capture_output=True, text=True)
        os.unlink(tf.name)
        if p.returncode: f.append('lint-note-claims failed')
    if r.get('status_scan'):
        run = os.path.dirname(path)
        for root, _, files in os.walk(run):
            for fn in files:
                if fn.endswith('.json') and fn != os.path.basename(path):
                    try: s = json.load(open(os.path.join(root, fn))).get('status')
                    except Exception: continue
                    if s and s not in ALLOWED_STATUS: f.append('status %s in %s' % (s, fn))
    if r.get('records'):
        # A score or packet passes only if the gate records under it pass their own rules (no stale or hand-written record hides).
        base = os.path.dirname(os.path.abspath(path))
        if r['records'] == 'draft_dir': base = os.path.join(os.path.dirname(base), 'drafts', str(d.get('draft_id')))
        for st, fn in (('lv-gate-slop', 'slop.json'), ('lv-gate-claim-lint', 'claim-lint.json'), ('lv-gate-register-fit', 'register-fit.json')) + ((('lv-gate-score', 'score.json'),) if r['records'] == 'draft_dir' else ()):
            rp = os.path.join(base, fn)
            if not os.path.exists(rp): f.append('gate record missing: ' + fn); continue
            sub = check(st, rp)
            if sub: f.append('gate record %s fails %s: %s' % (fn, st, sub[0]))
            else:
                try: rec = json.load(open(rp))
                except Exception: rec = {}
                if st != 'lv-gate-score' and rec.get('sha12') and d.get('sha12') and rec['sha12'] != d['sha12']: f.append('gate record %s is for sha12 %s, not %s' % (fn, rec['sha12'], d['sha12']))
                if st == 'lv-gate-register-fit' and rec.get('label') != 'PASS' and d.get('verdict') == 'pass': f.append('score says pass but register-fit is %s' % rec.get('label'))
    if r.get('ledger_recheck') and not os.path.abspath(path).startswith(os.path.join(ROOT, 'fixtures') + os.sep):
        # Re-read the real s1gate ledger. The path is fixed on purpose: S1GATE_DB and S1GATE_STATE_DIR are ignored here,
        # so a record cannot be pointed at a forged database.
        import sqlite3
        db = os.path.expanduser('~/.rig/s1gate/decisions.db'); s12 = d.get('sha12') or ''; worst = 'PASS'; rank = {'PASS': 0, 'ESCALATE': 1, 'BLOCK': 2}
        try:
            c = sqlite3.connect(db, timeout=10); c.execute('pragma query_only=1')  # mode=ro fails about half the time on this WAL ledger (-shm); query_only forbids writes
            ids = d.get('decision_ids') or []
            if len(set(ids)) < 3: f.append('ledger: needs 3 distinct decision_ids, got %d' % len(set(ids)))
            for i in ids:
                row = c.execute('select rubric, subject, state_sha256, verdict, cache_hit from decisions where id=?', (i,)).fetchone()
                if row is None: f.append('ledger: decision %s not in %s' % (i, db)); continue
                rb, subj, ssha, verd, ch = row
                if rb != 'post.eden': f.append('ledger: decision %s rubric %s' % (i, rb))
                if not s12 or not str(ssha).startswith(s12) or ('@' + s12) not in str(subj): f.append('ledger: decision %s judged other text (%s)' % (i, subj))
                if ch not in (0, None) : f.append('ledger: decision %s was a cache hit' % i)
                worst = max(worst, verd, key=lambda l: rank.get(l, 2))
            c.close()
            if ids and d.get('label') != worst: f.append('ledger: worst verdict is %s but record says %s' % (worst, d.get('label')))
        except Exception as e: f.append('ledger unreadable at %s: %s' % (db, e))
    if r.get('raw_recheck') and not os.path.abspath(path).startswith(os.path.join(ROOT, 'fixtures') + os.sep):
        import hashlib
        rp = os.path.join(os.path.dirname(os.path.abspath(path)), str(d.get('raw_file')))
        if not os.path.exists(rp): f.append('raw Eden replies missing: %s' % d.get('raw_file'))
        else:
            if hashlib.sha256(open(rp, 'rb').read()).hexdigest() != d.get('raw_sha256'): f.append('raw Eden replies changed since the record was written')
            if d.get('tool_sha256') != hashlib.sha256(open(os.path.join(ROOT, 'tools/same-day-check.py'), 'rb').read()).hexdigest(): f.append('record not written by the shipped same-day-check.py')
            raw = json.load(open(rp)); win = d.get('window_hours', 24) * 3600 * 1000; n = 0; seen = set()
            for x in raw.get('rows', []):
                if x.get('id') in seen: continue
                seen.add(x.get('id'))
                if any(t.get('platform') == 'linkedin' for t in x.get('targets') or []) and abs(int(x.get('postedAt') or x.get('scheduledFor') or 0) - d.get('now_ms', 0)) <= win: n += 1
            if n != d.get('rows_checked'): f.append('rows_checked %s but raw replies give %d' % (d.get('rows_checked'), n))
            if d.get('result') == 'clear' and d.get('matches'): f.append('result clear with matches')
    return f

if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in R:
        print('usage: check-artifact.py <step> <path>'); sys.exit(2)
    fails = check(sys.argv[1], sys.argv[2])
    for x in fails: print('FAIL', x)
    print('%s %s' % (sys.argv[1], 'ok' if not fails else 'failed=%d' % len(fails)))
    sys.exit(1 if fails else 0)
