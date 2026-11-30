---
id: meta-16
name: kaizen-retrospective
tier: evolution
owner: jake
co_owner: owen
triggers:
  - on_nightly_window_2100_0600
  - on_weekly_consolidation
  - on_manual_retro
memory_tiers:
  - episodic
  - semantic
  - procedural
  - graveyard
pipeline_stages:
  - learn
  - observe
  - govern
hard_gates:
  - staged_improvements_never_auto_applied
  - outcome_or_death_audit
  - night_window_2100_0600_mt
  - no_fake_self_play_grades
---

# MetaSkill 16: Kaizen Retrospective

## Purpose & Co-Founder Mandate
Scheduled offline/night-window (`21:00–06:00 MT` per `USER.md`) trajectory review, `rlm_analyze` / `rlm_improve` execution, `learned-heuristics.json` curation, prompt-weakness patching (staged only), and dead-skill/dead-routine pruning. Ensures RIG's cognitive architecture compounds in quality every week without burning Mike's daytime compute or silently mutating unverified prompts.

## Trigger Conditions
1. Scheduled nightly/weekly consolidation window (`21:00–06:00 MT`, staggered).
2. Post-mortem after a major `FAIL`, regression (`trend < -5` in `rlm_analyze`), or `daily-lesson-ledger` run.
3. Explicit invocation for skill/harness audit (`/skilloptimizer` or `/jakebrain` `jb-learn-retro`).

## Input Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["window_start", "window_end", "agent_ids", "include_skill_prune_audit"],
  "properties": {
    "window_start": { "type": "string" },
    "window_end": { "type": "string" },
    "agent_ids": { "type": "array", "items": { "type": "string" } },
    "include_skill_prune_audit": { "type": "boolean", "default": true },
    "dry_run": { "type": "boolean", "default": true }
  }
}
```

## Output Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["retro_id", "agents_analyzed", "mean_quality_scores", "staged_improvements", "prune_candidates", "heuristics_updated", "l1_token_audit", "gate_d_requests"],
  "properties": {
    "retro_id": { "type": "string" },
    "agents_analyzed": { "type": "integer" },
    "mean_quality_scores": { "type": "object" },
    "staged_improvements": { "type": "array", "items": { "type": "string" } },
    "prune_candidates": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["asset", "reason", "days_zero_outcome", "recommended_action"],
        "properties": {
          "asset": { "type": "string" },
          "reason": { "type": "string" },
          "days_zero_outcome": { "type": "integer" },
          "recommended_action": { "type": "string", "enum": ["PAUSE_14D", "RETIRE_4W_ARCHIVE", "ALIAS_DUPLICATE"] }
        }
      }
    },
    "heuristics_updated": { "type": "string" },
    "l1_token_audit": {
      "type": "object",
      "required": ["user_md_bytes", "memory_md_bytes", "combined_est_tokens", "over_cap"],
      "properties": {
        "user_md_bytes": { "type": "integer" },
        "memory_md_bytes": { "type": "integer" },
        "combined_est_tokens": { "type": "integer" },
        "over_cap": { "type": "boolean" }
      }
    },
    "gate_d_requests": { "type": "array", "items": { "type": "string" } }
  }
}
```

## Execution Protocol
1. **Respect Compute Placement Window (`USER.md`)**:
   - Heavy retrospective sweeps and offline replays run in the `21:00–06:00 MT` night window (offloading heavy reads to `rig256gb` / `rig96gb` if laptop 1-min load `> 40`).
2. **Analyze RLM Traces Across Active Agents**:
   - Call `mcp__jake-pai__rlm_analyze(agent_id, last_n=50)` across active `PRIME_AGENTS` traces (`~/.rig/prime-agent-traces/{agent_id}.jsonl`).
   - Extract `mean_quality`, `trend`, `failure_rate`, `slowest_tools`, and `recurring_improvements`.
   - Call `mcp__jake-pai__rlm_improve(agent_id)` to generate evidence-backed improvement candidates strictly into `~/.rig/prime-agent-runs/improvements/`.
3. **Update `learned-heuristics.json` & Episodic Folding**:
   - Fold `memory/episodic/*-*.md` daily records into owning semantic pages (`meta-09` + `meta-11`), displace L1 overflow via `meta-12`, and run `aside-memory-lint` verifying zero findings regressions.
   - Update `learned-heuristics.json` (in `jakebrain/runtime` or `~/.rig/jake/`) only with heuristics backed by `>= 2` verified trace citations and `s1gate` / `rlm_analyze` support.
4. **Prune Dead Skills, Duplicate Agents & Zero-Outcome Assets**:
   - Audit `routines_census` (`jake-pai-mcp`) and `skill-library` usage:
     - Flag any routine/bot with 14 days zero outcome -> `PAUSE_14D`; 4 weeks -> `RETIRE_4W_ARCHIVE` (archive proof to `/Volumes/RIGModels` QNAP first).
     - Flag duplicate/unused skills -> `ALIAS_DUPLICATE` per `USER.md` ("quality before quantity").
5. **Stage Promotions Behind Gate-D**:
   - File `gate_d_request` for any prompt/skill mutation or routine retirement; emit concise ledger summary (`07:00` Monday brief only if action needed; otherwise silent ledger write per `MEMORY-SYSTEM.md`).

## Jake vs. Owen Ownership & Escalation
- **Jake (Owner)**: Runs `rlm_analyze`, `rlm_improve`, L1 token audit, episodic-to-semantic folding, and Gate-D staging.
- **Owen (Co-Owner)**: Audits `rig96gb` `wf` worker failure patterns and proposes `prune_candidates` / bottleneck fixes from `~/Workforce/` logs.
- **Escalation**: Negative quality trends (`trend < -5`), over-cap L1 (`> 3,000` tokens), or 4-week retirement lists surface in the Monday `07:00` brief / `12:30` Approvals card.

## Failure Modes & Recovery
| Failure Mode | Detection Signal | Automatic Recovery | Escalation |
|---|---|---|---|
| Bot authors its own eval input (`rakazo` trap) | Self-generated synthetic prompts graded by same agent | Enforce `silent-zero-false-clean`: evaluate strictly on real recorded traces or independent Goldfish fixtures | Reject self-graded PASS |
| Auto-mutation bypasses staging | Script writes directly to live `SKILL.md` or rubric | Block write; enforce `~/.rig/prime-agent-runs/improvements/` + `gate_d_request` | Log governance fault |
| L1 `MEMORY.md` grows during retro | Combined `bytes/4 > 3000` | Invoke `meta-12` displacement to semantic pages + `_l1-archive/` | Verify with `aside-memory-lint` |
| Retro spams Mike outside slots | Telemetry message sent hourly or during quiet hours `21:00-06:59` | Write to ledger only; queue decisions for `07:00` / `12:30` slots | Enforce `mike-time-protocol.md` |

## Governance & Hard Floors
- **Staged-Only Evolution (`jake-pai-mcp` `rlm.py`)**: Zero unapproved live prompt/skill/rubric auto-promotion.
- **Night Window Placement**: Respect `21:00–06:00 MT` for heavy batch sweeps; never ping Mike during quiet hours `21:00–06:59` unless an interrupt criterion fires.
- **Honest Scoring**: Never inflate quality scores (`82` honest beats fake `97`).
- **Proof Archive Before Retirement**: Archive logs/proofs to QNAP (`/Volumes/RIGModels`) before deleting retired lanes.
