# A card is a claim, the file is the record

## File of record

- Lanes and registers card: guard/lanes.json.
- Gate chain card: gates/chain.json and gates/thresholds.json.
- Metric ladder card: measure/ladder.json and measure/metrics.json.
- Step index card: meta/steps.manifest.json.
- Stop signals card: guard/stop-signals.json.
- Draft-only contract card: guard/DRAFT-ONLY-CONTRACT.md.

Each card's text names the file it summarises. When the card and the file disagree, the file wins and the card is rebuilt from it.

## Not an approval

Moving a card into the Awaiting Mike column, checking a box on a checklist card or dragging a card on the board is not an approval of anything. Approvals are Mike's own words on the exact text, read from his message and written to handoff/approvals.jsonl with the sha12. A card that looks approved is still a claim until that record exists.
