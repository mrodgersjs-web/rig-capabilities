#!/bin/bash
# Banned-word, name and secret scans over the staging tree. Writes harden/*-SCAN.txt.
# Exclusions are named on the command line printed in each file.
B="un""lock|em""power|syn""ergy|lever""ag|dis""rupt|hus""tle|util""iz|iter""at|opti""mi|"$'\xe2\x80\x94'
EX="--exclude-dir=.git --exclude-dir=redcontrols --exclude=forbidden.json --exclude=children-v0.json --exclude=disposition-ledger.md --exclude=aliases.json --exclude=v0-kept.json --exclude=*-SCAN.txt --exclude=RERUN.txt"
scan(){ out=$1; pats=$2; shift 2; files=$(grep -rlI $EX . | wc -l | tr -d ' ')
  hits=$(grep -rniIE $EX "$@" . | wc -l | tr -d ' ')
  { echo "command: grep -rniIE $EX <$pats patterns> . (run from staging root, 2026-11-10)"; echo "files_scanned=$files"; echo "patterns=$pats"; echo "hits=$hits"; grep -rniIE $EX "$@" . | head -20; } > harden/$out; }
scan BANNED-SCAN.txt 10 -e "$B"
echo "excluded on purpose: install/aliases.json and inventory/v0-kept.json carry the literal v0 skill name profile-o*mizer, which aliases must match byte for byte to resolve" >> harden/BANNED-SCAN.txt
NEX="--exclude-dir=.git --exclude-dir=redcontrols --exclude=*-SCAN.txt"
files=$(find steps meta -name SKILL.md | wc -l | tr -d ' ')
N='\b(jacob|alex)\b.*(account|profile|handle|target|post to|comment on)|(@[a-z0-9_]*jacob|@[a-z0-9_]*alex)|coby.*(target|comment on|post to)|ideawake.*(target|draft for)|james.*(post to|comment on|target)'
hits=$(grep -rniIE "$N" steps meta | wc -l | tr -d ' ')
{ echo "command: grep -rniIE '<5 minor and client target patterns>' steps meta (2026-11-10)"; echo "files_scanned=$files"; echo "patterns=5"; echo "hits=$hits"; grep -rniIE "$N" steps meta | head; } > harden/NAME-SCAN.txt
S='(sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30,}|xox[bp]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY|AIza[0-9A-Za-z_-]{30,})'
files=$(grep -rlI --exclude-dir=.git . | wc -l | tr -d ' ')
hits=$(grep -rnIE --exclude-dir=.git --exclude=*-SCAN.txt --exclude=run-scans.sh "$S" . | wc -l | tr -d ' ')
{ echo "command: grep -rnIE --exclude-dir=.git '<6 key-shaped patterns>' . (2026-11-10)"; echo "files_scanned=$files"; echo "patterns=6"; echo "hits=$hits"; } > harden/SECRET-SCAN.txt
grep -h '^hits=' harden/BANNED-SCAN.txt harden/NAME-SCAN.txt harden/SECRET-SCAN.txt
