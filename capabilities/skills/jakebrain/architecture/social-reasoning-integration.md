# Social Reasoning Integration: /seniorarchitect Focus-Mode Pass

Date: 2026-11-27. Mode: Focus (target = jakebrain metaskill layer). Evidence base: `metaskills/index.json` (22 entries, schema keys id/file/title/tier/owner/co_owner/triggers/memory_tiers/stage_links/mcp_tools/hard_gates), `metaskills/meta-22-outcome-spine-mirofish-obsidian.md`, `architecture/` (2 files), `workflows/handoff-schemas.json` (v20 IntentPacket/ExecutivePlanPacket contracts), `~/.rig/live/social-reasoning-20261127/repo-audit.json` (20 repos audited), upstream specs in `.../upstream/*.md` (6 files), workflows in `~/.claude/workflows/jake-{social-tom,negotiation-prep,dialectical-council}.workflow.js` (6488, 8106, 7308 bytes, present 2026-11-28 05:05).

## Layer 1 Synthesis

Primary recommendation: add one new metaskill, `meta-23-social-reasoning`, as a read-and-draft reasoning layer that sits beside meta-22 (outcome spine) and calls the 3 JS workflows. It owns no outward channel and no new store. Every output is a draft that exits through the existing Gate-D path, and every forecast it makes is scored by meta-22 / v60.

Critical / High findings:
- HIGH F1: Overlap risk with `bxskill` (buying-committee behavior modeling) and MiroFish (OASIS-backed swarm simulation). Without a boundary, three skills would each claim "predict how people react".
- HIGH F2: 4 of 20 audited repos are unlicensed (license NONE) and must not be vendored or quoted: clubdenegociacion/negotiation-skill, carterleffen/theory-of-mind, liyanlin06/Awesome-Theory-of-Mind-LLMs, chrishokamp/multi-agent-social-simulation. Only the 6 named MIT/Apache-2.0 forks enter meta-23.
- HIGH F3: Negotiation prep touches the job lane (salary, offers). Floors must bind: Gate-D exact-text, No-Oracle (Matt Colmia blocked by name), comp floor rules from the job doctrine, no minor (Jacob/Alex) or James crossover.

## Boundary and Module Map

```mermaid
flowchart LR
  subgraph JakeBrain
    M23[meta-23 social-reasoning\nToM, negotiation prep, dialectical synthesis]
    M22[meta-22 outcome spine\nv60 Brier scoring]
    M17[meta-17 council + roast room]
    M08[meta-08 verification gatekeeper]
  end
  BX[bxskill\nB2B buying committee model]
  MF[MiroFish\nOASIS swarm forecast]
  WF1[jake-social-tom.workflow.js]
  WF2[jake-negotiation-prep.workflow.js]
  WF3[jake-dialectical-council.workflow.js]
  GD[Gate-D exact-text approval]
  M23 -->|pulls| WF1
  M23 -->|pulls| WF2
  M23 -->|pulls| WF3
  WF3 -->|seats| M17
  M23 -->|forecast registered| M22
  M23 -->|committee-level question hands off| BX
  M23 -->|population-scale question hands off| MF
  M23 -->|draft only| GD
  M23 -->|done-claim| M08
```

Ownership rule: one counterpart or a small known group = meta-23. A B2B buying committee = bxskill. A population or crowd = MiroFish. meta-23 never runs a simulation of more than a handful of named entities.

## Debt, Drift and Conflict Findings

| ID | Finding | Evidence | Impact | Severity | Confidence | Smallest safe correction |
|---|---|---|---|---|---|---|
| F1 | Overlap with bxskill and MiroFish | bxskill description covers committee behavior; mirofish SKILL.md references OASIS; camel-ai/oasis is in the audit | Duplicate routing, conflicting predictions | High | High | Ownership rule above, written into meta-23 handoffs |
| F2 | Unlicensed repos in candidate set | repo-audit.json license NONE x4 | Legal exposure if vendored | High | High | Exclude; meta-23 cites only the 6 pinned forks |
| F3 | Job-lane negotiation floors | AGENTS.md hard floors (No-Oracle, outward approval) | Outward misstep in a hiring conversation | High | High | hard_gates in index entry plus floor section in meta-23 |
| F4 | Concordia and oasis both offer generative social simulation | concordia-README.md; oasis in audit | Two sim engines | Medium | Medium | Concordia used only as a design pattern reference (Game Master role) inside meta-23, not as a second runtime; MiroFish stays the runtime |
| F5 | Handoff schemas lack a social packet type | handoff-schemas.json oneOf lists v20 packets only | meta-23 output not schema-validated | Medium | High | Out of this slice's write scope; carry outputs inside existing ExecutivePlanPacket notes; flag for a later schema edit |
| F6 | Upstream specs are READMEs, not runnable skills (except wondelai negotiation SKILL.md) | upstream/*.md | Claims of capability could outrun code | Medium | High | meta-23 labels MetaMind/AMPO/dialectical as method references, executed through the 3 JS workflows |
| F7 | Social forecasts uncalibrated | meta-22 requires Brier scoring | Opinions pass as predictions | Medium | High | Every ToM prediction with a checkable outcome is registered to v60 |

## Validation Gates

1. Claim traceability: every finding cites a file path read in this pass. Workflow sizes read from `ls -la`. Pass.
2. Scope alignment: changes limited to the 4 WRITE_SCOPE files. Schema change (F5) deferred, not made. Pass.
3. Handoff readiness: meta-23 names triggers, workflow pull conditions, handoff targets (bxskill, MiroFish, meta-22, meta-17, meta-08, Gate-D) and floors. Index entry matches the existing 11-key schema. Pass, pending Jev.
