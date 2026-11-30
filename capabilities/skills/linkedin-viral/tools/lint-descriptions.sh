#!/bin/bash
# Fail any step whose frontmatter description is 180 chars or more,
# contains a banned word stem, or contains an em dash.
root="${1:-.}"
# banned stems are assembled from halves so this file does not trip the tree scan
banned="un""lock|em""power|syn""ergy|lever""ag|dis""rupt|hus""tle|util""iz|iter""at|opti""mi"
fail=0; n=0
for f in "$root"/steps/*/SKILL.md; do
  n=$((n+1))
  d=$(awk '/^description: /{sub(/^description: /,"");print;exit}' "$f")
  len=${#d}
  if [ "$len" -ge 180 ]; then echo "LONG ($len) $f"; fail=$((fail+1)); fi
  if [ -z "$d" ]; then echo "NO description $f"; fail=$((fail+1)); fi
  if echo "$d" | grep -qiE "$banned"; then echo "banned word in description $f"; fail=$((fail+1)); fi
  if echo "$d" | grep -q $'\xe2\x80\x94'; then echo "em dash in $f"; fail=$((fail+1)); fi
done
echo "steps_checked: $n"
echo "descriptions: $fail fail"
[ "$fail" -gt 0 ] && exit 1
exit 0
