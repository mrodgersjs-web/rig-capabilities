"""Hand rewrites of short procedure bullets, draft through gate."""
W = {
'lv-draft': {
 'Validate against the schema': 'Run python3 tools/check-artifact.py lv-draft drafts/<id>/draft.json once, after the text is final; status stays draft'},
'lv-draft-voice': {
 "Select the lane's approved posts": "Select only posts Mike approved on that lane from research/own-history.jsonl, using their post_id as example_id",
 'Add a never list from his corrections': 'Add a never list to draft/voice-<lane>.json from corrections Mike gave in chat, each with the date he said it'},
'lv-draft-comms-sequence': {
 'List missing parts': 'Compare the draft with the five parts named in draft/comms-sequence.json and list any part with no sentence',
 'Save the map beside the draft': 'Save drafts/<id>/comms-map.json with lane rig_page and exactly five parts, then run python3 tools/check-artifact.py lv-draft-comms-sequence on it'},
'lv-draft-format': {
 'Load the format rules': 'Load the rules for the slot format from draft/format-rules.json (line length, blank lines, hashtag count)',
 'Reflow line breaks and whitespace': 'Reflow line breaks and spaces only, never words, then recompute sha12 with bash tools/sha12.sh and set formatted true'},
'lv-draft-quote': {
 'Verify wording against a source': 'Match the quote word for word against a source read in this run and save speaker, source URL and checked date in drafts/<id>/quote-source.json',
 'Write the take in the lane voice': 'Write Mike\'s take under the quote using the traits in draft/voice-<lane>.json',
 'Add the attribution line': 'End the quote block with the speaker and work, the same text as quote-source.json'},
'lv-draft-first-comment': {
 'Choose the pattern that fits the post': 'Pick link, question or credit from engage/first-comment.json; link only when the post body must stay link-free',
 'Write the comment': 'Write the comment in the lane voice and set parent_id to the draft id it belongs to',
 'Compute sha12 over the exact first-comment text': 'Run bash tools/sha12.sh on the exact comment text and save drafts/<id>/first-comment.json with status draft'},
'lv-draft-claims-table': {
 'Save the table and validate': 'Save drafts/<id>/claims.json and run python3 tools/check-artifact.py lv-draft-claims-table on it; a claim with no source is cut from the draft'},
'lv-draft-carousel-script': {
 'Outline the slides from the idea': 'Outline five to ten slides from the idea, one point per slide, using the layouts in visuals/carousel.template.json',
 'Write alt text per slide': 'Write alt text for every slide in drafts/<id>/carousel.json; a slide with no alt text fails the done test'},
'lv-visuals': {
 'Read the draft and format': 'Read drafts/<id>/draft.json and its format field',
 'If none, record it and exit': 'If the format needs no image, write choice none with the reason and stop this stage for the draft',
 'Set aspect to 16:9': 'Otherwise write choice (single_image, carousel or infographic), set aspect 16:9 and write brief_path to drafts/<id>/brief.json'},
'lv-visuals-brief': {
 'Describe the concept in two sentences': 'Write the concept in two sentences that name the post\'s one idea, in the concept field of drafts/<id>/brief.json',
 'Write the negative prompt': 'Write a negative prompt that excludes any likeness of Mike, logos and text-heavy frames (visuals/LIKENESS.md)',
 'Validate against the schema': 'Run python3 tools/check-artifact.py lv-visuals-brief drafts/<id>/brief.json'},
'lv-visuals-carousel': {
 'Read the script and count slides': 'Read drafts/<id>/carousel.json and write its slide count to script_slides',
 'Assign a layout per slide': 'Give each page a layout from visuals/carousel.template.json',
 'Check text fits each zone': 'Check each page\'s text against the zone character limit in the same layouts file and shorten text, never the zone',
 'Write the render request': 'Write drafts/<id>/carousel-render.json with pages equal to script_slides; rendering happens outside this meta'},
'lv-visuals-infographic': {
 'Pick list, comparison or flow': 'Pick layout list, comparison or flow to match the claim shape in drafts/<id>/claims.json',
 'Fit text to zone limits': 'Fit each label inside the zone limits from visuals/infographic-layouts.json',
 'Write alt text': 'Write one alt text that states every figure shown, each figure taken from claims.json',
 'Write the render request': 'Save drafts/<id>/infographic.json with figures_from_claims true'},
'lv-visuals-check': {
 'Run the aspect check': 'Run bash tools/check-aspect.sh <file> and keep its output line',
 'Record file hash': 'Record shasum -a 256 of the rendered file as file_sha256',
 'Write pass or the failing check': 'Write aspect_ok and overlay_matches to drafts/<id>/visual-check.json; any false holds the image'},
'lv-gate': {
 'Load the chain order': 'Load the check order from gates/chain.json and run each check against the same sha12'},
'lv-gate-claim-lint': {
 'Load the rules': 'Load the claim rules from gates/claim-lint.rules.json',
 'Check each source path exists': 'Run test -e on every source path in drafts/<id>/claims.json and record a finding for each missing path',
 'Write findings with line references': 'Run python3 tools/gate-records.py drafts/<id>; it runs tools/lint-draft.py and writes findings with line numbers to drafts/<id>/claim-lint.json (never write this record by hand)'},
'lv-gate-register-fit': {
 'Read the lane and its allowed register': 'Read the lane and its register from guard/lanes.json and the thresholds from gates/thresholds.json',
 'Record ESCALATE at or below the quoted threshold': 'Take 3 live reads with S1GATE_CACHE=0 and build the record with python3 tools/register-fit-record.py drafts/<id> <sample files>; the set governs, the worst label wins'},
'lv-gate-viral-risk': {
 'Record label and probabilities': 'Record each read\'s literal label and probabilities, never a rounded verdict',
 'Compare with the quoted bar': 'Compare with the bar quoted in gates/thresholds.json',
 'Write both reads': 'Write drafts/<id>/viral-risk.json; a DEFERRED read sets deferred true and status held'},
'lv-gate-slop': {
 'Scan for the banned words': 'Run python3 tools/lint-draft.py on the draft text for the banned list in draft/forbidden.json',
 'Scan for em dashes': 'Count em dash characters and write em_dashes; any count above zero fails',
 'Scan for hard forbidden phrases': 'Count hard phrases from draft/forbidden.json into hard_hits',
 'Count soft phrases against the limit': 'Count soft phrases and compare with the soft limit in draft/forbidden.json',
 'Write hits with positions': 'Run python3 tools/gate-records.py drafts/<id>; it writes each hit with its character offset to drafts/<id>/slop.json (never write this record by hand)'},
'lv-gate-image': {
 'Confirm the local visual check passed': 'Confirm drafts/<id>/visual-check.json passes python3 tools/check-artifact.py lv-visuals-check before any hosted call',
 "Record each judge's label": "Record both hosted judges' labels in judges; a missing judge sets deferred true and status held",
 'Treat any diagnostic as information only': 'Keep diagnostic scores in a separate field; they never change the verdict'},
'lv-gate-score': {
 'Apply the single verdict rule': 'Apply calibrate/SINGLE-VERDICT.md: any failed or held input makes the verdict fail',
 'Record inputs and verdict separately': 'Write inputs and verdict as separate fields in drafts/<id>/score.json'},
'lv-gate-reword': {
 'Rewrite only those': 'Rewrite only the sentences named in the failed check, leaving the rest byte for byte',
 'Save original and reword side by side': 'Save drafts/<id>/reword-<n>.json with original, reword, changed_sentences and new_sha12 from bash tools/sha12.sh, then re-run the whole gate'},
'lv-gate-approval-packet': {
 'Validate and save; send nothing': 'Save packets/<id>.json with executor named per handoff/BOUNDARY.md and run python3 tools/check-packets.py on it; no send'},
}
