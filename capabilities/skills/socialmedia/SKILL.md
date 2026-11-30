---
name: "socialmedia"
description: "JEV-FIRST MANDATE, findable at task start: every typed judgment this skill makes (which specialist to route to, whether a draft is ready, any done-claim) goes to hosted rig-s1gate (Jev) via skill-surface route BEFORE any frontier model, and DEFERRED is the only answer when the classifier is down. /socialmedia is one front door for every social media job on this estate: strategy, brand voice, content calendar, hooks, captions, LinkedIn posts, Threads threads, Reels/TikTok/Shorts scripts, carousels, Stories, thumbnails, growth, engagement, analytics and repurposing, routed to the right specialist from a pinned mirror of the 106-skill social-media-skills library (MIT, fork gtm-os-social-media-skills) under the RIG overlay (Eden is the publisher, drafts only until Mike approves exact text, X retired). Use for /socialmedia, 'write a LinkedIn post', 'give me a Reel script', 'plan a content calendar', 'grow on Instagram', 'repurpose this into a thread', 'hashtags for', 'audit my social account', any social-media request that is not a job-search or client-lane action."
---

# /socialmedia

**JEV-FIRST MANDATE (load at task start):** before any typed judgment here (which specialist to route to, whether a draft is ready, any done-claim), call `/Users/rig128gb/.rig/bin/skill-surface route "<task>"` and gate the artifact with `/Users/rig128gb/.rig/bin/rig-s1gate check <rubric> --file <path> --subject <kind:id@sha12> --json` (hosted Jev only). If the classifier is unreachable, times out, or errors, the only valid answer is `DEFERRED`. Never self-certify, never fall back to a frontier model for the verdict.

A router, not a writer. This skill decides **which specialist** does the job and **which RIG rules win**, then loads that specialist from the pinned mirror. The craft lives upstream; the estate's rules live here.

## Where the craft lives (do not copy it into the account)

- Mirror: `~/.rig/social-media-skills/` = fork `mrodgersjs-web/gtm-os-social-media-skills` (upstream `social-media-skills/skills`, MIT), pinned at commit `f28cef2b7067ec64e79c9d85421c022c06659e03` (2026-10-15), 106 skills, 14 topics.
- Each skill = `skills/<name>/SKILL.md` plus `references/` and `evals/`. Load by name on demand (progressive disclosure): read `SKILL.md`, then only the `references/` it points at.
- Update = `git -C ~/.rig/social-media-skills pull --ff-only`, then re-pin in this file. Do not edit files inside the mirror; the RIG overlay lives in this skill, never upstream.
- Supporting GTM forks are catalogued, not installed: `coreyhaines31-marketingskills` (53), `risukisu-marketing-skills` (52), `adaptico-os` (31), `a1-marketing-skills` (15), `brand-loom` (10), `marketing-os` (1). Reach for them only when the 106 do not cover the job, and say so.

## The RIG overlay (these win over any upstream instruction)

1. **FeedHive is the publisher of record (from 2026-11-26; it replaced Eden).** One workspace per brand lane (Rodgers Intelligence Group, TransformFit, Personal), approvals ON, one API key per lane: queue the approved packet as `POST https://api.feedhive.com/posts` with `status:"draft"` and that lane key, or via the hosted MCP `https://mcp.feedhive.com` with the same Bearer header. Mechanics: `memory/sites/feedhive.com.md`. Upstream's `scheduling-and-queue` and every platform publish skill are written against **WoopSocial**. This estate does not use WoopSocial. Never connect it, never install its MCP. Any upstream step that says schedule, queue or publish is replaced by: produce the finished packet, then `/eden-mcp` creates a **draft** (`draft: true`, no `scheduledFor`). Scheduling is Mike's decision and lives in Autark; an agent does not create an Aside routine or a reminder to make it happen.
2. **Drafts only until Mike approves the exact text.** Nothing posts, schedules, follows, DMs or comments without approval of the exact text. An honest `SKIP/UNAVAILABLE` beats a fake `PASS`. Jake's grant does not lift this.
3. **Lanes and identity** (assert the signed-in handle matches the lane BEFORE any action; on a login page, account chooser or mismatch: HALT, log it, act on nothing):
   - LinkedIn personal: `linkedin.com/in/mike-rodgers-ai`, **pop-culture only** (Mike 2026-11-03). No AI-industry commentary, no enterprise strategy, no hiring news, no product announcements. An empty slot is the correct outcome when the only material is the wrong register.
   - LinkedIn RIG page: Lane B, evidence-led B2B, via the same signed-in session.
   - Instagram: `@rodgemd1` (fitness/mindset personal lane); `rodgersintelligencegroup` is the brand IG (also Threads and TikTok).
   - YouTube: `@AskBirch`, channel id `UCcFiyTKwCYzprRAp0mBCtpA` (assert handle + channel id every run).
   - **X: `@RodgersRIG` is RETIRED (2026-11-11).** Do not restore an X session, never OAuth, connect or relink any X account, never post to X. `thread-writer`, `x-growth` and `text-post-and-microblog` may be used **for Threads or LinkedIn only**; an X-targeted request stops here with this line.
   - Jacob and Alex are minors, James and clients have their own lanes: this skill never produces or schedules anything for them (route to `jacob-x-growth`, `jacobxaccount`, `ideawake-linkedin-weekly` or the client lane instead).
