# Research sources

Every research step in this meta reads evidence through a short list of allowed paths and records where each value came from. A value without a read path and a read date is not evidence.

## Allowed

- Social Fetch read requests, inside the budget in research/BUDGET.md and contracts/social-fetch.json.
- Eden post records for Mike's own profiles (posted and scheduled rows, analytics where Eden carries them).
- The repo golden set at ~/Developer/rig-linkedin-studio-luca/golden, read-only, with the repo sha recorded.
- Pages on the public web for pop-culture facts (release dates, air dates, quotes) through websearch or webfetch, with the URL kept on a fact sheet.
- memory/social/pending-metrics.jsonl, read only.
- The ten lv-creator-* corpora as layer-3 references.

## Not allowed

- The linkedin.* REPL global or any direct LinkedIn API call.
- New scraping lanes, browser automation or the repo's patchright and cloak clients.
- Any read on a client account (Ideawake) or a minor's account.
- Copying a number from another skill or memory page without opening its source record.
