#!/bin/bash
# Fail a week plan holding an enterprise pillar on the personal lane (register)
# or two slots with the same hook line within 24 hours on one lane.
plan="$1"; pillars="${2:-$(cd "$(dirname "$0")/.." && pwd)/plan/pillars.json}"
[ -f "$plan" ] || { echo "usage: lint-plan.sh <week.json> [pillars.json]"; exit 2; }
python3 - "$plan" "$pillars" <<'PY'
import json,sys,datetime
w=json.load(open(sys.argv[1])); P=json.load(open(sys.argv[2]))['lanes']
personal={p['pillar'] for p in P['personal']}; enterprise={p['pillar'] for p in P['rig_page']}
bad=0; seen={}
for s in w['slots']:
    if s['lane']=='personal' and (s['pillar'] in enterprise or s['pillar'] not in personal):
        print('register: enterprise or unknown pillar on personal lane:',s['date'],s['pillar']); bad+=1
    h=(s.get('hook_line') or '').strip().lower()
    if h:
        d=datetime.date.fromisoformat(s['date'])
        for (lane,hh),dd in seen.items():
            if lane==s['lane'] and hh==h and abs((d-dd).days)<=1:
                print('same_day: same hook within 24 h:',s['date'],h); bad+=1
        seen[(s['lane'],h)]=d
print('slots=%d fails=%d'%(len(w['slots']),bad))
sys.exit(1 if bad else 0)
PY
rc=$?
[ $rc -ne 0 ] && exit 1
exit 0
