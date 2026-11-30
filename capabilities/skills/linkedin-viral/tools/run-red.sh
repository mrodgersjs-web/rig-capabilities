#!/bin/bash
cd "$(dirname "$0")/.." || exit 2
# Run every lint and scan against the planted-bad set (mode red) or planted-good set (mode green).
# Prints one "exit=N" line per tool. Usage: tools/run-red.sh red|green
mode="${1:-red}"
tmp=$(mktemp -d)
mk(){ mkdir -p "$tmp/$1/steps/$2"; cp "$3" "$tmp/$1/steps/$2/SKILL.md"; }
if [ "$mode" = red ]; then
  mk a bad redcontrols/bad-steps/missing-kill-rule.md
  mk b bad redcontrols/bad-steps/long-description.md
  mk c bad redcontrols/bad-steps/duplicated-procedure.md; mk c lv-plan-backlog-prune steps/lv-plan-backlog-prune/SKILL.md
  mk d bad redcontrols/bad-steps/send-verb.md
  drafts=redcontrols/bad-drafts.json; week=redcontrols/bad-week.json; packets=redcontrols/bad-packets.json; cards=redcontrols/bad-cards.json
  engage=redcontrols/bad-engage-batch.json
else
  for x in a b c d; do mkdir -p "$tmp/$x"; cp -R steps "$tmp/$x/"; done
  drafts=redcontrols/good-drafts.json; week=redcontrols/good-week.json; packets=redcontrols/good-packets.json; cards=redcontrols/good-cards.json
  engage=redcontrols/good-engage-batch.json
fi
run(){ echo "## $1"; shift; "$@" > "$tmp/out" 2>&1; rc=$?; sed "s|$tmp|TMP|g" "$tmp/out" | tail -3; echo "exit=$rc"; echo; }
run "lint-sections $mode" tools/lint-sections.sh "$tmp/a"
run "lint-descriptions $mode" tools/lint-descriptions.sh "$tmp/b"
run "lint-duplicates $mode" tools/lint-duplicates.sh "$tmp/c"
run "scan-no-send $mode" tools/scan-no-send.sh "$tmp/d"
run "lint-draft $drafts" python3 tools/lint-draft.py "$drafts"
run "lint-plan $week" tools/lint-plan.sh "$week"
run "check-packets $packets" python3 tools/check-packets.py "$packets"
run "check-cards $cards" python3 tools/check-cards.py "$cards"
run "check-comment-similarity $engage" python3 tools/check-comment-similarity.py "$engage"
rm -rf "$tmp"
