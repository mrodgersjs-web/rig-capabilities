---
name: linkedinstudio
description: "/linkedinstudio - LinkedIn Studio orchestrator: detects where a LinkedIn job is and routes to one of 11 stage metaskills and 130 step skills harvested from 30 forked LinkedIn, harness, meta-harness and loop repos, with a 1,000+ post corpus and Work Canvas KPIs. Drafts only."
---
# /linkedinstudio (Elephant-Goldfish style router)
Root: `~/Developer/linkedinstudio-build/linkedinstudio`. Find where the user is, load ONE stage, then ONE step skill, follow it. Say which step and why.

## Path
research -> hook -> draft -> voice -> profile/engage -> schedule -> ads -> measure -> loop   (harness = executor for multi-agent runs)

## Router (explicit first arg wins: `/linkedinstudio <stage>`)
| User has | Stage |
|---|---|
| topic, no angle | `stages/ls-stage-research` |
| angle, no opener | `ls-stage-hook` |
| hook, no post | `ls-stage-draft` |
| draft post | `ls-stage-voice` (slop pass), then goldfish review |
| profile ask | `ls-stage-profile` |
| comments/DMs/connects | `ls-stage-engage` |
| approved post | `ls-stage-schedule` (FeedHive workspace queue; Eden retired as publisher 2026-11-26) |
| paid ask | `ls-stage-ads` |
| posted, needs numbers | `ls-stage-measure` |
| weak KPIs / improve system | `ls-stage-loop` |
| big multi-agent run | `ls-stage-harness` |
Bare call: read `runs/` newest artifact and `kpis/kpis.json`; suggest next stage.

## Goldfish review
Every draft gets a fresh-context subagent review (never fork_self) against `corpus/shards/posts_*.json` top-quartile patterns. Merge findings by union.

## Gates
Draft only. Outward = approval packet + sha12; FeedHive holds every load as status=draft until Mike approves the exact text in the workspace; the public API will not move a draft into the published state. Jev gate before done. Overlaps `/linkedin-viral`: prefer its lv-* skills for RIG lane specifics.
