"""Per-bullet duplicate lint (new, beside tools/lint-duplicates.sh which hashes whole blocks).
Usage: python3 tools/lint-bullet-dupes.py <steps dir> [--allow tools/bullet-allow.json]
Fails when a step has fewer than 5 procedure bullets unique across the set, or when any
bullet not on the allow-list appears in more than one step."""
import json, os, re, sys, collections
d = sys.argv[1]; allow = set(); FN = sys.argv[sys.argv.index('--file')+1] if '--file' in sys.argv else 'SKILL.md'
if '--allow' in sys.argv: allow = set(json.load(open(sys.argv[sys.argv.index('--allow')+1]))['allowed'])
def bl(p):
    t = open(p).read(); m = re.search(r'## Procedure\n(.*?)\n## ', t, re.S)
    return [re.sub(r'^\d+\.\s*','',l).strip() for l in (m.group(1) if m else '').splitlines() if re.match(r'^\d+\.', l)]
B = {n: bl(os.path.join(d, n, FN)) for n in sorted(os.listdir(d)) if os.path.exists(os.path.join(d, n, FN))}
use = collections.defaultdict(set)
for n, bs in B.items():
    for b in bs: use[b].add(n)
fail = 0
for b, ns in sorted(use.items()):
    if len(ns) > 1 and b not in allow: fail += 1; print('shared bullet in %d steps: %s :: %s' % (len(ns), b[:70], ','.join(sorted(ns))))
for n, bs in B.items():
    u = [b for b in bs if len(use[b]) == 1]
    if len(u) < 5: fail += 1; print('step %s has %d unique bullets (<5)' % (n, len(u)))
print('steps=%d bullets=%d shared_fail=%d' % (len(B), sum(map(len, B.values())), fail))
sys.exit(1 if fail else 0)
