"""Hand rewrites of short procedure bullets, guard through hooks. Key: step -> {old bullet: new bullet}."""
W = {
'lv-guard-preflight': {
 'Read the dated CURRENT STATUS block of the newest messaging stop file and record which clauses are open for LinkedIn': 'Run bash tools/stop-file.sh: it prints the newest ~/.rig/live/control-plane/MIKE-STOP-ALL-MESSAGING-<date>.md and the line of its last CURRENT STATUS block; read that block and record stop_file and the clauses open for LinkedIn in runs/<date>/preflight.json (no file: stop_file null, decision hold)',
},
'lv-guard-stop-signals': {
 'Attach the list to the executor instruction': 'Copy the eight signals from guard/stop-signals.json into runs/<date>/executor-instruction.json under stop_signals, and write one stop-log row with day_state stopped or clear'},
'lv-strategy-pillars': {
 'Write three example angles per pillar': 'Under each pillar in plan/pillars.json write three example angles in an angles list, each naming a real reference (title and year) so tools/lint-draft.py can match it later'},
'lv-strategy-open-decisions': {
 'Add an expiry date per ask': 'Give each ask in strategy/OPEN-DECISIONS.md an Expires line three daily slots out, per doctrine/mike-time-protocol.md, using strategy/OPEN-DECISIONS.template.md'},
'lv-research-forbidden-list': {
 'Remove duplicates and near-duplicates': 'Drop exact repeats, then drop near-repeats where tools/check-comment-similarity.py scores two phrases at or above its 0.6 threshold',
 'Tag each entry hard or soft': 'Tag each phrase kind hard (blocks at lv-gate-slop) or soft (counted against the limit in draft/forbidden.json)',
 'Write the delta since the last list': 'Write added and removed phrases against the previous research/forbidden-<topic>.json into a delta field, then run python3 tools/check-artifact.py lv-research-forbidden-list on the file'},
'lv-research-pop-calendar': {
 'Record title, date, type and source URL': 'For each entry write title, date, type (anniversary, release, event) and source_url, one JSON row per line in plan/pop-calendar.jsonl',
 'Drop entries older than today': 'Drop rows whose date is before today as given by the time tool, never a date typed from memory',
 'Write the calendar and the checked date': 'Stamp every row with checked_date and run python3 tools/check-artifact.py lv-research-pop-calendar plan/pop-calendar.jsonl'},
'lv-research-niche': {
 'Group by problem and count occurrences': 'Group the phrases by the buyer problem they describe, write the problem field on each row, and keep the count of rows per problem in the run log'},
'lv-research-creator-corpus': {
 'Read only that corpus': 'Read only research/pattern-<name> inputs listed in research/SOURCES.md for that creator; any other source is skipped and noted under Not copied'},
'lv-research-eden-discover': {
 'Query Eden discover for each pillar': 'Ask Eden discover (contracts/eden.json, read side) once per pillar in plan/pillars.json; this is a read, nothing is created in Eden',
 'Tag each with lane and register': 'Tag each idea with lane and register from guard/lanes.json; an enterprise idea goes to the rig_page lane, never personal',
 'Append to the idea backlog': 'Append each idea as one row with source eden_discover to plan/backlog.jsonl, then run python3 tools/check-artifact.py lv-research-eden-discover plan/backlog.jsonl'},
'lv-plan': {
 'Assign pillar and format per filled slot': 'Give each filled slot a pillar from plan/pillars.json and a format from plan/matrix.json, preferring an untried cell when two fit',
 'Run tools/lint-plan.sh and attach the output': 'Run bash tools/lint-plan.sh plan/week-<iso>.json plan/pillars.json and paste its last line into the week file under lint'},
'lv-plan-matrix': {
 "Add this week's planned slots": "Add this week's slots from plan/week-<iso>.json to the count of each pillar and format cell in plan/matrix.json",
 'Mark cells with zero posts as untried': 'Set state untried on every cell whose count is zero so lv-plan can pick it',
 'Mark the most-used cell': 'Set state most_used on the cell with the highest count and write the updated date from the time tool'},
'lv-plan-slot-ledger': {
 'Write the ledger': 'Write plan/slot-ledger.json with one row per slot: state (planned, drafted, packet, empty_ok) and the evidence path that proves it'},
'lv-plan-same-day-guard': {
 'Compare against each row': 'Run python3 tools/same-day-check.py drafts/<id> runs/<date>/same-day-<draft>.json; it reads Eden scheduled, publishing and posted rows read only and compares hook line and headline entities on LinkedIn rows within 24 hours. An unreachable or partial Eden read is DEFERRED, never clear',
 'Log the check even when clean': 'Write runs/<date>/same-day-<draft>.json with rows_checked and result clear or duplicate even when nothing matched'},
'lv-plan-backlog-prune': {
 'Write the top ten per lane': 'Write the ten highest-scored ideas per lane to plan/backlog-ranked.json and move the rest to plan/backlog-archive.jsonl, deleting nothing'},
'lv-hooks': {
 "Read the slot's idea, pillar and format": 'Read idea, pillar and format for the slot from plan/week-<iso>.json and the matching row in plan/slot-to-draft.map.json',
 'Remove any containing a forbidden phrase': 'Drop any variant that holds a hard phrase from draft/forbidden.json, checked with python3 tools/lint-draft.py on a one-case file',
 'Tag each with its class': 'Tag each variant with a class from research/hook-taxonomy.json and keep at least four distinct classes in drafts/<id>/hooks.json',
 'Hand the set to the shootout step': 'Leave drafts/<id>/hooks.json for lv-hooks-shootout and run python3 tools/check-artifact.py lv-hooks drafts/<id>/hooks.json'},
'lv-hooks-pop-reference': {
 'List each reference in the candidate hooks': 'List each film, show, song or person named in drafts/<id>/hooks.json into drafts/<id>/pop-facts.json under references',
 'Record the source link': 'Give each reference a source_url read in this run and the exact quote or fact used, in quote_exact',
 'Remove hooks whose reference cannot be confirmed': 'Remove from hooks.json any variant whose reference has no confirmed source_url, and note the removal'},
'lv-hooks-shootout': {
 'Keep the top three with scores': 'Keep exactly the top three variants with their scores in drafts/<id>/hooks-ranked.json under kept (the count is PROPOSED in config/proposed.json)',
 'Write why each of the rest lost': 'Write each losing variant under lost with a one-line why; if the hosted judge was DEFERRED set deferred true and status held'},
'lv-hooks-taxonomy-tag': {
 'Load the taxonomy classes and examples': 'Load the six classes and their examples from research/hook-taxonomy.json (repo content_intel/hook_taxonomy.py keys, read-only)',
 "Tag each own-history post's first line": 'Tag the first line of each row in research/own-history.jsonl and append one row per post to research/hook-tags.jsonl with class and source',
 'Tag each kept hook': 'Tag each kept hook in drafts/<id>/hooks-ranked.json the same way and run python3 tools/check-artifact.py lv-hooks-taxonomy-tag research/hook-tags.jsonl'},
}
