# Stage rules, one per stage

Every step ends with "Apply the <stage> stage rule". The rule lives here once, so a step never carries a line that does not fit it.

## Coverage line (defined once)

Every stop, skip or finish writes one JSON line to `~/.rig/runs/linkedin-viral/<date>/coverage.jsonl`:
`{"step": "<name>", "result": "done|skipped|stopped|held", "reason": "<short code>", "artifact": "<path or null>", "at": "<ISO time from the time tool>"}`.

## guard
lv-guard-preflight alone writes `runs/<date>/preflight.json` (the one preflight path). The other guard steps write their own file and lv-guard-preflight reads them.
## strategy
Record each strategy change with its dated source so lv-learn-retro can trace it.
## research
Stamp the output with a checked date and the read path per field, as research/staleness.json requires.
## plan
Run `bash tools/lint-plan.sh <week file>` and keep a slot held if it exits non-zero.
## hooks
Tag every kept hook with its class from research/hook-taxonomy.json and the draft id it belongs to.
## draft
Leave status at draft. Validation runs once per step, at its done-test.
## visuals
A brief or render request is the output; no file is uploaded from this meta. The hosted image gate runs at lv-gate-image.
## gate
Hosted checks (register fit, viral risk, image) write label, probabilities and decision id, or DEFERRED with status held. Local checks (claim lint, slop, score, reword, approval packet) write findings and exit codes only.
## handoff
Pre-launch steps stop at the packet on disk (`packets/<id>.json`, `handoff/<id>/eden-draft.json`); Eden is the next lane. lv-launch-readback runs after Eden reports live and only reads.
## engage
Bundle results into a dated batch with status draft and stop. The actor on an approved comment or reply is named in handoff/BOUNDARY.md.
## network
Hold any candidate that matches the outward-guard ledger read as a duplicate draft.
## profile
Keep every change at draft; profile edits are Mike's floor (profile/EDIT-FLOOR.md).
## measure
Write no_source with a reason for any metric the read path does not carry (measure/metrics.json).
## run
lv-run-daily and lv-canvas-sync: assemble and record; nothing is sent and the live board is held for Mike.
## distribute
Every repurposed target ends as a draft in its own lane.
## learn
Name the file each lesson or decision changes in changes_file.

## studio
Use pinned source plus local exports or isolated fixtures; deny mutations; no publisher imports, shared ledger edits or install.

## social-intel
Use SocialFetch for social research, with budgets, provenance, dedupe and explicit bias. No private group scraping or identifiable downstream targeting.

## gtm-funnel
Only rig_page for the jobsearch service, one verified offer/CTA, privacy-safe tracking, opt-in-only resource delivery and held packets.

## groups-repost
Rule and actor eligibility outrank score or schedule. Proposal only, one pilot max, no joins; stop on ambiguity or friction.
