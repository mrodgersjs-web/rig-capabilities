"""Hand rewrites of short procedure bullets, handoff through learn."""
W = {
'lv-launch': {
 'If no approval exists stop with awaiting_approval': 'If packets/<id>.json has no approval record from lv-launch-approval-verify, stop with status awaiting_approval',
 'Run the same-day guard again': 'Re-run lv-plan-same-day-guard for the draft and stop on duplicate',
 'Write the handoff folder and stop': 'Write handoff/<id>/eden-draft.json with status draft and approved_sha12 equal to text_sha12, then stop; Eden is the next lane'},
'lv-launch-approval-verify': {
 'Match sha12, channel and sender': 'Match the approval\'s sha12, channel and sender against packets/<id>.json byte for byte',
 'Write verified or the mismatch': 'Apply handoff/RELAYED-APPROVAL.md (a relayed yes is not an approval) and write result verified or mismatch to handoff/<id>/approval-verify.json'},
'lv-launch-pre-slot': {
 'List items due in the next slot': 'List the packets due in the next slot from plan/slot-ledger.json',
 "Print each check's literal label and probabilities": 'Print each check\'s literal label and probabilities from drafts/<id>/gate.json',
 'Mark held items and why': 'Mark any item with a failed or DEFERRED check held, with the check name',
 'Write the report to the ledger': 'Write runs/<date>/pre-slot.json and run python3 tools/check-artifact.py lv-launch-pre-slot on it'},
'lv-launch-golden-hour': {
 'List likely first comments by type': 'List likely first comments by commenter type from engage/REPLIES.md',
 'Draft a reply for each type': 'Draft one reply per type into handoff/<id>/golden-hour.json with status awaiting_approval; the window length is PROPOSED in config/proposed.json'},
'lv-launch-readback': {
 "Read the published text from Eden's record": 'Read the live text from Eden\'s post record (contracts/eden.json reads_back), never from linkedin.com',
 'Normalise and compute sha12': 'Normalise whitespace and run bash tools/sha12.sh on it',
 'Compare with the approved hash': 'Compare with approved_sha12 in handoff/<id>/eden-draft.json',
 'Log match, or drift with a diff': 'Write result match or drift with a word diff to handoff/<id>/readback.json'},
'lv-engage': {
 "Pull each post's text through Social Fetch": 'Read each target post\'s text through Social Fetch (contracts/social-fetch.json, read-only)',
 'Hand each to the comment draft step': 'Run lv-engage-comment-draft once per post',
 'Assemble the batch with at most five': 'Assemble engage/batch-<date>.json with at most five comments (guard/caps.json) and run python3 tools/check-comment-similarity.py on it'},
'lv-engage-comment-draft': {
 'Read the post fully': 'Read the whole post text returned by Social Fetch, not the preview',
 'Name the one detail to respond to': 'Name the one detail only that post says in cited_detail (engage/SPECIFICITY.md)',
 'Run claim-lint and slop checks': 'Run python3 tools/lint-draft.py on the comment text as a one-case file',
 'Save with sha12 and status draft': 'Save engage/comments/<id>.json with sha12 from bash tools/sha12.sh and status draft; length is PROPOSED in config/proposed.json'},
'lv-engage-reply-draft': {
 'Read new comments on the post': 'Read new comments on Mike\'s post through Social Fetch',
 'Classify each commenter': 'Classify each commenter with engage/triage.json; hiring contacts route mike_only and get no draft here',
 'Bundle into a packet': 'Bundle the replies into engage/replies-<post>.json with status awaiting_approval'},
'lv-engage-target-list': {
 "Add accounts that engaged with Mike's posts": 'Add handles that commented on Mike\'s posts in research/own-history.jsonl, with last_engaged dates',
 'Add pillar-relevant creators with a reason': 'Add creators who post on a pillar in plan/pillars.json, each with a one-line reason and lane; drop entries older than the window in config/proposed.json'},
'lv-engage-inbound-triage': {
 'List inbound items with sender and text': 'List each inbound comment or message with sender and text, one row per line in engage/inbound-<date>.jsonl',
 'Classify: hiring manager, recruiter, buyer, peer, spam': 'Classify each row with a class from engage/triage.json',
 'Route buyers to the GTM lane': 'Set route from engage/triage.json: buyers to the GTM lane, hiring contacts mike_only, then run python3 tools/check-artifact.py lv-engage-inbound-triage on the file'},
'lv-network': {
 "Read the week's goals per lane": "Read the week's goals per lane from strategy/LANE-STRATEGY.md",
 'Build candidates from engagers and warm paths': 'Build candidates from engage/targets.json and network/warm/*.json',
 'Rank by reason strength': 'Rank by reason strength, drop any ledger match per network/ledger-read.spec.json, and write network/week-<iso>.json'},
'lv-outreach': {
 'Write the note from source facts only': 'Write the note from the source_facts list only, employer names per network/EMPLOYER-NAMING.md',
 'Save with sha12 as a packet': 'Save network/notes/<id>.json with sha12 and run python3 tools/lint-note-claims.py on a one-case file built from it'},
'lv-outreach-follower': {
 "Confirm the follower fits the lane's audience": 'Confirm the follower fits the lane audience in guard/lanes.json; a job-search contact goes to traject-os',
 'Save each touch as its own packet': 'Save each touch from network/follower-sequence.json as its own packet with terminal packet in network/follower/<id>.json'},
'lv-network-warm-path': {
 'Rank paths by relationship evidence': 'Rank paths by the evidence in each row\'s source_file',
 'Mark paths older than the staleness window': 'Mark rows whose data_date is older than the window in research/staleness.json',
 'Write the map': 'Write network/warm/<target>.json and run python3 tools/check-artifact.py lv-network-warm-path on it'},
'lv-profile': {
 'Compare each section with the corpus': 'Compare each section with users/mike-career-answers-corpus.md row by row',
 'Propose text using only confirmed facts': 'Propose text using only ticked corpus rows (profile/FACT-SOURCE.md)',
 'Keep disputed figures out': 'Leave out any figure Mike gave two answers for and note the dispute',
 'Write the audit and the edit packet': 'Write profile/personal-audit-<date>.md from profile/personal-audit.template.md and hand fields to lv-profile-edit-packet'},
'lv-profile-company-page': {
 'Use the newest dated page read': 'Use the newest dated read of the RIG page; a read older than 30 days is re-read first',
 'Check each section against the lane strategy': 'Check each section against the RIG page section of strategy/LANE-STRATEGY.md',
 'Propose text in the page voice': 'Propose text with draft/voice-rig-page.json',
 'Tie featured items to ladder rungs': 'Tie each featured pick to a rung in measure/ladder.json per profile/FEATURED.md',
 'Write the audit and packet': 'Write profile/page-audit-<date>.md from profile/page-audit.template.md'},
'lv-profile-edit-packet': {
 'List each proposed change': 'List each field change from the audit file',
 'Attach old and new text': 'Attach old and new text per field (profile/edit-packet.schema.json)',
 'Attach the source row for each fact': 'Attach the corpus row id each fact rests on',
 'Compute sha12 per new text': 'Run bash tools/sha12.sh on each new text',
 'Validate and save as awaiting approval': 'Save profile/edit-packet-<date>.json with status awaiting_approval; profile/EDIT-FLOOR.md holds'},
'lv-measure': {
 'List posts with reads due': 'List posts with reads due from the pending-metrics queue (measure/pending.schema.json)',
 'Read each metric by its stated path': 'Read each metric by its read path in measure/metrics.json',
 'Write value, source, window and read date': 'Write measure/pass-<date>.json rows with metric, value, source and read_date; a missing field is null with a reason'},
'lv-measure-t24': {
 'Read the metrics by the stated path': 'Read the metrics at 24 hours or later after live, through Social Fetch or Eden analytics (measure/T24.md)',
 'Join by draft id': 'Join each read to its draft by draft_id',
 'Append to own-history': 'Append one row per post to measure/t24-<date>.jsonl and research/own-history.jsonl'},
'lv-measure-scorecard': {
 'Run measure/build-scorecard.py for the week': 'Run python3 measure/build-scorecard.py research/own-history.jsonl for the week',
 'Fill each rung from measured rows': 'Fill each rung from measured rows only',
 'State the furthest rung moved per lane': 'State the furthest rung moved per lane',
 'Show no_source rows as such': 'Show a row the read path does not carry as no_source with a reason',
 'Save the scorecard': 'Save measure/scorecard-<iso>.json and run python3 tools/check-artifact.py lv-measure-scorecard on it'},
'lv-measure-register-split': {
 'Group by register': 'Group own-history rows by register_tag: pop culture and other',
 'Report count and median per group': 'Report count and median comments per post per group from measure/REGISTER-SPLIT.md',
 'State the sample size beside every figure': 'Write n= beside every figure in measure/register-split-<date>.md'},
'lv-measure-calibration': {
 'Join predictions to outcomes by draft id': 'Join predictions to t+24h outcomes by draft_id (calibrate/join.spec.json)',
 'Compute band hits and Brier': 'Run python3 calibrate/run.py on the joined file',
 'Compare gate score rank with outcome rank': 'Compare gate score rank with outcome rank per calibrate/SCORE-VS-OUTCOME.md',
 'Write the result with pair count': 'Write calibrate/result-<date>.json with pairs and brier, or insufficient true below calibrate/min-sample.json'},
'lv-distribute': {
 'Confirm the post is approved or live': 'Confirm handoff/<id>/readback.json shows match before any repurpose',
 'Pick target lanes that fit the register': 'Pick target lanes from contracts/cross-platform.json that fit the register; each target ends as a draft'},
'lv-learn-retro': {
 'Read the scorecard and calibration result': 'Read measure/scorecard-<iso>.json and calibrate/result-<date>.json',
 'List what moved and what did not': 'List what moved and what held under the headings of loop/RETRO.template.md',
 'Choose one decision': 'Choose one decision and write changes_file: with the file it edits',
 'Write the retro': 'Write loop/retro-<iso>.md and run python3 tools/check-artifact.py lv-learn-retro on it'},
'lv-learn-golden-set': {
 'Apply the promotion criteria to measured posts': 'Apply loop/PROMOTE.md to measured posts only',
 'Tag hook class and pillar': 'Tag hook class from research/hook-tags.jsonl and pillar',
 'Remove entries whose evidence was corrected': 'Remove entries whose t+24h row was corrected',
 'Update the index': 'Append to golden/own-<lane>.jsonl under the run root and run python3 tools/check-artifact.py lv-learn-golden-set on it'},
'lv-learn-kill-list': {
 'Write the list': 'Write loop/kill-list-<date>.json per loop/kill-list.schema.json with population_checked true',
 'Put retirements on the canvas as decisions': 'Hand retirements to lv-canvas-sync as decision cards; the file stays the record'},
'lv-run-daily': {
 'Read the slot ledger for today': "Read today's rows from plan/slot-ledger.json",
 'Assemble packets and stop for approval': 'Assemble packets, write runs/<date>/coverage.json with sent 0, and run python3 tools/check-artifact.py lv-run-daily on it'},
'lv-canvas-sync': {
 'Write the sync record': 'Run python3 tools/canvas-sync.py --store file and write runs/<date>/canvas-sync.json with expected and read_back counts'},
'lv-learn-lesson': {
 'State the observation in one sentence': 'State the observation in one sentence in loop/lessons.jsonl',
 'Attach the evidence file': 'Attach the evidence file path that exists under the run root',
 'Name the file the lesson changes': 'Name the file the lesson changes in changes_file',
 'Validate and append': 'Append the row and run python3 tools/check-artifact.py lv-learn-lesson loop/lessons.jsonl'},
}
