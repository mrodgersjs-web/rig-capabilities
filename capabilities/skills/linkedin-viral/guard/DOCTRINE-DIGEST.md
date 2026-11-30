# Doctrine digest, lane linkedin

Built 2026-11-10 by reading the files below with a script (/tmp/v1gen.py copied into tools/build-digest.py). Each line quotes the binding source text and gives its line number at read time. Em dashes in source text are rendered as -- because this lane bans the character. If a hash in guard/doctrine-hashes.json moves, this digest is stale and lv-guard-preflight re-reads the changed file before any work.

## Binding rules

- The 2026-09-23 freeze is over; read-only and driven work allowed again: "*LINKEDIN FREEZE LIFTED (Mike, 2026-10-02). The 2026-09-23 19:40 freeze is over. linkedin.com may now be read," (linkedin-safety line 6)
- Unfreezing never pre-approved content: "- Write lanes are NOT blanket-unblocked. Nothing posts, comments, follows, connects, DMs, or sends without Mike approving the e" (linkedin-safety line 9)
- Comment cap and follow cap hold: "lows/day, <=5 comments/day (each different and specific), no bursts. Everything through prepare-and-approve. The James lan" (linkedin-safety line 17)
- Stop for the day on throttle signals: "- Stop-on-throttle: redirect to /login or /checkpoint, HTTP 999, CAPTCHA, or 'unusual activity' -- stop immed" (linkedin-safety line 16)
- Single lane lock: "- ONE LinkedIn lane at a time, every lane (run ~/.applypilot/recruiters/preflight.py or equivalent before any LinkedIn" (linkedin-safety line 21)
- No retry loop on a login page: "the day. Never retry-loop (one lane hit the login page ~73 times at 14:36 on 10-27). Never sign in or pick an accou" (linkedin-safety line 23)
- Identity guard on mike-rodgers-ai: "- Identity guard before any LinkedIn step, as of the 2026-10-02 lift: the session must be signed in as `mike-rodgers-ai` for Mi" (linkedin-safety line 15)
- Exact-text approval for outward items: "- Nothing outward without explicit approval on the exact text: Mike approves every batch (profile edits, endorsement/recommendation asks, connection re" (outward-actions line 6)
- Profile edits stay with Mike: "jev id). Still Mike's (he did NOT move these): deploys, spend beyond the council limit, profile edits (LinkedIn/Upwork/Instagram), cred" (outward-actions line 23)
- Quiet hours scope: "26-10-25. Quiet hours govern pings to Mike, not outward sends. A send whose worst case is a page receipt may proceed inside the wind" (outward-actions line 35)
- Eden is the publisher of record: "1. Eden (`rodgemd1-s-workspace`) is the sole feed publisher of record for LinkedIn (`@mike-rodgers-ai` and `Rodgers Intelligence Group`), Instagram" (COMMON-GATES line 608)
- Postiz disabled: "3. Postiz remains disabled on both the RIG LinkedIn page and Instagram (`@rodgemd1`); Path Social (`vip@pathsocial" (COMMON-GATES line 610)
- Approval is not a gate waiver: "ed, and a human yes never converts a failed gate into a pass. 'Gate held; item shipped' is forbidden phrasing -- say HELD (or re-gated)," (COMMON-GATES line 559)
- Text bar 0.90: "is unchanged - 0.90 and stays 0.90 (do not self-tighten to 0.92), and at a boundary read inside" (COMMON-GATES line 41)
- Personal lane is pop culture only: "l lane is POP CULTURE ONLY (Mike's ruling, 2026-11-03, standing)" (linkedin-personal line 3)

## How a step uses this digest

A step never quotes doctrine from memory. It cites the rule by file and line from this list, and when the wording matters it opens the source file at that line. The digest is an index of the binding text, not a replacement for it.

## Sources

- linkedin-safety: ~/.aside/u/0/doctrine/linkedin-safety.md, sha256 4a4e660bace0f49f9c170fe971a138ddf1b7a5c52261b640aa22fb3c6652e77f, 6920 bytes, read 2026-11-10
- outward-actions: ~/.aside/u/0/doctrine/outward-actions.md, sha256 cc0d84b1cb24a324bf0180d20570b4613fb9ebc19f4a06fa2ef9b4e451f48b92, 22559 bytes, read 2026-11-10
- COMMON-GATES: ~/.aside/u/0/memory/social/COMMON-GATES.md, sha256 c406414272d6d3b06f55c00ac5e8bac01b91665ebe823be7e9f892a1ac993ac3, 75574 bytes, read 2026-11-10
- linkedin-personal: ~/.aside/u/0/memory/social/linkedin-personal.md, sha256 7de899120253ad29848fb541d51c281c3f040d9a452db43750ddfa31011376ea, 38311 bytes, read 2026-11-10
