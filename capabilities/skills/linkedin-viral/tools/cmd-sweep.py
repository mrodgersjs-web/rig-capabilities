"""Resolve every command and support-file path named in steps/*/SKILL.md and the meta card.
Usage: python3 tools/cmd-sweep.py  -> writes receipts/cmd-sweep.json {commands, resolved, missing}
Run-root artifacts (paths with <id>, <date>, <iso>, <lane>, <topic>, <post>, <target>, <n>) are outputs, not inputs, and are skipped."""
import json, os, re, glob
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUPPORT = ('guard','gates','draft','tools','config','strategy','plan','research','visuals','handoff','engage','network','profile','measure','loop','calibrate','canvas','contracts','evals','meta','distribute','golden','proof')
cmds, paths = set(), set()
files = glob.glob(os.path.join(R,'steps/*/SKILL.md')) + [os.path.join(R,'meta/linkedin-viral/SKILL.md'), os.path.join(R,'meta/STAGE-RULES.md')]
for f in files:
    t = open(f).read()
    for m in re.finditer(r'\b(python3|bash) ((?:tools|canvas|measure|calibrate|evals)/[\w.-]+)', t): cmds.add(m.group(2))
    for m in re.finditer(r'\b((?:%s)/[\w./-]+\.(?:jsonl|json|md|py|sh|yaml))' % '|'.join(SUPPORT), t):
        p = m.group(1)
        if '<' in p: continue
        paths.add(p)
S = json.load(open(os.path.expanduser('~/rig-builds/v20-metaskills/design/linkedin/STEPS.json')))['steps']
OUTS = {s['output_artifact'].split()[0].strip('`') for s in S}
paths = {p for p in paths if p not in OUTS and p not in ('loop/lessons.jsonl','plan/backlog-archive.jsonl','engage/targets.json')}
items = sorted(cmds | paths); miss = [p for p in items if not os.path.exists(os.path.join(R, p))]
out = {'commands': len(items), 'resolved': len(items) - len(miss), 'missing': miss, 'scanned_files': len(files)}
json.dump(out, open(os.path.join(R,'receipts/cmd-sweep.json'),'w'), indent=1)
print('commands=%d resolved=%d missing=%d' % (out['commands'], out['resolved'], len(miss)))
for p in miss: print('missing:', p)