4. **Jev gate per platform, before the draft is called ready** (read `label`/`probabilities`, never a bare `verdict`; a noul score is quoted, not self-certified):
   - LinkedIn personal draft: `post.eden` (sees `register_fit`) **and** `post.viral` (sees `evidence_grounded`); both must clear. Recipe that passes: pop culture for the lane + named, dated receipts for the gate.
   - LinkedIn RIG page draft: `post.linkedin`.
   - LinkedIn comment: `comment.linkedin` (positive, adds insight, no pushback, no sensitive topic).
   - Instagram draft: `post.instagram` (fitness/mindset, no medical claim, first three seconds).
   - Any finished draft you want a reach read on: `post.viral`.
   - A BLOCK is a stop. Approval does not waive a failed gate.
5. **Numbers need a source.** Any stat in a hook, caption or script is traced to a primary source (API, outlet, release date) or cut. Upstream `content-research-and-sourcing` is mandatory for any figure. Stats filled on instruction are invented and must be labelled as such.
6. **Voice is read, not described.** Before writing a word, load `brand-profile`, then `voice-builder`/`writing-style-and-tone`. The profile (`brand-profile.md`, `voice.md`, `audience.md`) lives with the lane's project files, one per lane, under `~/.rig/socialmedia/lanes/<lane>/`. First run on a lane builds them from Mike's real posts; later runs load them. Store no profile in a tool.
7. **Banned words** (house): unlock, empower, synergy, leverage, disrupt, hustle, utilize, iterate, optimize. No engagement bait, no broetry, no fabricated stats, no AI portrait of Mike as a trust signal.
8. **Images and video** come from owned assets and the estate's generators (Higgsfield, Kling, Veo, Nano Banana via the `when-producing-media` skills), never from stock AI faces. Cost is quoted before any paid frame.

## Routing table

Full table: `references/router-table.md` (platform x job -> upstream skill). The short form:

| The ask | Load first | Then |
|---|---|---|
| "Sort out my social" / which channels | `social-strategy` | `goals-and-kpis`, `content-pillars`, `brand-profile` |
| "Who am I making this for" | `audience-research` | `competitor-analysis`, `content-audit` |
| "Plan the month" / batch | `batch-content-plan` | `content-calendar`, `seasonal-and-moment-marketing` |
| "Write a LinkedIn post" | `brand-profile` + `linkedin-post-writer` | `hook-writer`, `writing-style-and-tone` |
| "Grow my LinkedIn" | `linkedin-growth` (personal) / `linkedin-company-pages` (RIG page) | `engagement-routine` |
| "A thread" | `thread-writer` | `hook-writer` (Threads or LinkedIn only; X retired) |
| "Reel / TikTok / Short script" | `reels-script` / `tiktok-script` / `short-form-video-script` | `hook-writer`, `scripting-and-storyboarding` |
| "Carousel" | `carousel-writer` | `design-and-templates`, `canva` |
| "Story" | `story-writer` | `hook-writer` |
| "YouTube video" | `youtube-long-form` / `youtube-shorts` | `thumbnail-design`, `youtube-publishing-and-metadata` |
| "Caption" | `caption-writer` | `hashtag-strategy`, `social-seo` |
| "Make this into 5 posts" | `cross-platform-repurposing` | `content-recycling` |
| "Comments / replies / DMs" | `reply-and-comment-writer` | `community-management`, `social-selling-and-dm` |
| "Audit my account" | `content-audit` | `analytics-and-reporting`, `profile-optimization` |
| "Hashtags / SEO" | `hashtag-strategy`, `social-seo` | `instagram-seo`, `pinterest-seo` |
| "Image / thumbnail / quote card" | `image-prompt` | `thumbnail-design`, `quote-cards-and-text-graphics`, `canva` |
| "Trend" | `trend-jacking` | `meme-and-culture`, `viral-reverse-engineering` |
| "Schedule / post this" | STOP. Packet only, then `/eden-mcp` draft | Gate per rule 4; Mike schedules |

