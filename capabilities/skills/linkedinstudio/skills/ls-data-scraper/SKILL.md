---
name: ls-data-scraper
description: "/linkedinstudio step (research): Use when data lives on a website with no usable API — listings, prices, public records — and the scrape must stay legal and not get blocked: legal gate, extraction path, durable selectors, pacing, resilience. NOT parsing bytes you already h"
---
# ls-data-scraper
Stage: `ls-stage-research` | Upstream: `vendor/linkedinstudio/ericrisco-rsc-harness/skills/data-scraper/SKILL.md` (forked into mrodgersjs-web, pinned submodule).

1. Read the upstream skill at `../../../vendor/linkedinstudio/ericrisco-rsc-harness/skills/data-scraper/SKILL.md` and follow it.
2. RIG overrides win: draft only; every outward action (post, comment, DM, connect, profile edit) ends as an approval packet with sha12; Eden publishes after Mike approves exact text; LinkedIn caps per `doctrine/linkedin-safety.md`.
3. Write the output to `runs/<date>/research/` and record KPI deltas in `kpis/kpis.json`.
