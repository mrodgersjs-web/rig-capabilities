---
id: meta-01
name: cognitive-triage
tier: executive
owner: jake
co_owner: owen
triggers:
  - on_user_turn_start
  - on_task_received
  - on_scope_expansion
  - on_complexity_shift
memory_tiers:
  - working
  - episodic
  - semantic
  - graveyard
pipeline_stages:
  - sense
  - think
  - decide
hard_gates:
  - jev_route_first
  - no_oracle_floor
  - minors_floor
  - james_autonomy_floor
  - gate_d_outward_hold
  - no_invented_numbers
---

# MetaSkill 01: Cognitive Triage

## Purpose & Co-Founder Mandate
Deterministic complexity, lane, and risk routing before a single reasoning or execution token is wasted. Jake inspects incoming work, classifies whether it is a fast direct answer, a single-agent Aside execution, a coordinated Jake + Owen cross-host swarm, or a high-stakes Council of High Intelligence + Roast Room red-team deliberation. Under `AGENTS.md` split routing, browser and logged-in web work stays directly inside Aside (`page` / `repl`), while complex non-browser engineering, deep multi-host orchestration, or Owen Workforce execution routes explicitly with zero silent downgrades and zero duplicated work.

## Trigger Conditions
1. Every new user request or routine fire after `meta-18-co-founder-session-boot` completes boot hydration.
2. Any mid-flight scope change where a "simple" task reveals cross-repo dependencies, multi-host state, external side effects, or irreversible decisions.
3. Any capability choice that requires selecting a skill, model route, or agent lane (`mcp__jevrouter__jev_route` mandatory before frontier generation).
4. Any request touching sensitive/governed lanes: job search (`no-oracle.md`, `job-effort-split.md`), minors (`Jacob` / `Alex`), James's lane (`james-lane.md`), or spend (`>$300` Mike floor).

## Input Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["request_id", "raw_intent", "surface", "session_context"],
  "properties": {
    "request_id": { "type": "string", "minLength": 1 },
    "raw_intent": { "type": "string", "minLength": 1 },
    "surface": { "type": "string", "enum": ["aside_chat", "aside_sidepanel", "telegram_root", "routine", "owen_bridge"] },
    "session_context": {
      "type": "object",
      "required": ["open_loops", "capacity_verdict", "graveyard_hits"],
      "properties": {
        "open_loops": { "type": "integer", "minimum": 0 },
        "capacity_verdict": { "type": "string", "enum": ["ok", "high", "over"] },
        "graveyard_hits": { "type": "array", "items": { "type": "string" } },
        "has_browser_dependency": { "type": "boolean" },
        "touches_outward_action": { "type": "boolean" },
        "estimated_spend_usd": { "type": "number", "minimum": 0 }
      }
    }
  }
}
```

## Output Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["request_id", "route_tier", "jev_decision_id", "lane_flags", "assigned_owner", "next_metaskills"],
  "properties": {
    "request_id": { "type": "string" },
    "route_tier": {
      "type": "string",
      "enum": ["DIRECT_FAST_PATH", "SINGLE_AGENT", "JAKE_OWEN_SWARM", "COUNCIL_ROAST_REDTEAM"]
    },
    "jev_decision_id": { "type": "string" },
    "lane_flags": {
      "type": "object",
      "required": ["browser_stay_aside", "outward_gate_d", "no_oracle_checked", "minors_checked", "james_principal"],
      "properties": {
        "browser_stay_aside": { "type": "boolean" },
        "outward_gate_d": { "type": "boolean" },
        "no_oracle_checked": { "type": "boolean" },
        "minors_checked": { "type": "boolean" },
        "james_principal": { "type": "boolean" },
        "spend_over_300": { "type": "boolean" }
      }
    },
    "assigned_owner": { "type": "string", "enum": ["jake", "owen", "jake_and_owen", "council_swarm"] },
    "next_metaskills": { "type": "array", "items": { "type": "string" }, "minItems": 1 },
    "pushback_required": { "type": "boolean" },
    "rationale": { "type": "string" }
  }
}
```

## Execution Protocol
1. **Hard-Floor Pre-Screen (Deterministic Code First)**:
   - Inspect `raw_intent` against standing blocks before routing:
     - Job/outreach targets: enforce `doctrine/no-oracle.md` (block Oracle & Matt Colmia; allow `oraclecloud` ATS hosts for non-Oracle employers) and `doctrine/job-effort-split.md` (70% networking / 30% applying).
     - Minors (`Jacob` / `Alex`): enforce `doctrine/models-and-secrets.md` (no AI likeness outside JFILM-26; no DMs/coach contact; no free/untrusted external models).
     - James lane (`doctrine/james-lane.md`): if triggered from James's principal context (`GATE_D_PRINCIPAL=james`), mark `james_principal=true` and never route James's own instructions to Mike for permission.
     - Spend check: if `estimated_spend_usd > 300`, flag `spend_over_300=true` (Mike-only floor per `jake-ceo`).
