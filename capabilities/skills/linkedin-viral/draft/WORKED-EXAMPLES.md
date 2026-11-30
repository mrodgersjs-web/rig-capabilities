# Worked examples, one per lane

Both examples are SYNTHETIC. No real post, metric or approval was read to write them; every id and score below is a made-up value that shows the shape of the records, not a measurement.

## Example 1: personal lane

### Idea

Slot plan/week-2026-W47.json, Tuesday, pillar "90s sitcoms", format text. Seed from plan/backlog: the thirtieth anniversary of a sitcom episode, with a fact sheet in research/fact-sheets/ giving the title, the year and an exact quote checked against a public script archive. The register check in guard/lanes.json says pop culture only, so the idea carries no business point and no AI talk.

### Draft

Hook line: "Thirty years ago tonight, a sitcom taught me how to lose a board game gracefully." Body: three short lines about watching it with family, one line about Birch stealing a game piece last week, and a close that asks readers which episode they still quote. Status draft, sha12 computed by tools/sha12.sh on the normalised text. The claims table lists one claim, the air date, with the fact sheet path and the checked date. Voice card used: draft/voice-personal.json.

### Gate record

SYNTHETIC record in drafts/ex-personal/gate.json: claim_lint pass (one claim, sourced), register_fit pass, viral_risk labels and probabilities from hosted Jev, slop pass, image not applicable, same_day_duplicate pass against Eden's posted and scheduled rows, score recorded as input only, approval empty. The draft goes to lv-gate-approval-packet and stops there with status awaiting_approval in the packet.

## Example 2: RIG page lane

### Idea

Slot for Thursday, pillar "kill criteria for AI pilots", format text. Seed: a buyer phrase from research/icp-language with its source and source date. The register check says enterprise, so the draft follows draft/comms-sequence.json.

### Draft

Five paragraphs mapped to Wound, Mirror, Autonomy, Qualification and Open Loop. The wound line names the mechanism: a pilot with no written kill criteria. The qualification paragraph says the post is not for teams still choosing a vendor. No number appears, so the claims table holds one row for the buyer phrase and its source. Voice card used: draft/voice-rig-page.json. Status draft.

### Gate record

SYNTHETIC record: claim_lint pass, register_fit pass, viral_risk recorded, slop held on one phrase from draft/forbidden.json. The reword protocol in gates/REWORD-PROTOCOL.md replaced that one sentence and kept the rest word for word; the full chain ran again on the new sha12 and passed every local check. Hosted judgments that did not answer would show DEFERRED here and the draft would stay held.
