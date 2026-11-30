# Slice 2: GitHub skills and LinkedIn GTM repos

Verified 36 public repositories on 2026-11-19 via `GET https://api.github.com/repos/{owner}/{repo}` (HTTP 200). Stars, license, and description are from that response. Skill names are from `/contents` listings or raw README headings fetched the same day. No URL was invented.

Lane constraint: `/linkedin-viral` drafts only. Patterns that post, scrape a logged-in session, or evade detection are recorded as rejected, not as steps to build.

## Repos

| Repo | Stars | License | Category | Mapped stage |
|---|---:|---|---|---|
| [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) | 61447 | MIT | claude-marketing-skills | draft |
| [VoltAgent/awesome-agent-skills](https://github.com/VoltAgent/awesome-agent-skills) | 37353 | MIT | claude-skills-catalog | research |
| [AgriciDaniel/claude-seo](https://github.com/AgriciDaniel/claude-seo) | 30863 | MIT | claude-marketing-skills | distribute |
| [alirezarezvani/claude-skills](https://github.com/alirezarezvani/claude-skills) | 30133 | MIT | claude-skills-catalog | strategy |
| [AgriciDaniel/claude-ads](https://github.com/AgriciDaniel/claude-ads) | 11155 | MIT | paid-media-skills | measure |
| [ScrapeCreators/social-media-research-skills](https://github.com/ScrapeCreators/social-media-research-skills) | 6761 | MIT | social-research-skills | research |
| [charlie947/social-media-skills](https://github.com/charlie947/social-media-skills) | 4739 | MIT | social-media-skills | draft |
| [stickerdaniel/linkedin-mcp-server](https://github.com/stickerdaniel/linkedin-mcp-server) | 4258 | Apache-2.0 | linkedin-mcp | research |
| [Jakeschincariol/founder-skill](https://github.com/Jakeschincariol/founder-skill) | 4245 | MIT | claude-marketing-skills | gate |
| [ericosiu/ai-marketing-skills](https://github.com/ericosiu/ai-marketing-skills) | 3854 | MIT | claude-marketing-skills | strategy |
| [zubair-trabzada/ai-marketing-claude](https://github.com/zubair-trabzada/ai-marketing-claude) | 2928 | MIT | claude-marketing-skills | gate |
| [wondelai/skills](https://github.com/wondelai/skills) | 2739 | MIT | claude-skills-catalog | strategy |
| [trypostit/trypost](https://github.com/trypostit/trypost) | 1418 | AGPL-3.0 | social-scheduler | handoff |
| [OpenClaudia/openclaudia-skills](https://github.com/OpenClaudia/openclaudia-skills) | 749 | MIT | claude-marketing-skills | research |
| [yanhua1010/self-media-content-workflow](https://github.com/yanhua1010/self-media-content-workflow) | 717 | MIT | social-media-skills | gate |
| [blacktwist/social-media-skills](https://github.com/blacktwist/social-media-skills) | 667 | MIT | social-media-skills | hooks |
| [Yuzzyuk/marketing-os](https://github.com/Yuzzyuk/marketing-os) | 579 | MIT | claude-marketing-skills | hooks |
| [CosmoBlk/email-marketing-bible](https://github.com/CosmoBlk/email-marketing-bible) | 383 | MIT | copy-skills | draft |
| [social-media-skills/skills](https://github.com/social-media-skills/skills) | 347 | MIT | social-media-skills | draft |
| [bradautomates/head-of-content](https://github.com/bradautomates/head-of-content) | 329 | MIT | social-research-skills | research |
| [stevenflanagan1/social-ai-team](https://github.com/stevenflanagan1/social-ai-team) | 281 | NONE | social-media-skills | learn |
| [eliasbiondo/linkedin-mcp-server](https://github.com/eliasbiondo/linkedin-mcp-server) | 221 | MIT | linkedin-mcp | profile |
| [customermates/customermates](https://github.com/customermates/customermates) | 220 | AGPL-3.0 | gtm-crm | network |
| [FranciscoMoretti/carousel-generator](https://github.com/FranciscoMoretti/carousel-generator) | 216 | MIT | linkedin-content | visuals |
| [Infrasity-Labs/dev-gtm-claude-skills](https://github.com/Infrasity-Labs/dev-gtm-claude-skills) | 173 | MIT | gtm-skills | distribute |
| [growthack88/growth-marketing-os](https://github.com/growthack88/growth-marketing-os) | 132 | MIT | gtm-skills | learn |
| [cognyai/claude-code-marketing-skills](https://github.com/cognyai/claude-code-marketing-skills) | 116 | NONE | claude-marketing-skills | research |
| [hyperfx-ai/marketing-skills](https://github.com/hyperfx-ai/marketing-skills) | 115 | MIT | claude-marketing-skills | strategy |
| [ndesv21/socialclaw](https://github.com/ndesv21/socialclaw) | 111 | MIT | social-scheduler | handoff |
| [needle-ai/needle-mcp](https://github.com/needle-ai/needle-mcp) | 107 | NONE | gtm-outbound | network |
| [AgriciDaniel/linkedin-content-creator](https://github.com/AgriciDaniel/linkedin-content-creator) | 106 | MIT | linkedin-content | plan |
| [LeadMagic/gtm-skills](https://github.com/LeadMagic/gtm-skills) | 79 | MIT | gtm-skills | strategy |
| [JeffLi1993/content-repurposing-skills](https://github.com/JeffLi1993/content-repurposing-skills) | 58 | NONE | content-repurposing | distribute |
| [TalkToHumans/linkedin-mcp](https://github.com/TalkToHumans/linkedin-mcp) | 36 | MIT | linkedin-mcp | engage |
| [NvkAnirudh/LinkedIn-Post-Generator](https://github.com/NvkAnirudh/LinkedIn-Post-Generator) | 23 | MIT | linkedin-content | draft |
| [creatop-gtm/apollo-operator](https://github.com/creatop-gtm/apollo-operator) | 8 | MIT | gtm-outbound | network |

## Patterns worth taking

- One SKILL.md per job, not one mega-prompt. Highest-star packs (coreyhaines31/marketingskills, blacktwist/social-media-skills, social-media-skills/skills) split hook, post, carousel, calendar, and analytics.
- A voice or brand file is written once and read by every later draft skill (charlie947 voice-builder, stevenflanagan1 brand-style.md, hyperfx brand-context, cognyai customer-language).
- Research before draft: outlier posts, comment mining, competitor teardowns, transcript-to-draft (ScrapeCreators, bradautomates, NvkAnirudh).
- Repurpose as Source + Trend + Platform so the social post stays faithful to the source and is rewritten per network (JeffLi1993, trypostit adapt-per-network, yanhua1010 platform-native openings).
- Draft-only with a named human gate shows up independently: TalkToHumans drafts until send, yanhua five gates, trypostit approval queue, CosmoBlk send-safety, creatop human approve plus kill switch, Jakeschincariol no invented proof.
- Measurement writes a file the next draft must read (stevenflanagan1 best-performers.md, blacktwist content-pattern-analyzer and performance-analyzer).
- Carousel is its own artifact with slide types Intro / Content / Outro, not a chopped post (FranciscoMoretti, blacktwist carousel-writer, AgriciDaniel linkedin-content-creator).
- List quality before any outreach: size the ICP on numbers, verify, suppress, dedupe. creatop documented title-filter inflation and false-clean emails. Do not import send tooling into this lane.
- Do not adopt: logged-in LinkedIn scraping, OAuth auto-post, or sigvardt/linkedin-buddy evasion (human-like typing, Poisson pauses, Bezier mouse paths). That repo was verified live (3 stars) and rejected as a pattern source. Two-phase confirm is the only piece worth keeping, and /linkedin-viral already drafts only.

## Proposed step skills

- `lv-research-outlier-posts` (research): Before hooks, pull posts that beat the account or niche median and extract hook, structure, and proof type. Sources: ScrapeCreators outlier-post-finder, bradautomates statistical outlier scoring, blacktwist content-pattern-analyzer-sms.
- `lv-research-comment-mine` (research): Mine comments for buyer language, objections, and phrases to reuse in hooks and first comments. Separate facts from jokes. Source: ScrapeCreators comment-mining; TalkToHumans leads-from-post-comments as a signal, not a scrape instruction.
- `lv-draft-source-lock` (draft): Lock the long-form source, the trend angle, and the platform rewrite before any LinkedIn draft so repurposed posts cannot drift from the source. Source: JeffLi1993 Source + Trend + Platform; NvkAnirudh transcript-to-draft.
- `lv-visuals-slide-types` (visuals): Carousel script must label each slide Intro, Content, or Outro, ban orphan title words, and keep slide text export separate from the render. Sources: FranciscoMoretti carousel-generator, blacktwist carousel-writer-sms.
- `lv-learn-best-performers` (learn): After t24 measurement, write a best-performers file (hook type, format, proof type, what to kill) that the next plan and draft skills must read. Source: stevenflanagan1 social-performance-review; TalkToHumans content-vs-people split.
- `lv-gate-source-grounding` (gate): Block a draft whose key number has no source, or that declares a winner without evidence. Extends lv-gate-claim-lint with the honesty spine and the fact/opinion/inference split. Sources: Yuzzyuk, yanhua1010, Jakeschincariol, AgriciDaniel claude-ads source-grounded findings.

## Rejected

- sigvardt/linkedin-buddy (verified 200, 3 stars, no SPDX license): chameleon evasion, Poisson pauses, Bezier mouse paths. Not a pattern for /linkedin-viral.
- Auto-post via OAuth or MCP publish tools (AgriciDaniel/linkedin-content-creator, ndesv21/socialclaw, trypostit/trypost, stickerdaniel message tools). Lane rule: Eden publishes only after exact-text approval; no step opens linkedin.com.
- Apollo/Needle enroll-and-send. Useful only as list-quality and suppression lessons. Sales notes on hiring contacts stay in traject-os.

## Per-repo notes

### coreyhaines31/marketingskills
- URL: https://github.com/coreyhaines31/marketingskills
- Stars: 61447 | License: MIT | HTTP: 200 | Pushed: 2026-11-18T18:11:26Z
- Description: Marketing skills for Claude Code and AI agents. CRO, copywriting, SEO, analytics, and growth engineering.
- Maps to: draft / lv-draft, lv-draft-voice, lv-draft-comms-sequence, lv-hooks, lv-strategy
- Skill folders per job (copywriting, copy-editing, content-strategy, cold-email, analytics, ab-testing, ad-creative, ai-seo, competitor-profiling) verified in /skills
- Invoke one skill by name instead of one mega-prompt
- Cold email and copy-editing are separate from page copywriting

### blacktwist/social-media-skills
- URL: https://github.com/blacktwist/social-media-skills
- Stars: 667 | License: MIT | HTTP: 200 | Pushed: 2026-11-05T11:32:34Z
- Description: AI agent skills for social media content strategy, creation, and analysis across text-first platforms
- Maps to: hooks / lv-hooks, lv-draft, lv-draft-carousel-script, lv-plan, lv-distribute, lv-measure
- Split skills: hook-writer-sms, post-writer-sms, carousel-writer-sms, caption-writer-sms, content-calendar-sms, content-strategy-sms, content-repurposer-sms
- Separate analyzers: content-pattern-analyzer-sms, performance-analyzer-sms, audience-growth-tracker-sms, optimization-advisor-sms, platform-strategy-sms

### social-media-skills/skills
- URL: https://github.com/social-media-skills/skills
- Stars: 347 | License: MIT | HTTP: 200 | Pushed: 2026-10-15T14:55:21Z
- Description: 106 social media skills for AI agents - strategy, writing, video, design, platform growth, publishing, and analytics. Works with Claude, Cursor, OpenClaw, Hermes & 40+ agents.
- Maps to: draft / lv-draft, lv-hooks, lv-plan, lv-strategy, lv-measure, lv-launch-approval-verify
- 106-skill pack: brand-profile, audience-research, batch-content-plan, campaign-and-launch-planning, analytics-and-reporting, ai-search-optimization (dirs verified)
- README contract: learn brand and voice, plan calendar, write LinkedIn posts that win the see-more tap, then post only on explicit go

### charlie947/social-media-skills
- URL: https://github.com/charlie947/social-media-skills
- Stars: 4739 | License: MIT | HTTP: 200 | Pushed: 2026-10-18T20:20:39Z
- Description: Social Media Skills for AI Agents. GitHub API description was empty. README lists voice-builder, newsletter-voice, profile-optimizer, post-writer.
- Maps to: draft / lv-draft-voice, lv-draft, lv-profile, lv-profile-edit-packet
- voice-builder writes about-me.md and voice.md before any post skill
- LinkedIn skills named in README: profile-optimizer and post-writer
- Skills are meant to chain, not run as one prompt

### ScrapeCreators/social-media-research-skills
- URL: https://github.com/ScrapeCreators/social-media-research-skills
- Stars: 6761 | License: MIT | HTTP: 200 | Pushed: 2026-08-26T17:26:01Z
- Description: AI agent skills for social media research. Outlier posts, comment mining, competitor teardowns, ad libraries & trends across TikTok, Instagram, YouTube, Reddit, X, LinkedIn & more.
- Maps to: research / lv-research-niche, lv-research-creator-corpus, lv-research-median-map, lv-engage-target-list
- Research skills before writing: outlier-post-finder, comment-mining, competitor-social-research, ad-library-teardown, creator-profile-teardown, social-listening-brief, content-repurposing, transcript-intelligence
- Covers LinkedIn plus TikTok, Instagram, YouTube, Reddit, X

### stickerdaniel/linkedin-mcp-server
- URL: https://github.com/stickerdaniel/linkedin-mcp-server
- Stars: 4258 | License: Apache-2.0 | HTTP: 200 | Pushed: 2026-11-18T16:02:42Z
- Description: Open-source MCP server for LinkedIn. Give Claude and any MCP-compatible AI agent access to profiles, companies, jobs, and messages.
- Maps to: research / lv-research-niche, lv-guard-draft-only
- MCP surface for profiles, companies, jobs, and messages (Apache-2.0)
- stdio default, optional streamable HTTP
- Do not wire into /linkedin-viral: that lane must not open linkedin.com

### eliasbiondo/linkedin-mcp-server
- URL: https://github.com/eliasbiondo/linkedin-mcp-server
- Stars: 221 | License: MIT | HTTP: 200 | Pushed: 2026-10-24T23:24:18Z
- Description: 🔗 A Model Context Protocol (MCP) server for LinkedIn — search people, companies, and jobs, scrape profiles, and get structured data via any MCP-compatible AI client.
- Maps to: profile / lv-profile, lv-profile-company-page
- Profile section checklist: headline, about, experience, education, contact, interests, honors, languages, posts, recommendations
- Company sections: about, posts, jobs
- Read pattern only; scraping a logged-in session is out of lane

### TalkToHumans/linkedin-mcp
- URL: https://github.com/TalkToHumans/linkedin-mcp
- Stars: 36 | License: MIT | HTTP: 200 | Pushed: 2026-11-15T19:01:03Z
- Description: Safe LinkedIn MCP server for Claude, ChatGPT, Cursor & Codex. Your Agents read LinkedIn DMs, search your network, enrich profiles and draft messages you send.
- Maps to: engage / lv-engage-reply-draft, lv-engage-inbound-triage, lv-measure, lv-guard-draft-only
- Drafts only: agent can stage a reply or sequence, nothing sends until a human hits send
- Content analytics: which posts bring engagement vs which bring the people you want
- Inbound organization and ICP scoring of existing connections
- Posts and searches routed off the user account (their safety claim; not adopted as a scrape method)

### LeadMagic/gtm-skills
- URL: https://github.com/LeadMagic/gtm-skills
- Stars: 79 | License: MIT | HTTP: 200 | Pushed: 2026-10-14T09:12:17Z
- Description: GTM agent skills for Claude Code, Codex, and GitHub Copilot: sales, marketing, SEO, RevOps, and customer research playbooks with templates.
- Maps to: strategy / lv-strategy, lv-strategy-pillars, lv-plan, lv-gate
- Category folders verified: abm, analytics, demand-gen, founder-led, growth, content-seo, creative, customer-success, plus foundation
- Each skill ships SKILL.md, framework notes, output template, and a deliverable checker (README claim)

### creatop-gtm/apollo-operator
- URL: https://github.com/creatop-gtm/apollo-operator
- Stars: 8 | License: MIT | HTTP: 200 | Pushed: 2026-11-10T15:29:25Z
- Description: Open-source skills for running B2B outbound on Apollo.io, in Claude Code, Codex, or any AI chat. Built by Creatop.
- Maps to: network / lv-network, lv-engage-target-list, lv-guard-lane-register
- Sequence: business brief, ICP search sized on numbers, list quality scorecard, human approve, then enroll, kill switch
- Signal skill: find the reason to reach out now
- Live failure notes: title filters inflate lists, catch-all is not verification, overlapping lists, bulk create does not dedupe
- Outbound send stays out of /linkedin-viral (job and sales notes go to traject-os / clients lane)

### ericosiu/ai-marketing-skills
- URL: https://github.com/ericosiu/ai-marketing-skills
- Stars: 3854 | License: MIT | HTTP: 200 | Pushed: 2026-11-17T19:53:48Z
- Description: Open-source AI marketing skills — growth experiments, sales pipeline, content ops, outbound, SEO, and finance automation
- Maps to: strategy / lv-strategy, lv-plan, lv-measure, lv-learn-retro
- Jobs split as growth experiments, sales pipeline, content ops, outbound, SEO, finance automation
- Starter kits plus a single-brain gateway so skills share one context

### OpenClaudia/openclaudia-skills
- URL: https://github.com/OpenClaudia/openclaudia-skills
- Stars: 749 | License: MIT | HTTP: 200 | Pushed: 2026-11-04T05:15:56Z
- Description: 77 open-source marketing skills for Claude Code, Codex, and other AI coding agents. SEO, content, email, ads, analytics, and growth.
- Maps to: research / lv-research-niche, lv-strategy, lv-network
- 77 skills; verified dirs include apollo-outreach, competitor-analysis, brand-research, brand-monitor, ab-test-setup, backlink-audit
- Outreach is a named skill, separate from content skills

### hyperfx-ai/marketing-skills
- URL: https://github.com/hyperfx-ai/marketing-skills
- Stars: 115 | License: MIT | HTTP: 200 | Pushed: 2026-11-11T05:11:27Z
- Description: Marketing skills for AI agents — paid ads, social media, SEO, competitor research, creative generation, email, analytics, and more. Powered by Hyper MCP.
- Maps to: strategy / lv-strategy-pillars, lv-draft-voice, lv-research-niche
- Verified skill dirs: brand-context, cold-email-outreach, competitor-intel, customer-research, ad-creative-generation, blog-generation, email-lifecycle, analytics-insights
- Brand context is a prerequisite skill, not a paragraph in the draft prompt

### AgriciDaniel/linkedin-content-creator
- URL: https://github.com/AgriciDaniel/linkedin-content-creator
- Stars: 106 | License: MIT | HTTP: 200 | Pushed: 2026-04-10T17:13:05Z
- Description: AI-powered LinkedIn content generator with text, image & carousel posts. Features smart AI research, content calendar, batch generation, and direct LinkedIn posting via OAuth. Buil
- Maps to: plan / lv-plan, lv-draft, lv-draft-carousel-script, lv-visuals-carousel, lv-guard-draft-only
- Text, image, and carousel/document posts as separate types
- Research topic and practices before generation
- Content calendar, AI planner, batch variations
- Direct LinkedIn OAuth posting is present; do not copy that into draft-only lane

### AgriciDaniel/claude-ads
- URL: https://github.com/AgriciDaniel/claude-ads
- Stars: 11155 | License: MIT | HTTP: 200 | Pushed: 2026-11-01T21:08:14Z
- Description: Claude-first paid-media operations skill for Claude Code across 12 ad platforms (Google, Meta, YouTube, LinkedIn, TikTok, Microsoft, Apple, Amazon, Reddit, Pinterest, Snapchat, X):
- Maps to: measure / lv-measure, lv-gate-claim-lint, lv-strategy
- Paid-media audit across 12 platforms including LinkedIn
- Source-grounded findings, versioned JSON reports, capability-gated account changes
- Reads and reports; does not change accounts on its own (README)

### AgriciDaniel/claude-seo
- URL: https://github.com/AgriciDaniel/claude-seo
- Stars: 30863 | License: MIT | HTTP: 200 | Pushed: 2026-11-16T06:16:01Z
- Description: Universal SEO skill for Claude Code. 26 sub-skills + 19 sub-agents covering technical SEO, E-E-A-T, schema, GEO/AEO, agent readiness (Lighthouse Agentic Browsing, WebMCP, llms.txt)
- Maps to: distribute / lv-distribute, lv-draft-claims-table
- 26 sub-skills and 19 sub-agents for technical SEO, E-E-A-T, schema, GEO/AEO, llms.txt
- Useful for LinkedIn-to-site citation, not for the post itself

### stevenflanagan1/social-ai-team
- URL: https://github.com/stevenflanagan1/social-ai-team
- Stars: 281 | License: NONE | HTTP: 200 | Pushed: 2026-11-09T02:43:18Z
- Description: Claude Code skills for social media — a complete AI social team for SMBs. Brand setup, content calendar, captions, creative, and performance review.
- Maps to: learn / lv-draft-voice, lv-plan, lv-draft, lv-measure, lv-learn-golden-set, lv-learn-retro
- brand-onboarding writes brand-style.md read by every content skill
- content-calendar.md is the plan file other skills read
- linkedin-writer is its own skill, not a generic caption
- social-performance-review writes best-performers.md that next month's drafts must read

### bradautomates/head-of-content
- URL: https://github.com/bradautomates/head-of-content
- Stars: 329 | License: MIT | HTTP: 200 | Pushed: 2026-01-23T04:22:54Z
- Description: Social media content research and marketing skills for Claude Code and Cowork
- Maps to: research / lv-research-creator-corpus, lv-hooks, lv-plan, lv-research-median-map
- Find high-performing content, then score statistical outliers
- Extract hooks, structure, and replicable patterns from videos
- Cross-platform opportunity scoring into a content plan and a platform playbook

### JeffLi1993/content-repurposing-skills
- URL: https://github.com/JeffLi1993/content-repurposing-skills
- Stars: 58 | License: NONE | HTTP: 200 | Pushed: 2026-07-25T15:39:09Z
- Description: Reusable Agent skills for turning long-form blog content into social media posts
- Maps to: distribute / lv-distribute, lv-draft, lv-draft-claims-table, lv-research-own-history
- Architecture named in README: Source + Trend + Platform
- Source grounding so the social post stays faithful to the long-form piece
- Layers: source handling, strategy, output

### Yuzzyuk/marketing-os
- URL: https://github.com/Yuzzyuk/marketing-os
- Stars: 579 | License: MIT | HTTP: 200 | Pushed: 2026-08-17T15:06:26Z
- Description: An entire marketing department as one Claude skill. 14 modules: audits scored 0-100, an 18-tactic hook engine, copy graded before you see it, ad diagnosis, GEO, email, launches, pr
- Maps to: hooks / lv-hooks, lv-hooks-shootout, lv-gate, lv-gate-claim-lint, lv-gate-slop
- Router loads first; task modules load on demand (progressive disclosure)
- 18-tactic hook engine as its own module
- Copy graded before the human sees it
- Honesty spine: no invented proof, no fake precision, no winners declared

### yanhua1010/self-media-content-workflow
- URL: https://github.com/yanhua1010/self-media-content-workflow
- Stars: 717 | License: MIT | HTTP: 200 | Pushed: 2026-11-09T10:54:15Z
- Description: Modular, tool-agnostic agent skills for social media content: briefs, trend research, platform-native copy for Xiaohongshu, WeChat, X and YouTube, short video, publishing, and anal
- Maps to: gate / lv-gate-approval-packet, lv-draft-claims-table, lv-guard-draft-only, lv-draft-format
- One topic, shared facts, platform-native title, opening, structure, and CTA
- Five mandatory approval gates: direction, platforms, title, final copy, publishing
- Evidence-first: every key number needs a source; facts, opinions, inferences, and advice stay separated
- No automated competitor scraping with the creator's primary account

### FranciscoMoretti/carousel-generator
- URL: https://github.com/FranciscoMoretti/carousel-generator
- Stars: 216 | License: MIT | HTTP: 200 | Pushed: 2024-09-29T09:58:47Z
- Description: 🖼️ AI carousel maker for LinkedIn
- Maps to: visuals / lv-draft-carousel-script, lv-visuals-carousel, lv-visuals-brief
- Slide types: Intro, Content, Outro
- Add, remove, reorder slides; titles auto-balance so no orphan words
- Export and import slide content separate from visual settings

### NvkAnirudh/LinkedIn-Post-Generator
- URL: https://github.com/NvkAnirudh/LinkedIn-Post-Generator
- Stars: 23 | License: MIT | HTTP: 200 | Pushed: 2025-07-09T17:13:20Z
- Description: A Model Context Protocol (MCP) server that automates generating LinkedIn post drafts from YouTube videos. This server provides high-quality, editable content drafts based on YouTub
- Maps to: draft / lv-distribute, lv-draft, lv-draft-voice, lv-draft-format
- MCP tools: YouTube transcript, summary with tone and audience, LinkedIn draft
- One workflow from source URL to editable draft, not a post
- Customization: tone, audience, word count

### zubair-trabzada/ai-marketing-claude
- URL: https://github.com/zubair-trabzada/ai-marketing-claude
- Stars: 2928 | License: MIT | HTTP: 200 | Pushed: 2026-03-02T01:18:40Z
- Description: AI Marketing Suite for Claude Code. 15 marketing skills with parallel subagents — audit any website, generate copy, email sequences, ad campaigns, content calendars, competitive in
- Maps to: gate / lv-gate-score, lv-plan, lv-research-niche, lv-draft
- Parallel subagents for site audit, copy, email sequences, ads, content calendar, competitive intelligence
- Weighted 0-100 category score, not a vibe grade

### Infrasity-Labs/dev-gtm-claude-skills
- URL: https://github.com/Infrasity-Labs/dev-gtm-claude-skills
- Stars: 173 | License: MIT | HTTP: 200 | Pushed: 2026-06-28T19:34:19Z
- Description: Open-source Claude skills for GEO, AI discoverability, and developer GTM workflows. Built for developer-focused companies that want their documentation to be found, parsed, and cit
- Maps to: distribute / lv-distribute, lv-gate-score, lv-draft-claims-table
- SKILL.md plus optional stdlib scripts plus reference docs loaded on demand
- Scored audits (0-100) and citation-readiness checks (robots.txt, llms.txt)
- Developer GTM: docs found, parsed, and cited

### cognyai/claude-code-marketing-skills
- URL: https://github.com/cognyai/claude-code-marketing-skills
- Stars: 116 | License: NONE | HTTP: 200 | Pushed: 2026-10-12T17:33:11Z
- Description: Marketing skills for Claude Code — SEO audits and implementation, ad analysis, ad optimization. Free skills need no account. $9/mo for live Search Console, Bing & LinkedIn data.
- Maps to: research / lv-research-creator-corpus, lv-draft-voice, lv-strategy
- Free skills use public WebFetch/WebSearch only; paid tier is live Search Console, Bing, LinkedIn data
- Start order in README: setup, marketing-brain, customer-language, then add the next agent
- Customer language as a named input before copy

### wondelai/skills
- URL: https://github.com/wondelai/skills
- Stars: 2739 | License: MIT | HTTP: 200 | Pushed: 2026-11-13T13:37:16Z
- Description: Wondel.ai Agent Skills — Business, Marketing, UX & Coding Frameworks from Bestselling Books. 50 skills + 12 guided journeys for Claude Code, Codex, Cursor & other agentskills.io ag
- Maps to: strategy / lv-strategy, lv-research-niche, lv-learn-lesson
- Book-framework skills (jobs-to-be-done and others) as installable SKILL.md units
- Metaskills orchestrate the smaller skills instead of replacing them

### alirezarezvani/claude-skills
- URL: https://github.com/alirezarezvani/claude-skills
- Stars: 30133 | License: MIT | HTTP: 200 | Pushed: 2026-11-19T07:26:37Z
- Description: 410 Claude Code skills & agent skills & plugins (120+ Agents, custom commands, 410+ skills, customizable references, scripts)for Claude Code, Codex, Gemini CLI, Cursor, and 8 more 
- Maps to: strategy / lv-strategy, lv-draft, lv-gate
- Domain packs: engineering, marketing, product, C-level; 410 skills claimed
- SKILL.md plus reference docs and checklists, scripts optional and stdlib-only

### CosmoBlk/email-marketing-bible
- URL: https://github.com/CosmoBlk/email-marketing-bible
- Stars: 383 | License: MIT | HTTP: 200 | Pushed: 2026-11-12T11:36:12Z
- Description: Email marketing skill for AI agents, by George Hartley (founded SmartrMail). Plans, writes, audits and sends email with hard send-safety gates. Works in Claude, ChatGPT, Codex and 
- Maps to: draft / lv-draft-comms-sequence, lv-draft-first-comment, lv-gate, lv-guard-draft-only
- One skill plans, writes, audits, and de-slops email
- Hard send-safety gates before any send
- Pattern transfers to LinkedIn sequences and first comments, not to email sends from this lane

### trypostit/trypost
- URL: https://github.com/trypostit/trypost
- Stars: 1418 | License: AGPL-3.0 | HTTP: 200 | Pushed: 2026-11-19T16:14:55Z
- Description: Open-source social media scheduler built for AI agents and the teams behind them. Create, schedule and publish posts to every network through MCP or the REST API, or write them you
- Maps to: handoff / lv-draft-format, lv-launch-approval-verify, lv-plan-slot-ledger, lv-distribute
- Composer writes once and adapts per network with a live preview
- Approval queue: members submit, admins approve or reject
- Queues, signatures/CTA blocks, labels, repurpose across networks
- MCP and REST can create posts; still an approval product, not an auto-poster to copy

### ndesv21/socialclaw
- URL: https://github.com/ndesv21/socialclaw
- Stars: 111 | License: MIT | HTTP: 200 | Pushed: 2026-10-12T14:41:21Z
- Description: Social media scheduling CLI and OpenClaw skill for AI agents posting to X, LinkedIn, Instagram, Facebook Pages, TikTok, Discord, Telegram, YouTube, Reddit, WordPress, and Pinterest
- Maps to: handoff / lv-launch, lv-guard-draft-only, lv-plan
- Agent skill plus CLI: schedule validation, campaign preview, apply, inspect, clone, draft publishing
- Explicit draft vs publish split
- Do not add a publisher inside /linkedin-viral; Eden remains publisher of record

### customermates/customermates
- URL: https://github.com/customermates/customermates
- Stars: 220 | License: AGPL-3.0 | HTTP: 200 | Pushed: 2026-11-19T15:05:11Z
- Description: Open-source CRM to follow up on every client conversation: LinkedIn and email beside each client, dated next steps, MCP for Claude and ChatGPT, self-hostable core.
- Maps to: network / lv-network, lv-engage-inbound-triage, lv-outreach
- CRM with LinkedIn and email beside each contact and a dated next step
- MCP for agents, audit log, webhooks
- Follow-up state lives next to the person, not in the draft file

### needle-ai/needle-mcp
- URL: https://github.com/needle-ai/needle-mcp
- Stars: 107 | License: NONE | HTTP: 200 | Pushed: 2026-11-04T15:45:40Z
- Description: Find perfect leads and run outreach campaigns on Linkedin, email, Instagram and more.
- Maps to: network / lv-engage-target-list, lv-guard-draft-only, lv-network
- Lead list, suppression list, draft, compose-preview, then human send
- Leads from a LinkedIn post (commenters) as a list source
- Multi-channel outreach is out of this lane; suppression and preview are in

### growthack88/growth-marketing-os
- URL: https://github.com/growthack88/growth-marketing-os
- Stars: 132 | License: MIT | HTTP: 200 | Pushed: 2026-10-10T13:08:15Z
- Description: Growth Marketing OS | Mahmoud Omar — open-source AI marketing prompts, Claude skills, agents & growth playbooks (EN + AR)
- Maps to: learn / lv-learn-retro, lv-strategy, lv-measure-calibration
- Library of prompts, Claude skills, agents, playbooks, and sourced benchmarks
- Experiment coach and ads command center called out as featured assets
- Every asset built the same way (catalog discipline)

### Jakeschincariol/founder-skill
- URL: https://github.com/Jakeschincariol/founder-skill
- Stars: 4245 | License: MIT | HTTP: 200 | Pushed: 2026-10-07T01:07:17Z
- Description: Eleven free Claude skills that test a business before you launch it: a board trained on Hormozi, Thiel and Jobs, a marketing director, a CFO, and a consumer panel of 100 buyer agen
- Maps to: gate / lv-gate-claim-lint, lv-draft-claims-table, lv-plan
- Research uses public sources with links; no invented competitors or prices
- Numbers marked as estimates; simulated panel is labeled simulated
- Launch skill turns a decision into a 30-day campaign

### VoltAgent/awesome-agent-skills
- URL: https://github.com/VoltAgent/awesome-agent-skills
- Stars: 37353 | License: MIT | HTTP: 200 | Pushed: 2026-11-15T18:23:24Z
- Description: A curated collection of 1000+ agent skills from official dev teams and the community, compatible with Claude Code, Codex, Gemini CLI, Cursor, and more.
- Maps to: research / lv-research-eden-discover, lv-strategy
- Index of 1000+ agent skills including Corey Haines marketing skills (cold-email, copywriting, content-strategy, copy-editing, ai-seo)
- Use as a finder, not as a skill to install wholesale
