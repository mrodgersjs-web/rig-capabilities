"""Pull the useful v0 rule lines of each merged child into inventory/v0-kept.json for its absorbing step.
Usage: python3 tools/pull-v0.py. Reads the live v0 child SKILL.md files read-only.
Kept: bullet or numbered lines of 8-45 words. Dropped: code, banned words, em dashes, filler, outward verbs, paths."""
import json, os, re, glob
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = re.compile('un''lock|em''power|syn''ergy|lever''ag|dis''rupt|hus''tle|util''iz|iter''at|opti''mi|\u2014|TODO|TBD|FIXME|placeholder|coming soon|fill in|\\bsend|post now|publish|schedul|auto-?post|api[_ ]?key|token|password|https?://|`|/|browser|navigat|open the|paste|the user|askuser|reddit|wait for|tab\\b|click|ralph|alfred|darius|runner|fire|\\btype it|\\bdm|whatever|step \\d|proceed', re.I)
def src(c):
    for f in [os.path.expanduser('~/.aside/u/0/skill-library/%s/SKILL.md' % c)] + glob.glob(os.path.expanduser('~/.aside/u/0/skills/user/*/%s/SKILL.md' % c)):
        if os.path.exists(f): return f
out = {}
for ch in json.load(open(os.path.join(R, 'inventory/children-v0.json')))['children']:
    t = ch['target'].split()[0]
    if ch['disposition'] != 'merge' or not t.startswith('lv-'): continue
    f = src(ch['name']); keep = []
    body = open(f).read().split('---', 2)[-1]
    body = re.sub(r'```.*?```', '', body, flags=re.S)
    for l in body.splitlines():
        m = re.match(r'^\s*(?:[-*]|\d+\.)\s+(.*)$', l)
        if not m: continue
        x = re.sub(r'\*\*|__', '', m.group(1)).strip()
        if not 8 <= len(x.split()) <= 45 or B.search(x): continue
        if x not in keep: keep.append(x)
        if len(keep) == 6: break
    out.setdefault(t, []).append({'child': ch['name'], 'source': f.replace(os.path.expanduser('~'), '~'), 'lines': keep})
json.dump(out, open(os.path.join(R, 'inventory/v0-kept.json'), 'w'), indent=1)
for t, v in out.items(): print(t, [(x['child'], len(x['lines'])) for x in v])
