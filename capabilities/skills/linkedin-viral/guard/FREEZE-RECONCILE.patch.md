# Patch: remove the stale freeze block from the linkedin-viral meta card

Applies to the staging copy of the card only (meta/linkedin-viral/SKILL.md). The live card at ~/.aside/u/0/skills/user/linkedin-viral/SKILL.md is not edited in this run.

## Stale text

The v0 card's "Freeze check" section tells an agent that nothing touches linkedin.com "while the freeze stands". Read literally, it halts read-only measurement and research that doctrine has allowed since the lift.

> Freeze check: nothing touches linkedin.com while the freeze stands.

## Replacement text

> Guard check: the 2026-09-23 freeze was lifted on 2026-10-02 (doctrine/linkedin-safety.md line 6). Reads are allowed through Social Fetch and Eden records. Every write (post, comment, follow, note, DM, profile edit) still ends at a draft and an approval packet in this meta. This meta never drives the browser; the owner's gated run uses linkedin-site-mechanics.

## Source of the lift

- File: ~/.aside/u/0/doctrine/linkedin-safety.md, line 6, "LINKEDIN FREEZE LIFTED (Mike, 2026-10-02)".
- Same file, line 9: write lanes are not blanket-unblocked; the lift restored the ability to run, not approval of content.
- Hash of the file at read time is in guard/doctrine-hashes.json.
- Why the patch matters: the v0 weakness list (design/linkedin/V0.md, item 1) records agents halting allowed work because of this line.
