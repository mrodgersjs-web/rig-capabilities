"""Check approval packets: sha12 present, matches text via tools/sha12.sh, sender present.
A sha12 of SELF in a fixture is replaced by the real hash before checking (fixture helper).
Usage: python3 tools/check-packets.py <cases.json>"""
import json,subprocess,sys,tempfile
def sha12(t):
    with tempfile.NamedTemporaryFile('w',delete=False,suffix='.txt') as f: f.write(t)
    return subprocess.run(['bash','tools/sha12.sh',f.name],capture_output=True,text=True).stdout.strip()
cases=json.load(open(sys.argv[1]))['cases']; bad=0
for c in cases:
    p=c['packet']; f=[]
    if p.get('sha12')=='SELF': p['sha12']=sha12(p['text'])
    if not p.get('sha12'): f.append('missing_sha12')
    elif p['sha12']!=sha12(p['text']): f.append('sha12_mismatch')
    if not p.get('sender'): f.append('missing_sender')
    if not p.get('gate_records'): f.append('missing_gate_records')
    print(c['id'],'FAIL' if f else 'ok',','.join(f)); bad+=bool(f)
print('cases=%d failed=%d'%(len(cases),bad)); sys.exit(1 if bad else 0)
