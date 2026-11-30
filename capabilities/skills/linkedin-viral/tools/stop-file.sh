#!/bin/bash
# Print the newest messaging stop file and its last CURRENT STATUS heading.
# Stop files live in ~/.rig/live/control-plane/ as MIKE-STOP-ALL-MESSAGING-<date>.md; .bak-* and .RESUMED* copies are skipped.
# Exit 0 with the path on line 1, exit 1 if none exists (preflight then records stop_file null and holds).
D="${LV_CONTROL_PLANE:-$HOME/.rig/live/control-plane}"
f=$(ls -t "$D"/MIKE-STOP-ALL-MESSAGING-*.md 2>/dev/null | grep -v '\.bak' | head -1)
[ -n "$f" ] || { echo "no stop file under $D"; exit 1; }
echo "$f"
grep -n "CURRENT STATUS" "$f" | tail -1
