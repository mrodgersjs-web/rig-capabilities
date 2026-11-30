"""Emit the lv-gate-slop and lv-gate-claim-lint records from a draft, so no gate record is hand-written.
Usage: python3 tools/gate-records.py <drafts/<id> dir>   (reads draft.json and claims.json there)
Writes slop.json and claim-lint.json beside them. Exit 0 when both records are clean, 1 when either holds."""
import hashlib, importlib.util, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
spec = importlib.util.spec_from_file_location('lint_draft', os.path.join(HERE, 'lint-draft.py'))
LD = importlib.util.module_from_spec(spec); spec.loader.exec_module(LD)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def main():
    d = sys.argv[1]; dr = json.load(open(os.path.join(d, 'draft.json')))
    cp = os.path.join(d, 'claims.json'); claims = json.load(open(cp))['claims'] if os.path.exists(cp) else []
    t = dr['text']; sid = dr['draft_id']; s12 = hashlib.sha256(t.encode()).hexdigest()[:12]
    if s12 != dr.get('sha12'): print('FAIL text sha12 %s != draft.json sha12 %s' % (s12, dr.get('sha12'))); sys.exit(1)
    forb = json.load(open(os.path.join(ROOT, 'draft/forbidden.json')))['phrases']; low = t.lower(); hits = []
    for p in forb:
        for m in re.finditer(r'(?<![a-z])' + re.escape(p['phrase'].lower()), low): hits.append({'phrase': p['phrase'], 'offset': m.start(), 'kind': 'hard'})
    em = [m.start() for m in re.finditer('\u2014', t)]
    hits += [{'phrase': 'em dash', 'offset': o, 'kind': 'hard'} for o in em]
    me = {'emitted_by': 'tools/gate-records.py', 'tool_sha256': sha(os.path.abspath(__file__))}
    slop = dict(subject_id=sid, sha12=s12, hard_hits=len(hits) - len(em), soft_hits=0, em_dashes=len(em), hits=hits,
                forbidden_sha256=sha(os.path.join(ROOT, 'draft/forbidden.json')), status='draft' if not hits else 'held', **me)
    rules = json.load(open(os.path.join(ROOT, 'gates/claim-lint.rules.json')))['rules']
    fails = LD.check({'id': sid, 'lane': dr['lane'], 'text': t, 'claims': claims}, set())
    find = []
    for f in fails:
        tok = f.split(':', 1)[-1]; ln = next((i + 1 for i, l in enumerate(t.split('\n')) if tok in l), None)
        find.append({'rule': f.split(':')[0], 'detail': f, 'line': ln, 'result': 'hold'})
    for c in claims:
        if 'UNVERIFIED' in c.get('source', ''): find.append({'rule': 'unverified_personal_fact', 'claim': c['claim'], 'result': 'hold'})
    cl = dict(subject_id=sid, sha12=s12, rules_run=len(rules), rules_sha256=sha(os.path.join(ROOT, 'gates/claim-lint.rules.json')),
              lint_draft_checks=fails, findings=find, status='draft' if not find else 'held', **me)
    json.dump(slop, open(os.path.join(d, 'slop.json'), 'w'), indent=1)
    json.dump(cl, open(os.path.join(d, 'claim-lint.json'), 'w'), indent=1)
    print('slop hard_hits=%d em_dashes=%d | claim-lint findings=%d | sha12 %s' % (slop['hard_hits'], slop['em_dashes'], len(find), s12))
    sys.exit(1 if hits or find else 0)
if __name__ == '__main__': main()
