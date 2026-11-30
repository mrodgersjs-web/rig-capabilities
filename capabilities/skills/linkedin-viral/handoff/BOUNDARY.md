# Where this meta stops

## This meta stops here

- The approval packet at packets/<id>.json, status awaiting_approval or approved_text.
- The Eden draft payload at handoff/<id>/eden-draft.json with status fixed to draft.
- The gate records and the claims table beside the draft.
- A line in the slot ledger saying the slot reached the packet.
- There is no send, no schedule call and no publish call is made from any step of this meta.

## Belongs to Eden

Scheduling and publishing belong to Eden, the publisher of record since 2026-10-18 (memory/social/COMMON-GATES.md), and they happen only under Mike's approval of the exact text. The Eden lane, or Mike himself, loads the payload as a draft and acts on it. Read-back after a human publishes comes back to this meta through handoff/readback.spec.json as a read-only comparison.

## Who acts on each approved packet type

This meta is never the actor on any packet type below. It writes the packet and stops.

| Packet type | Path | Actor after Mike's exact-text approval |
|---|---|---|
| post | packets/<id>.json, handoff/<id>/eden-draft.json | Eden (publisher of record since 2026-10-18) |
| first comment | drafts/<id>/first-comment.json | Eden, with the post |
| comment on another post | engage/comments/<id>.json | Mike, or the linkedin-site-mechanics lane under his exact-text approval |
| reply on Mike's post | engage/replies-<post>.json | Mike, or the linkedin-site-mechanics lane under his exact-text approval |
| connection note or DM | network/notes/<id>.json | Mike, or the linkedin-site-mechanics lane under his exact-text approval |
| profile or page edit | profile/edit-packet-<date>.json | Mike only (profile/EDIT-FLOOR.md) |