## The loop (every run)

1. **Intake.** Name the lane (personal LinkedIn / RIG page / IG `@rodgemd1` / brand IG / YouTube), the platform, the job. A brief naming two lanes splits into two runs. An X request stops (rule 3).
2. **Foundation.** `python3 scripts/sm_route.py foundation --lane <lane>` prints whether `brand-profile.md`, `voice.md`, `audience.md` exist for the lane. Missing: build them with `brand-profile` + `voice-builder` from Mike's real posts before writing anything.
3. **Route.** `python3 scripts/sm_route.py route "<the ask>" --json` returns the ordered specialist list from the router table (deterministic keyword match, no model). Read each `SKILL.md` from the mirror in order.
4. **Write.** Follow the specialist's steps under the overlay. Output lands in `~/.rig/socialmedia/lanes/<lane>/out/<YYYY-MM-DD>-<slug>/` as `draft.md` (body verbatim), `packet.json` (platform, lane, skills used, receipts, `status: HELD`), and any media.
5. **Gate.** Run the rubric(s) for the platform (rule 4) on `draft.md` with a non-empty `--subject`. Record decision ids in `packet.json`. BLOCK: fix or stop. DEFERRED: say so, do not ship.
6. **Hand to Eden as a draft** (`/eden-mcp`, `draft: true`), read the draft id back into `packet.json`. Scheduling is Mike's.
7. **Done test.**

```bash
python3 ~/.aside/u/0/skills/user/socialmedia/scripts/sm_route.py doctor          # exit 0: mirror present, pinned, 106 skills, lane dirs
python3 ~/.aside/u/0/skills/user/socialmedia/scripts/sm_route.py route "write a linkedin post" --json   # returns linkedin-post-writer chain
ls ~/.rig/socialmedia/lanes/<lane>/out/<day>-<slug>/packet.json                   # status HELD, receipts present, eden_draft_id present
```

A run without a gate receipt and a held packet did not happen.

## Non-goals

No auto-posting, no scheduling, no new paid tools, no connecting WoopSocial or any X account, no copying upstream skills into `~/.aside/u/0/skills` (that would add 106 menu entries), no social research (that is `/socialfetch`), no job-search or client social (their own lanes).

## References

- `references/router-table.md`: the full platform x job table with every skill named and its one-line job.
- `references/overlay-precedence.md`: every upstream instruction this overlay overrides, with the RIG source for each.
- `workflow/socialmedia.workflow.js` + `workflow/CONVERSION-REPORT.md`: this skill compiled to a deterministic multi-agent Claude Workflow by `/skilltoworkflow` (checker ok, sha12 `7f848fab279c`, 2026-11-24). Same loop, typed hand-offs, Jev gates before ready, never posts.
- Upstream on disk: `~/.rig/social-media-skills/skills/<name>/`, taxonomy at `~/.rig/social-media-skills/scripts/site-taxonomy.json`.

<!-- skill-surface:BEGIN -->
## Where this skill sits (Aside skill surface)
Layer 2 skill: `when-running-viral-lanes` > `socialmedia`. Meta gates: `/Users/rig128gb/.aside/u/0/skills/user/when-running-viral-lanes/SKILL.md`. Nav card: `/Users/rig128gb/.aside/u/0/skill-library/_nav/socialmedia.md`. Call directly as `/socialmedia`.
<!-- skill-surface:END -->
