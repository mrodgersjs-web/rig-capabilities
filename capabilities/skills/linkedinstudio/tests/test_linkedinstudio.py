"""Integrity + routing tests for /linkedinstudio. Run: python3 linkedinstudio/tests/test_linkedinstudio.py"""
import json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.dirname(R)
fails = []
def check(c, msg):
    if not c: fails.append(msg)
routing = json.load(open(f"{R}/routing.json"))
check(len(routing) == 11, f"expected 11 stages, got {len(routing)}")
slugs = [s for v in routing.values() for s in v]
check(len(slugs) >= 100, f"expected >=100 steps, got {len(slugs)}")
check(len(slugs) == len(set(slugs)), "duplicate step slugs")
for stage, steps in routing.items():
    check(os.path.isfile(f"{R}/stages/ls-stage-{stage}/SKILL.md"), f"missing stage {stage}")
    for s in steps:
        p = f"{R}/skills/{s}/SKILL.md"
        if not os.path.isfile(p): check(False, f"missing step {s}"); continue
        t = open(p).read()
        check(f"name: {s}" in t, f"{s}: name mismatch")
        up = re.search(r"Upstream: `([^`]+)`", t)
        check(bool(up) and os.path.isfile(os.path.join(ROOT, up.group(1))), f"{s}: upstream missing")
        check("Draft only" in t or "draft only" in t, f"{s}: missing draft-only gate")
orch = open(f"{R}/SKILL.md").read()
for stage in routing: check(f"ls-stage-{stage}" in orch, f"orchestrator does not route {stage}")
k = json.load(open(f"{R}/kpis/kpis.json"))["kpis"]
check(all(x["stage"] in routing for x in k), "KPI references unknown stage")
import glob; posts = [x for f in sorted(glob.glob(f"{R}/corpus/shards/posts_*.json")) for x in json.load(open(f))]
check(len(posts) == 1000, f"corpus {len(posts)} != 1000")
check(len({p['id'] for p in posts}) == 1000, "duplicate post ids")
check(all(re.match(r'https://([a-z]{2,3}\.)?(www\.)?linkedin\.com/', p['url']) for p in posts), "non-linkedin url")
check(posts == sorted(posts, key=lambda p: -p['score']), "corpus not ranked")
subs = open(f"{ROOT}/.gitmodules").read().count("[submodule \"vendor/linkedinstudio/")
check(subs == 30, f"expected 30 submodules, got {subs}")
print(json.dumps({"stages": len(routing), "steps": len(slugs), "posts": len(posts), "submodules": subs, "kpis": len(k), "failures": fails}, indent=1))
sys.exit(1 if fails else 0)
