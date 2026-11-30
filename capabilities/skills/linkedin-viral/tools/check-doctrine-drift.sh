#!/bin/bash
cd "$(dirname "$0")/.." || exit 2
# Re-hash the three doctrine files (linkedin-safety, outward-actions, COMMON-GATES)
# and flag the digest as stale when a hash moved since harden/doctrine-hashes.json.
root="${1:-.}"
H="$HOME/.aside/u/0"
stale=0
for pair in "linkedin-safety:$H/doctrine/linkedin-safety.md" "outward-actions:$H/doctrine/outward-actions.md" "COMMON-GATES:$H/memory/social/COMMON-GATES.md"; do
  name=${pair%%:*}; file=${pair#*:}
  now=$(shasum -a 256 "$file" | cut -d' ' -f1)
  was=$(python3 -c "import json,sys;print([f['sha256'] for f in json.load(open('$root/harden/doctrine-hashes.json'))['files'] if f['name']=='$name'][0])")
  if [ "$now" != "$was" ]; then echo "stale: $name moved ($was -> $now)"; stale=1; else echo "ok: $name $now"; fi
done
if [ "$stale" -ne 0 ]; then echo "guard/DOCTRINE-DIGEST.md is stale; re-run tools/build-digest.py"; exit 1; fi
exit 0
