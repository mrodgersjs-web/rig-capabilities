#!/bin/bash
# Hash each step's Procedure block and fail on any shared hash.
root="${1:-.}"
tmp=$(mktemp)
for f in "$root"/steps/*/SKILL.md; do
  h=$(awk '/^## Procedure$/{on=1;next} /^## /{on=0} on' "$f" | shasum -a 256 | cut -d' ' -f1)
  echo "$h $f" >> "$tmp"
done
dups=$(cut -d' ' -f1 "$tmp" | sort | uniq -d | wc -l | tr -d ' ')
if [ "$dups" -gt 0 ]; then
  cut -d' ' -f1 "$tmp" | sort | uniq -d | while read h; do grep "^$h" "$tmp"; done
fi
echo "steps_checked: $(wc -l < "$tmp" | tr -d ' ')"
echo "duplicates: $dups"
rm -f "$tmp"
[ "$dups" -gt 0 ] && exit 1
exit 0
