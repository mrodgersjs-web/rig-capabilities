#!/bin/bash
cd "$(dirname "$0")/.." || exit 2
# Run every lint and scan twice and compare output hashes.
run_all(){ ./tools/lint-sections.sh; ./tools/lint-descriptions.sh; ./tools/lint-duplicates.sh; ./tools/scan-no-send.sh; ./tools/run-red.sh red; ./tools/run-red.sh green; python3 tools/check-contracts.py; python3 evals/run-local.py; ./tools/check-doctrine-drift.sh; }
a=$(run_all 2>&1 | shasum -a 256 | cut -d' ' -f1)
b=$(run_all 2>&1 | shasum -a 256 | cut -d' ' -f1)
echo "command: tools/rerun.sh (lints, scans, red, green, contracts, evals, drift), 2026-11-10"
echo "runs=2"
echo "run1=$a"
echo "run2=$b"
[ "$a" = "$b" ] && echo "identical=yes" || echo "identical=no"
