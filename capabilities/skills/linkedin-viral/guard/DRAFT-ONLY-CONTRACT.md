# Draft-only contract

Every posting-adjacent step in /linkedin-viral (posting, commenting, connecting, messaging, profile editing) ends on this contract. There is no send step in this meta: no send, no post, no schedule, no publish. Eden publishes, under Mike's approval, outside this meta.

## Terminal state

- The step's last write is a file whose status is one of draft, held, approved_text or awaiting_approval.
- No step writes any other status value. A schema that allows another value fails tools/scan-no-send.sh.
- A held item stays held until a new gate run on new text, never by editing the record.

## Artifact

- The exact text lives in drafts/<id>/draft.json with its sha12 from tools/sha12.sh.
- Media references point at files on disk, never at an upload.
- A claims table (drafts/<id>/claims.json) lists every fact with its source and date.

## Gate record

- drafts/<id>/gate.json holds each check from gates/chain.json with its label, probabilities and decision id.
- A hosted judgment that could not run is recorded as DEFERRED, and the draft is held.

## Approval packet

- packets/<id>.json carries the exact text, sha12, lane, channel, sender account, gate records and any failed or deferred check shown beside the text.
- An approval covers that sha12 on that channel from that sender only; an edit voids it.
- The packet is the end of this meta's work. Loading it into Eden as a draft is the next lane's job, under no send from here.
