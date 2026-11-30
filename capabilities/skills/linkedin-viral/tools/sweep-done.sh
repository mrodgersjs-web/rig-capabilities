#!/bin/bash
# Cold done-test sweep over every live lv-* card. Never writes or deletes a real work folder:
# the run root is copied to a fresh mktemp dir and every check reads the copy. Only that temp dir is removed.
# Usage: env -i PATH=/usr/bin:/bin HOME=$HOME /bin/bash tools/sweep-done.sh
L=$HOME/.aside/u/0/skills/user/linkedin-viral; SRC=$HOME/.rig/runs/linkedin-viral
W=$(mktemp -d /tmp/lv-sweep.XXXXXX); case "$W" in /tmp/lv-sweep.*) ;; *) echo "bad temp dir"; exit 2;; esac
cp -Rp "$SRC" "$W/run"; R=$W/run
for c in $HOME/.aside/u/0/skill-library/lv-*/SKILL.md; do
 n=$(basename $(dirname $c)); cmd=$(awk '/## Done-test/{f=1} f&&/^python3 /{print; exit}' $c)
 step=$(echo "$cmd"|awk '{print $3}'); art=$(echo "$cmd"|awk '{print $4}')
 [ "$step" = "$n" ] || { echo "$n NO_DONE_TEST"; continue; }
 g=$(ls $L/fixtures/done/$n/good.* 2>/dev/null|head -1); b=$(ls $L/fixtures/done/$n/bad.* 2>/dev/null|head -1)
 (cd $L && /usr/bin/python3 tools/check-artifact.py $n $g >/dev/null 2>&1); ge=$?
 (cd $L && /usr/bin/python3 tools/check-artifact.py $n $b >/dev/null 2>&1); be=$?
 real=""
 for a in $(cd $R && ls -d $(echo $art|sed -E 's/<[a-z]+>/*/g') 2>/dev/null); do (cd $R && /usr/bin/python3 $L/tools/check-artifact.py $n $a >/dev/null 2>&1); real="$real $a=$?"; done
 echo "$n good=$ge bad=$be real:$real"
done
diff -rq "$SRC" "$R" >/dev/null && echo "run root unchanged by sweep" || echo "WARNING copy differs from source"
rm -rf "$W"
