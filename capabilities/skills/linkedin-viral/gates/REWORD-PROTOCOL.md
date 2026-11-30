# Reword protocol after a failed gate

The gate is never edited to fit the draft. The draft is reworded, narrowly, and the whole chain runs again.

## Side by side

- Save the original text and the reword in drafts/<id>/reword-<n>.json with both sha12 values.
- Mark which sentences changed and which check pointed at each one.
- Keep the failing gate record beside the reword so a reader sees why each change was made.

## What stays word for word

- Every sentence the failing check did not point at stays exactly as written, punctuation included.
- The hook line stays unless the failing check named the hook.
- Claims-table facts stay; a reword may drop a claim but never adds a new one without a new source row.

## Same chain again

- The new text gets a new sha12 from tools/sha12.sh and goes through every check in gates/chain.json, from claim_lint to approval.
- An approval given to the old sha12 does not carry over.
- After two failed rewords the draft stays held and the slot is re-planned by lv-plan.
