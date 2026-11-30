---
name: linkedin-viral
description: LinkedIn GTM and viral content OS (draft-only): 18 stage metaskills, 112 step skills, RIG LinkedIn Studio, 36 GitHub repos, and 21,021-comment SocialFetch corpus.
---

# /linkedin-viral (v2.0 — 18 Stage Metaskills, 112 Step Skills)

Contract in five lines:

1. **Draft only:** every outward step (post, auto-first-comment, LinkedIn Group repost, comment, reply, connection note, DM, profile edit) ends at an approval packet (`awaiting_approval` or `held`) with `sha12`. FeedHive publishes only after Mike approves the exact text (workspace queue, approvals ON; Eden retired as publisher 2026-11-26).
2. **Register discipline:** `personal` (`@mike-rodgers-ai`) is pop culture only (4-6x reach); `rig_page` (`Rodgers Intelligence Group`, org `113349631`) owns enterprise offers, AI ops, and website funnels (`www.rodgersintelligence.com/jobsearch`).
3. **Refuse:** job-search hiring outreach goes to `traject-os`, client accounts to `ideawake-linkedin-weekly`, minors to their own lane.
4. **3-Layer Hierarchy:** Layer 1 `/linkedin-viral` -> Layer 2 **18 Stage Metaskills** (`lv-stage-*`) -> Layer 3 **112 Step Skills** (`lv-*`, 76 core + 36 v2 GTM/Studio/SocialFetch/Groups/Funnel skills). Load one stage metaskill and one step skill at a time.
5. **Start & Resume:** every run starts at `lv-guard-preflight` (`runs/<date>/preflight.json`); resume from the last line of `runs/<date>/coverage.jsonl`.

## Grounded Intelligence Assets (v2.0, 2026-11-19)

- **SocialFetch 21,021-Comment Corpus:** `~/.rig/live/social-intel/2026-11-19/linkedin-20k-comments/` (synthesis in `references/socialfetch-20k-synthesis.json` & `references/socialfetch-20k-REPORT.md`; X 11,728, LinkedIn 4,956, Reddit 3,580, YouTube 757; N=173,248; 95% SRS-approx MoE +/-0.634% with FPC). Key verdicts: practitioner voice + verifiable receipts win; AI slop/auto-comment spam triggers mute/block (732 hits); zero-click posts + separately approved first-comment UTM/Featured links beat bare link drops; raw group reshares fail while rule-audited native group adaptations work.
- **RIG LinkedIn Studio (`rig-linkedin-studio-luca`, HEAD `177298f7`):** `references/rig-linkedin-studio-audit.json` (86 core modules, 17 MCP tools, 18 growth skills, 6 JTBD workers). **Safety walls enforced by `lv-stage-studio`:** never treat `prospecting_engine.py` `sent` rows as delivery receipts, never treat `proof_generator.py` empty-gate `done` as proof, never treat `adaptive_intelligence.py` / `deviation_integrator.py` synthetic defaults as live evidence, and keep the 12 mutating Luca MCP tools out of callable routes.
- **36 Verified GitHub Repos:** `references/github-repos-36.json` & `references/github-repos-36.md` (36 HTTP-200 verified repos across Claude Code skills, LinkedIn MCP/analytics/carousel tools, and B2B GTM playbooks).
- **2026 LinkedIn GTM Playbook (Rahul Jindal `KoXVl8bA22k` + `claude.rjmediahub.com`):** `references/youtube-playbook-KoXVl8bA22k.md` (9 chapters, 54 timestamped laws, 29 Claude OS guides; creator claims explicitly flagged `UNVERIFIED_CREATOR_CLAIM`).

## Common asks

