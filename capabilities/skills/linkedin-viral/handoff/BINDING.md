# What an approval binds

## What an approval covers

- One exact text, identified by its sha12 from tools/sha12.sh.
- One channel: a post, a comment, a reply, a note, a DM or a profile edit.
- One sender account, written in the packet.
- The gate records listed in the packet at the moment of approval, with any failed or deferred check shown.
- The image file named in the packet, by its sha256, if there is one.

## What voids an approval

- Any edit to the text, even one character after normalisation, because the sha12 changes.
- A change of channel or sender.
- A judge, sampler or bar change after approval (calibrate/JUDGE-CHANGE.md); the chain re-runs and a new approval is needed.
- A template shared across several packets being edited; every packet that used it is void.
- An approval read from a relay that cannot be traced to Mike's own words (handoff/RELAYED-APPROVAL.md).
