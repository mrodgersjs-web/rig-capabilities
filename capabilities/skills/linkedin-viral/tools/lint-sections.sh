#!/bin/bash
# Fail any step SKILL.md missing one of the six body sections.
# Sections: Purpose, Inputs, Procedure, Output artifact, Done-test, Kill rule
root="${1:-.}"
fail=0; n=0
for f in "$root"/steps/*/SKILL.md; do
  n=$((n+1))
  for h in "## Purpose" "## Inputs" "## Procedure" "## Output artifact" "## Done-test" "## Kill rule"; do
    if ! grep -qx "$h" "$f"; then
      echo "MISSING $h in $f"; fail=$((fail+1))
    fi
  done
done
echo "steps_checked: $n"
echo "sections: $fail fail"
if [ "$fail" -gt 0 ]; then exit 1; fi
exit 0