| Ask | Stage Metaskill / Entry |
|---|---|
| run today | `lv-stage-learn` -> `lv-run-daily` |
| write a post + first comment | `lv-stage-plan` -> `lv-stage-hooks` -> `lv-stage-draft` -> `lv-stage-gtm-funnel` (`lv-gtm-funnel-first-comment-value-drop`) |
| repost to optimal LinkedIn Groups | `lv-stage-groups-repost` (`lv-groups-repost-discover` -> `rules-audit` -> `audience-fit` -> `adaptation-draft` -> `stagger-plan`) |
| drive traffic to website offer (`/jobsearch`) | `lv-stage-gtm-funnel` (`lv-gtm-funnel-icp-offer-lock` -> `landing-alignment` -> `first-comment-value-drop` -> `lv-launch-utm-link-check`) |
| run RIG LinkedIn Studio engines | `lv-stage-studio` (`lv-studio-factledger` -> `definition-of-good` -> `proof-generator` -> `mcp-bridge`) |
| mine audience demand & wish-they-saw gaps | `lv-stage-social-intel` (`lv-social-intel-audience-demand` -> `wish-gap` -> `slop-calibration`) |
| gate and assemble approval packet | `lv-stage-gate` -> `lv-gate-approval-packet` |
| verify approval & sequence post + comment + repost | `lv-stage-handoff` (`lv-launch-approval-verify` -> `lv-launch` -> `lv-launch-first-comment-sequence` -> `lv-launch-repost-handoff`) |

## 18 Stage Metaskills (112 Step Skills)

| # | Stage Metaskill (Layer 2) | Stage | Entry Step (Layer 3) | Steps |
|---|---|---|---|---|
| 1 | `lv-stage-guard` | `guard` | `lv-guard-preflight` | 5 |
| 2 | `lv-stage-strategy` | `strategy` | `lv-strategy` | 4 |
| 3 | `lv-stage-studio` | `studio` | `lv-studio-factledger` | 10 |
| 4 | `lv-stage-research` | `research` | `lv-research-own-history` | 7 |
| 5 | `lv-stage-social-intel` | `social-intel` | `lv-social-intel-audience-demand` | 6 |
| 6 | `lv-stage-gtm-funnel` | `gtm-funnel` | `lv-gtm-funnel-icp-offer-lock` | 7 |
| 7 | `lv-stage-plan` | `plan` | `lv-plan` | 5 |
| 8 | `lv-stage-hooks` | `hooks` | `lv-hooks` | 4 |
| 9 | `lv-stage-draft` | `draft` | `lv-draft` | 8 |
| 10 | `lv-stage-visuals` | `visuals` | `lv-visuals` | 5 |
| 11 | `lv-stage-gate` | `gate` | `lv-gate` | 9 |
| 12 | `lv-stage-handoff` | `handoff` | `lv-launch` | 11 |
| 13 | `lv-stage-groups-repost` | `groups-repost` | `lv-groups-repost-discover` | 7 |
| 14 | `lv-stage-engage` | `engage` | `lv-engage` | 5 |
| 15 | `lv-stage-network` | `network` | `lv-network` | 4 |
| 16 | `lv-stage-profile` | `profile` | `lv-profile` | 3 |
| 17 | `lv-stage-measure` | `measure` | `lv-measure` | 5 |
| 18 | `lv-stage-learn` | `learn` | `lv-distribute` | 7 |

## Gates & Hard Floors

- Outward gate chain (mandatory, ordered): `SlopMonster / lv-gate-slop` -> `li_post_gate.py` -> `lv-gate-claim-lint` -> `rig-s1gate` (hosted Jev >= 0.90 / PASS with non-empty `subject`). Any FAIL blocks; DEFERRED = held.
- Every outward action (main post, auto-first-comment, each LinkedIn Group repost, DM, reply, profile edit) carries its own `sha12` hash and stays `awaiting_approval` until Mike approves the exact text.
- Doctrine digest: `guard/DOCTRINE-DIGEST.md`. Lanes: `guard/lanes.json`. Run root: `~/.rig/runs/linkedin-viral/<date>/`.

<!-- skill-surface:BEGIN -->
## Layer map (Aside skill surface)
This is visible meta-skill #16 of Mike's 83 layer-1 metas. Its 57 skills and 112 sub-skills include explicitly pinned picker commands and live in `/Users/rig128gb/.aside/u/0/skill-library/<name>/SKILL.md`; the full map with paths is `LAYERS.md` next to this file. Most-used children: `rig-daily-linkedin-post`, `linkedin-cross-platform`, `linkedin-growth-engine`, `analytics-dashboard`, `comment-ambassador`, `content-matrix`. Call any child directly as `/<name>`. Route a task: `/Users/rig128gb/.rig/bin/skill-surface route "<task>"`.
<!-- skill-surface:END -->
