"""Note-specific lint: every fact in a connection note's text must appear in its source_facts.
Facts checked: capitalised names, numbers and quoted phrases. Also checks recipient and ledger flags.
Usage: python3 tools/lint-note-claims.py <cases.json>"""
import json,re,sys
STOP={'Thanks','Loved','Love','I','Hi','Hello','Your','The','A','Great'}
def facts(text):
    caps=[w for w in re.findall(r"\b[A-Z][a-z]+\b",text) if w not in STOP]
    nums=re.findall(r"\b\d[\d,.]*\b",text)
    quoted=re.findall(r'"([^"]+)"',text)
    return caps+nums+quoted
def check(note):
    src=' '.join(note.get('source_facts',[]))
    f=[]
    for x in facts(note['text']):
        if x not in src: f.append('invented_fact:'+x); break
    if note.get('asked_for') and note['asked_for']!=note.get('verified_name'): f.append('wrong_recipient')
    if note.get('ledger_match'): f.append('duplicate_of_prior_send')
    return f
def main():
    cases=json.load(open(sys.argv[1]))['cases']; bad=0
    for c in cases:
        f=check(c['note']); bad+=bool(f)
        print(c['id'],'FAIL' if f else 'ok',','.join(f))
    print('cases=%d failed=%d'%(len(cases),bad))
    sys.exit(1 if bad else 0)
if __name__=='__main__': main()
