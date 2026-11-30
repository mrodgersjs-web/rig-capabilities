# Every gate call names its subject

## Subject

- Each hosted Jev call carries the artifact id (draft id, packet id or case id) as its subject.
- The subject also carries the sha256 hash, or the sha12 for draft text, of the exact bytes judged.
- The gate record stores the subject so the verdict can be tied back to the bytes.

## Empty subject

A gate call with an empty subject produces a verdict about nothing in particular. It cannot be calibrated, cannot be replayed and cannot be matched to an outcome, so it is treated as no gate run at all. The step holds the draft, records the missing subject as the reason, and runs the call again with the id and hash filled in.
