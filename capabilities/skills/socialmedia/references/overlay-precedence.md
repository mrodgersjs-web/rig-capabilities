# Overlay precedence: what this estate overrides in the upstream library

Every row is an upstream instruction that does NOT apply here, and the RIG source that wins. When an upstream skill says one of these things, follow the right-hand column and note the override in the run's `packet.json` under `overrides`.

| Upstream says | RIG rule (wins) | Source |
|---|---|---|
| Schedule, queue or publish through **WoopSocial MCP/API** (`scheduling-and-queue`, and 440+ mentions across platform skills) | WoopSocial is not used. Finish the packet, then `/eden-mcp` creates a draft (`draft: true`, no `scheduledFor`). Scheduling is Mike's and lives in Autark. | `memory/USER.md` (scheduling is Mike's, 11-16), `skills/user/eden-mcp` |
| "ALWAYS confirms before scheduling" (interactive confirm) | Drafts only until Mike approves the exact text; approval is a typed act, not a chat confirmation. | `doctrine/outward-actions.md`, `memory/social/COMMON-GATES.md` |
| X/Twitter playbooks: `x-growth`, X half of `thread-writer` and `text-post-and-microblog` | **X `@RodgersRIG` is RETIRED (2026-11-11).** Never restore the session, never OAuth or relink any X account. Use those two craft skills for Threads or LinkedIn only. | `memory/social/x-rodgersrig.md` Current block |
| LinkedIn personal = thought leadership / founder posts | Personal account is **pop-culture only** (Mike 2026-11-03). Enterprise register belongs on the RIG page (Lane B). Empty slot beats wrong register. | `memory/social/linkedin-personal.md` |
| One `brand-profile.md` "with the user's project files" | One profile per lane: `~/.rig/socialmedia/lanes/<lane>/{brand-profile,voice,audience}.md`. Built from Mike's real posts. | This skill, rule 6 |
| "Post this" / "publish now" inside a content skill | Never. The content skill ends at a held packet. | `doctrine/outward-actions.md` |
| Any stat or "fill in numbers" | Sourced to a primary (API, outlet, release date) or cut. Stats filled on instruction are invented and labelled so. | `memory/social/linkedin-personal.md` (2026-11-10 block), `content-research-and-sourcing` |
| AI avatar / stock AI face of the founder | Not a trust signal. Owned assets and the estate's generators; a real person in frame gets the Jev image check. | `memory/USER.md` (10-30), `skills/user/instagramviral` |
| Profile edits (bio, handle, pinned) as part of `profile-optimization` | Profile edits are Mike's floor; this skill drafts the proposed bio and stops. | `doctrine/outward-actions.md` (2026-10-24 grant floors) |
| Paid tools implied (WoopSocial, CapCut, Descript, HeyGen, Synthesia, Opus Clip, Kling, Veo, Runway, Luma, Suno) | No new recurring spend. Use what the estate already has; quote cost before any paid frame; a new subscription is Mike's call. | `memory/USER.md` (spend posture 10-26) |
| Engagement routine actions (follow, comment, DM) | Drafts only. When a lane is authorised to act, its own skill governs caps and stop-on-throttle (`rig-instagram-growth`, `linkedin-site-mechanics`, `rig-instagram-growth` <=30 actions/hour). | `memory/social/COMMON-GATES.md` |
| Minors, partner, clients as content subjects or accounts | Never from this skill. Jacob/Alex: `jacob-x-growth`, `jacobxaccount`; client accounts: `ideawake-linkedin-weekly` or the client lane. | `doctrine/models-and-secrets.md`, `memory/USER.md` |
| Create a scheduled task / recurring routine to keep posting | An agent never creates an Aside routine for this. Offer cadence as a one-line suggestion; Mike schedules in Autark. | `memory/USER.md` (11-16 clause) |
| Social research (what are people saying) | That is `/socialfetch` (read-only, budgeted). This skill consumes its output, never scrapes itself. | `doctrine/social-research.md` |

## What is NOT overridden (follow upstream)

- The craft itself: hooks, dwell formatting, watch-through scripting, carousel structure, storyboard and AV script, thumbnail legibility, hashtag and social-SEO method, analytics honesty.
- Cross-skill handoffs named in each `SKILL.md` (e.g. `linkedin-post-writer` -> `hook-writer` -> `brand-profile`).
- `content-research-and-sourcing` and `platform-specs-and-validation` as mandatory steps before a packet is called ready.
- The 14-topic taxonomy and per-skill `evals/` (use them as the smoke test when a skill is first used on a lane).
- "It never pretends to post" when no publisher is connected: the same honesty applies to Eden.

## Gate rubric map (hosted `rig-s1gate`)

| Artifact | Rubric(s) | Notes |
|---|---|---|
| LinkedIn personal draft | `post.eden` AND `post.viral` | `post.eden` sees `register_fit` (ESCALATE <= 0.40), `post.viral` sees `evidence_grounded` (BLOCK <= 0.40). Both clear or it does not ship. |
| LinkedIn RIG page draft | `post.linkedin` | BLOCK on `proprietary_cast` >= 0.50, `unverified_claim` >= 0.55, `banned_words` >= 0.60. |
| LinkedIn comment | `comment.linkedin` | BLOCK on pushback, sensitive topic, generic filler, unverified claim. |
| Instagram draft | `post.instagram` | BLOCK on `medical_claim` >= 0.5726; ESCALATE on `off_lane` >= 0.65, `first_three_seconds` <= 0.40. |
| Any draft, reach read | `post.viral` | BLOCK on `generic_risk` >= 0.60, `evidence_grounded` <= 0.40. |
| Threads / TikTok / YouTube / Facebook drafts | `post.viral` plus `content-research-and-sourcing` | No lane-specific rubric exists as of 2026-11-24; say so rather than inventing one. |
| This skill's own done-claim | `done.claim` | State = the redacted final message. |

Read `label` and `probabilities`; quote the number; a BLOCK is a stop and approval does not waive it. Any judge or bar change voids earlier PASSes.
