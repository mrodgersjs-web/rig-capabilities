# One verdict, many inputs

## Inputs

- Every check result from gates/chain.json, with label and probabilities.
- The median-relative score and BDF30, as numbers.
- The claims table status.
- The same-day guard result.
- The image gate result when there is an image.

## Verdict

The draft gets one verdict: pass or fail. It is pass only when every check in the chain passed; any fail or DEFERRED makes it fail and the draft is held. Scores are inputs shown beside the verdict, never a second verdict, so a reader is not left weighing a high score against a failed check. This follows the operator review in the Definition of Good, which asked for one answer per draft.