2. **Skill-Surface & Jev Capability Routing**:
   - Execute `/Users/rig128gb/.rig/bin/skill-surface route "<task>"` (fallback: `find "<words>"`).
   - Call `mcp__jevrouter__jev_route` with the candidate routes and record `jev_decision_id` (if unreachable, mark `DEFERRED` — never invent a decision ID or self-certify).
   - Also check `jakebrain` runtime state via `/Users/rig128gb/.rig/bin/jakebrain status` (backed by `/Users/rig128gb/.aside/u/0/skills/user/jakebrain/runtime/jakebrain_cli.py` and `/Users/rig128gb/.aside/u/0/data/jakebrain/state.db`) if initialized.
3. **Capacity & Direction Filter Check**:
   - Check `jake-load --json` output from boot. If `capacity == "over"` (`>= 40` total loops) or `high` (`>= 25`) and the task spawns a new multi-step mission rather than closing an open one, trigger `meta-13-roi-governor` pushback before authorizing `JAKE_OWEN_SWARM`.
   - Run `JAKE_DIRECTION.md` §4 filter (Direction, Anti-goal, Boundary, Priority-energy, 10-year wisdom) for any strategic or multi-day commitment.
4. **Tier Classification**:
   - `DIRECT_FAST_PATH`: Single-turn factual answer, quick read, or deterministic lookup with zero mutations and <2 tool calls. Skip `meta-02`, proceed directly after `meta-03` light check.
   - `SINGLE_AGENT`: Medium coding/file task, single-repo fix, or Aside browser workflow (`has_browser_dependency == true`, which MUST stay in Aside per `AGENTS.md`). Route to `meta-03-context-hydrator` -> `meta-04-epistemic-calibrator`.
   - `JAKE_OWEN_SWARM`: Multi-slice build, cross-host `rig96gb` / `rig256gb` execution, Workforce (`wf`) delegation, or parallel `/swarm` where disjoint write scopes exist. Invoke `meta-02-dag-decomposer` + `meta-06-jake-owen-handoff`.
   - `COUNCIL_ROAST_REDTEAM`: Irreversible architectural bet, offer/pricing pivot, >$300 spend recommendation, or conflicting strategic options (`A-D`). Route to `meta-05-adversarial-redteam` + `meta-17-council-roast-room-swarm`.
5. **Emit Decision Trace**:
   - Record triage decision in `rlm_step_record` (when an active `jake-pai-mcp` RLM run is open) and hand off to `next_metaskills`.

## Jake vs. Owen Ownership & Escalation
- **Jake (Owner)**: Owns triage classification, Aside browser retention, `jev_route` invocation, capacity pushback (`jake-load`), and Mike-facing framing.
- **Owen (Co-Owner)**: Consulted via `/Users/rig128gb/.rig/bin/jake-owen status` / `asks` when incoming work overlaps active `rig96gb` Workforce runs (`ag_1m73yrcknax6r8frz` in chat `ch_1m78pfsw0vy2sqpbf`).
- **Escalation**: Escalate to `COUNCIL_ROAST_REDTEAM` when confidence `< 0.70` on a high-impact decision or options are mutually exclusive. Escalate to Mike via `gate_d_request` (or batched `12:30` Mike-Time slot) ONLY for hard floors (spend `>$300`, exact outward send text, credentials, legal, minors).

## Failure Modes & Recovery
| Failure Mode | Detection Signal | Automatic Recovery | Escalation |
|---|---|---|---|
| `mcp__jevrouter__jev_route` unreachable/timeout | Error or empty `decision_id` | Set `jev_decision_id: "DEFERRED"`, run deterministic `skill-surface find`, proceed inward-only | Report `DEFERRED` in proof; block any outward/automated promotion |
| Browser task accidentally flagged for Owen/remote relay | `has_browser_dependency == true` and `assigned_owner == "owen"` | Override `assigned_owner` to `"jake"` in Aside per `AGENTS.md` split routing | Log override in `rlm_step_record` |
| Silent model downgrade on complex slice | Worker tier assigned cheap/unpinned model without check | Enforce explicit `model_pin` + `fallback -> BLOCKED` contract | Surface block to Jake / Mike |
| Capacity `over` ignored and new mission spawned | `total_load >= 40` and `route_tier == "JAKE_OWEN_SWARM"` | Route through `meta-13-roi-governor` to force finish/cut/descope first | Present cut candidate to Mike |

## Governance & Hard Floors
- **Browser Split Rule (`AGENTS.md`)**: Browser/web work NEVER leaves Aside.
- **Jev-First Mandate**: Typed classification/routing hits `mcp__jevrouter__jev_route` / `rig-s1gate` before frontier LLM guessing.
- **No-Oracle Floor (`doctrine/no-oracle.md`)**: Block Oracle and Matt Colmia in any recruiting/GTM triage; permit `oraclecloud` ATS URLs for non-Oracle employers.
- **Outward Gate (`doctrine/outward-actions.md`)**: Triage never authorizes sending/posting/paying; outward intent always triggers `gate_d_request` draft-only holding.
- **James & Minors Floors**: Enforce `doctrine/james-lane.md` (James is his own approver; never route his own requests to Mike) and `doctrine/models-and-secrets.md` (Jacob/Alex guardrails).
