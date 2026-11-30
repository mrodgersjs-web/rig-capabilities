"""Validate contracts/fixtures.json against the contracts in contracts/.
Each fixture names a contract, whether it should be valid, and a message.
Usage: python3 tools/check-contracts.py"""
import json,sys,os
import os as _o; _LVROOT=_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))
# Every contract file lives in contracts/<name>.json.
# A fixture that names an unknown contract raises, so a typo cannot pass silently.
def load(name): return json.load(open(os.path.join('contracts',name+'.json')))
def valid(c,m):
    k=load(c)
    if c=='eden': return all(x in m for x in k['gives']) and m.get('status')==k['status_given']
    if c=='social-fetch': return m.get('mode')=='read_only' and m.get('request') in [r['name'] for r in k['requests']]
    if c=='site-mechanics': return m.get('executor')==k['executor'] and m.get('owner_gate') is True
    if c=='cross-platform': return m.get('terminal')=='draft' and m.get('lane') in [t['lane'] for t in k['targets']]
    if c=='job-lane': return m.get('target')==k['target']
    if c=='attention': return m.get('item') in k['floor_items'] and bool(m.get('expires_at'))
    if c=='deviate': return all(f in m for f in k['request']['fields'])
    raise KeyError(c)
def summarise(bad,n):
    """One line a reader can grep: fixtures=N mismatches=M."""
    print('fixtures=%d mismatches=%d'%(n,bad))

def main():
    cases=json.load(open(_o.path.join(_LVROOT,'contracts/fixtures.json')))['cases']; bad=0
    for i,c in enumerate(cases):
        got=valid(c['contract'],c['message'])
        ok=got==c['valid']
        print('%02d %s want_valid=%s got_valid=%s %s'%(i,c['contract'],c['valid'],got,'ok' if ok else 'MISMATCH'))
        bad+=not ok
    print('fixtures=%d mismatches=%d'%(len(cases),bad))
    sys.exit(1 if bad else 0)
if __name__=='__main__': main()
