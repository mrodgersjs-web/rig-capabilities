# An approval is not a waiver

## Rule

A human yes never converts a failed gate (memory/social/COMMON-GATES.md). If Mike approves text that a check failed, the failed gate still stands, the text does not move to Eden from this meta, and the next step is a reword or an explicit decision by Mike recorded in his own words with the failing record shown to him first. An approval given without the failed gate shown beside it is void because it was not informed.

## Report shape

- Line one: the draft id, lane and sha12.
- Line two: every check from gates/chain.json with its literal label and probabilities, failing checks first.
- Line three: the words "failed gate" and the check id whenever any check is not a pass.
- Line four: the approval, if any, with who gave it, where it was read and its timestamp.
- The report never prints a summary verdict above the per-check lines.
