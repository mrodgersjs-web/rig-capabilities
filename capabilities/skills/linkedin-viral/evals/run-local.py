"""Run the deterministic eval checks on evals/cases.jsonl.
Typed rubric questions from evals/rubrics.json are not answered here; they are queued for
hosted Jev and counted as DEFERRED until answered.
Usage: python3 evals/run-local.py"""
import json,sys
import os as _o; _LVROOT=_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))
def load_cases(path='evals/cases.jsonl'):
    return [json.loads(l) for l in open(path) if l.strip()]
def local_label(case):
    """Deterministic check: a pass needs a source and status draft."""
    i=case['input']
    ok=i.get('has_source') and i.get('status')=='draft'
    return 'pass' if ok else 'fail'
def count_deferred(rubrics):
    """Every typed question is DEFERRED until hosted Jev answers it."""
    return sum(len(s['questions']) for s in rubrics)

def main():
    rubrics=json.load(open(_o.path.join(_LVROOT,'evals/rubrics.json')))['stages']
    cases=load_cases()
    failed=0
    for c in cases:
        got=local_label(c)
        if got!=c['expected']:
            failed+=1; print('MISMATCH',c['id'],'expected',c['expected'],'got',got)
    deferred=count_deferred(rubrics)
    print('source=evals/cases.jsonl')
    print('cases=%d'%len(cases))
    print('failed=%d'%failed)
    print('deferred=%d (typed questions queued for hosted Jev, status DEFERRED)'%deferred)
    sys.exit(1 if failed else 0)
if __name__=='__main__': main()
