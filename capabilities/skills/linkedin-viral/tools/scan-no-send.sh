#!/bin/bash
# Grep every step under steps/ for send, post, publish and schedule verbs used as actions
# outside quoted prohibitions ("no send", "never post", "not publish", "no schedule").
root="${1:-.}"
hits=0
pat='\b(send|sends|post it|posts it|publish|publishes|schedule it|schedules)\b'
while IFS= read -r line; do
  low=$(echo "$line" | tr 'A-Z' 'a-z')
  if echo "$low" | grep -qE '(no |no-|never |not |without |nothing |under no )(send|post|publish|schedul)|publisher|eden publishes|publish(ing)? belong'; then continue; fi
  echo "HIT $line"; hits=$((hits+1))
done < <(grep -rniE "$pat" "$root"/steps/ 2>/dev/null)
echo "files_scanned=$(ls "$root"/steps/*/SKILL.md | wc -l | tr -d ' ')"
echo "hits=$hits"
[ "$hits" -gt 0 ] && exit 1
exit 0
