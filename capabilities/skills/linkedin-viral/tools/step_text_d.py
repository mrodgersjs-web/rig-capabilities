"""Second hand-rewrite of the 12 bullets still six words or fewer after fixcold. Key: current text."""
S = {
"Read today's rows from plan/slot-ledger.json": "Read today's rows from plan/slot-ledger.json and skip any row whose lane is off for the day (Sunday personal, per guard/lanes.json)",
"Apply loop/PROMOTE.md to measured posts only": "Apply the promotion rule in loop/PROMOTE.md to posts that have a t+24h row in research/own-history.jsonl, and to no other post",
"Propose text with draft/voice-rig-page.json": "Propose the new section text in the RIG page voice from draft/voice-rig-page.json, one proposal per section with its old text beside it",
"Write profile/page-audit-<date>.md from profile/page-audit.template.md": "Write profile/page-audit-<date>.md by filling every heading of profile/page-audit.template.md, with a dated source line under each finding",
"Read drafts/<id>/draft.json and its format field": "Read drafts/<id>/draft.json and copy its format field and sha12 into drafts/<id>/visual-decision.json before choosing",
"Load the claim rules from gates/claim-lint.rules.json": "Load the claim rules from gates/claim-lint.rules.json and note the rules file sha256 in drafts/<id>/claim-lint.json",
"Run lv-engage-comment-draft once per post": "Run lv-engage-comment-draft once per target post, passing the post URL and the text Social Fetch returned",
"Read measure/scorecard-<iso>.json and calibrate/result-<date>.json": "Read measure/scorecard-<iso>.json and calibrate/result-<date>.json for the same week; if either is missing, apply the kill rule",
"Run python3 tools/check-artifact.py lv-visuals-brief drafts/<id>/brief.json": "Run python3 tools/check-artifact.py lv-visuals-brief drafts/<id>/brief.json and fix any field it names before the stage ends",
"Build candidates from engage/targets.json and network/warm/*.json": "Build the candidate list from engage/targets.json and network/warm/*.json, one row per person with the file that named them",
"Save drafts/<id>/infographic.json with figures_from_claims true": "Save drafts/<id>/infographic.json with layout, labels, alt text and figures_from_claims true once every figure matches claims.json",
"Compare with approved_sha12 in handoff/<id>/eden-draft.json": "Compare the computed sha12 with approved_sha12 in handoff/<id>/eden-draft.json; any difference is drift, never a match",
}
