import json,hashlib,os,re,subprocess
H=os.path.expanduser('~/.aside/u/0/')
files={'linkedin-safety':H+'doctrine/linkedin-safety.md','outward-actions':H+'doctrine/outward-actions.md','COMMON-GATES':H+'memory/social/COMMON-GATES.md','linkedin-personal':H+'memory/social/linkedin-personal.md'}
L={k:open(v).read().splitlines() for k,v in files.items()}
def find(k,pat):
    for i,l in enumerate(L[k],1):
        if re.search(pat,l): 
            m=re.search(pat,l); s=l[max(0,m.start()-10):m.end()+90].replace('"',"'").replace('**','').replace('\u2014','--').strip()
            return i,s
    raise SystemExit('nf '+pat)
rules=[('linkedin-safety',r'FREEZE LIFTED','The 2026-09-23 freeze is over; read-only and driven work allowed again'),
('linkedin-safety',r'Write lanes are NOT blanket-unblocked','Unfreezing never pre-approved content'),
('linkedin-safety',r'<=5 comments/day \(each','Comment cap and follow cap hold'),
('linkedin-safety',r'Stop-on-throttle','Stop for the day on throttle signals'),
('linkedin-safety',r'ONE LinkedIn lane at a time','Single lane lock'),
('linkedin-safety',r'Never retry-loop','No retry loop on a login page'),
('linkedin-safety',r'Identity guard before any LinkedIn step','Identity guard on mike-rodgers-ai'),
('outward-actions',r'Nothing outward without explicit approval on the exact text','Exact-text approval for outward items'),
('outward-actions',r'Still Mike.s \(he did NOT move these\)','Profile edits stay with Mike'),
('outward-actions',r'Quiet hours govern pings to Mike','Quiet hours scope'),
('COMMON-GATES',r'Eden \(`rodgemd1-s-workspace`\) is the sole feed publisher','Eden is the publisher of record'),
('COMMON-GATES',r'Postiz remains disabled','Postiz disabled'),
('COMMON-GATES',r'human yes never converts a failed gate','Approval is not a gate waiver'),
('COMMON-GATES',r'is unchanged - 0.90 and stays 0.90','Text bar 0.90'),
('linkedin-personal',r'POP CULTURE ONLY','Personal lane is pop culture only'),
]
out=['# Doctrine digest, lane linkedin','','Built 2026-11-10 by reading the files below with a script (/tmp/v1gen.py copied into tools/build-digest.py). Each line quotes the binding source text and gives its line number at read time. Em dashes in source text are rendered as -- because this lane bans the character. If a hash in guard/doctrine-hashes.json moves, this digest is stale and lv-guard-preflight re-reads the changed file before any work.','','## Binding rules','']
dig=[]
for k,p,why in rules:
    n,s=find(k,p); out.append('- %s: "%s" (%s line %d)'%(why,s,k,n)); dig.append((k,n,why))
out+=['','## How a step uses this digest','','A step never quotes doctrine from memory. It cites the rule by file and line from this list, and when the wording matters it opens the source file at that line. The digest is an index of the binding text, not a replacement for it.','','## Sources','']
hashes=[]
for k,v in files.items():
    h=hashlib.sha256(open(v,'rb').read()).hexdigest(); hashes.append({'file':v.replace(os.path.expanduser('~'),'~'),'name':k,'sha256':h,'bytes':os.path.getsize(v)})
    out.append('- %s: %s, sha256 %s, %d bytes, read 2026-11-10'%(k,v.replace(os.path.expanduser('~'),'~'),h,os.path.getsize(v)))
open('guard/DOCTRINE-DIGEST.md','w').write('\n'.join(out)+'\n')
json.dump({'measured_on':'2026-11-10','command':'shasum -a 256 <file>','files':hashes},open('guard/doctrine-hashes.json','w'),indent=1)
json.dump({'measured_on':'2026-11-10','command':'shasum -a 256 <file>','files':hashes[:3]},open('harden/doctrine-hashes.json','w'),indent=1)
# children inventory
d=json.load(open(os.path.expanduser('~/rig-builds/v20-metaskills/design/linkedin/STEPS.json')))['existing_children_disposition']
kids=subprocess.run([os.path.expanduser('~/.rig/bin/skill-surface'),'where','linkedin-viral'],capture_output=True,text=True).stdout
kids=[x.strip() for x in kids.split('Children:')[1].strip().split(',')]
rows=[]
for c in kids:
    p=H+'skill-library/%s/SKILL.md'%c; b=open(p,'rb').read()
    if c in d['merged'] or c.startswith('lv-creator'):
        disp='merge'; into=d['merged'].get(c,'research/creator-index.json (layer-3 reference under lv-research-creator-corpus)')
    elif c in d['retired_from_this_meta']: disp='retire'; into=d['retired_from_this_meta'][c]
    else: disp='keep'; into='lv-run-daily' if c=='rig-daily-linkedin-post' else c
    rows.append({'name':c,'bytes':len(b),'md5_prefix':hashlib.md5(b).hexdigest()[:12],'disposition':disp,'target':into})
json.dump({'measured_on':'2026-11-10','command':'skill-surface where linkedin-viral; wc -c and md5 of skill-library/<name>/SKILL.md','children':rows},open('inventory/children-v0.json','w'),indent=1)
print(len(rows),sum(r['bytes'] for r in rows))
