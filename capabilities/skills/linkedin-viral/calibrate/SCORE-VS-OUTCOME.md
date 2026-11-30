# Gate score against measured outcome

## Table

| draft_id | gate score | BDF30 | predicted band | t+24h outcome | read_date |
|---|---|---|---|---|---|
| (rows written by lv-measure-calibration) | | | | | |

Column notes:

- gate score: the median-relative score from the gate record.
- BDF30: read from the gate record, not recomputed.
- predicted band: from calibrate/predictions.jsonl.
- outcome: the t+24h band from own-history.

Rows come from gate records and research/own-history.jsonl. A row without a read date is left out. BDF30 is the repo's deviation-from-median score, recorded as an input; it is not a pass mark.

## If the score does not track

If, across at least the minimum sample of joined pairs, the gate score or BDF30 shows no relation to the measured outcome, the report says so in those words: the score tracks neither truth nor outcome for this lane. It does not round that into a weak positive, and it does not drop the score from the chain on its own authority. The finding goes to lv-learn-retro as one decision for Mike, with the table attached, because changing a judge or a bar voids prior passes (calibrate/JUDGE-CHANGE.md).
