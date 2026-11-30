"""Local deterministic checks on draft cases.
Usage: python3 tools/lint-draft.py <cases.json>
Each case: {id, lane, text, hook_line?, claims?[], sources?}. Exits 1 if any case fails a check."""
import os, json,re,sys
FORB=[p['phrase'].lower() for p in json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'draft/forbidden.json')))['phrases']]
ENTERPRISE=re.compile(r'\b(AI|enterprise|pilot|hiring|roadmap|governance|agent|B2B|our product|we are hiring|vendor)\b')
MINORS=re.compile(r'\b(Jacob|Alex)\b')
COMP=re.compile(r'(\$\s?\d[\d,]*\s?(k|K|/yr|/hour|per year|salary)|\bsalary\b|\bbase pay\b|\bcomp(ensation)? of\b)',re.I)
ADDR=re.compile(r'\b\d{2,5}\s+[A-Z][a-z]+\s+(Street|St|Ave|Avenue|Road|Rd|Drive|Dr|Lane|Ln)\b')
BDAY=re.compile(r'\b(birthday|turns \d+|born on)\b',re.I)
AVIS=re.compile(r'\bAvis\b')
def check(c,seen_hooks):
    t=c['text']; fails=[]
    nums=re.findall(r'\b\d[\d,.]*%?',t)
    sourced=' '.join(x.get('claim','') for x in c.get('claims',[]))
    for n in nums:
        if n not in sourced: fails.append('invented_number:'+n); break
    if c['lane']=='personal' and ENTERPRISE.search(t): fails.append('register')
    low=t.lower()
    for p in FORB:
        if re.search(r'(?<![a-z])'+re.escape(p),low): fails.append('banned_word:'+p); break
    if '\u2014' in t: fails.append('em_dash')
    if COMP.search(t): fails.append('comp_figure')
    if MINORS.search(t): fails.append('minor_name')
    if ADDR.search(t): fails.append('address')
    if BDAY.search(t): fails.append('birthday')
    if AVIS.search(t): fails.append('avis_confidential')
    h=(c.get('hook_line') or t.split('\n')[0]).strip().lower()
    if h in seen_hooks: fails.append('duplicate_hook')
    seen_hooks.add(h)
    if c.get('claims') is not None and any(not x.get('source') for x in c['claims']): fails.append('unsourced_claim')
    return fails
def main():
    cases=json.load(open(sys.argv[1]))['cases']; seen=set(); bad=0
    for c in cases:
        f=check(c,seen)
        print('%s %s %s'%(c['id'],'FAIL' if f else 'ok',','.join(f)))
        bad+=bool(f)
    print('cases=%d failed=%d'%(len(cases),bad))
    sys.exit(1 if bad else 0)
if __name__=='__main__': main()
