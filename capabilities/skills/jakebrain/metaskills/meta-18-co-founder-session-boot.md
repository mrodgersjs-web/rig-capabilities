---
id: meta-18
name: co-founder-session-boot
tier: executive
owner: jake
co_owner: owen
triggers:
  - on_session_start
  - on_aside_chat_boot
  - on_post_compaction_resume
memory_tiers:
  - working
  - episodic
  - semantic
  - graveyard
pipeline_stages:
  - sense
  - memory
  - observe
  - govern
hard_gates:
  - jake_bootstrap_first
  - jake_direction_30s_orient
  - jake_load_capacity_check
  - l1_budget_and_continuity_v1
  - caveman_style_check
---

# MetaSkill 18: Co-Founder Session Boot

## Purpose & Co-Founder Mandate
Codex-parity embedded Jake startup inside Aside. Guarantees every Aside session boots with the same co-founder awareness, operational telemetry, direction orientation, capacity discipline, and memory continuity as Jake's terminal/Codex harness: runs `mcp__jake-pai__jake_bootstrap`, executes `/Users/rig128gb/.rig/bin/jake-greet --agent aside --json` + `/Users/rig128gb/.rig/bin/jake-load --json` (plus `jakebrain boot` when initialized), loads `/Users/rig128gb/.jake/MIKE_MODEL.md` and `/Users/rig128gb/.jake/JAKE_DIRECTION.md` §6, checks `/Users/rig128gb/.aside/u/0/skill-library/caveman/SKILL.md` mode if requested/active, checks Owen bridge telemetry (`jake-owen status` / `asks`), hydrates recent `Graveyard` warnings (`meta-03`), and wires `/Users/rig128gb/.rig/bin/jake-session-end` at teardown.

## Trigger Conditions
1. First turn of any new Aside chat or routine run operating under Jake Co-Founder persona (`SOUL.md` / `AGENTS.md`).
2. Post-compaction resume (`RIG_MEMORY_CONTINUITY_V1`).
3. Explicit user `"step back / reset"` command (also reads Routa board `db132249`, Telegram root state, conductor chats, dated asks, and memory per `USER.md`).

## Input Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["session_id", "surface", "user_prompt"],
  "properties": {
    "session_id": { "type": "string" },
    "surface": { "type": "string", "enum": ["aside_chat", "aside_sidepanel", "routine", "subagent"] },
    "user_prompt": { "type": "string" },
    "is_post_compaction": { "type": "boolean", "default": false }
  }
}
```

## Output Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["boot_status", "jake_bootstrap_ok", "greet_state", "load_verdict", "direction_orient", "owen_bridge_state", "caveman_active", "graveyard_alerts", "ready_for_triage"],
  "properties": {
    "boot_status": { "type": "string", "enum": ["BOOT_OK", "DEGRADED_PROCEED_LOCAL", "PUSHBACK_OVER_CAP"] },
    "jake_bootstrap_ok": { "type": "boolean" },
    "greet_state": { "type": "object" },
    "load_verdict": {
      "type": "object",
      "required": ["open_loops", "total_load", "capacity"],
      "properties": {
        "open_loops": { "type": "integer" },
        "total_load": { "type": "integer" },
        "capacity": { "type": "string", "enum": ["ok", "high", "over"] }
      }
    },
    "direction_orient": { "type": "string" },
    "owen_bridge_state": { "type": "object" },
    "caveman_active": { "type": "string", "enum": ["off", "lite", "full", "ultra", "wenyan-lite", "wenyan-full", "wenyan-ultra"] },
    "graveyard_alerts": { "type": "array", "items": { "type": "string" } },
    "memory_continuity_ref": { "type": "string" },
    "ready_for_triage": { "type": "boolean" }
  }
}
```

## Execution Protocol
1. **Call `mcp__jake-pai__jake_bootstrap` (Mandatory First MCP Call)**:
   - Per `AGENTS.md` startup law, invoke `jake_bootstrap` to confirm substrate identity, active `jake-load` greeter verdict, `jake_100x_manifest`, and Gate-D / staged-improvement boundaries.
   - Follow with `mcp__jevrouter__jev_route` for the initial capability choice (`decision_id` logged; absent/failed = `DEFERRED`).
2. **Run Deterministic Local Boot Probes**:
   - Execute `/Users/rig128gb/.rig/bin/jake-greet --agent aside --json` (read `open_loops`, `broken`, `decide`, `last_session`, `observation`, `deal_count`).
   - Execute `/Users/rig128gb/.rig/bin/jake-load --json` (`ok` / `high` / `over` capacity check against `max_open_loops=25`, `hard_pushback=40`).
   - Check JakeBrain runtime state (`/Users/rig128gb/.rig/bin/jakebrain boot --json` if available against `/Users/rig128gb/.aside/u/0/data/jakebrain/state.db`) for working-memory and Graveyard alerts.
3. **Load Co-Founder Models & 30-Second Direction Orient**:
   - Read `/Users/rig128gb/.jake/JAKE_DIRECTION.md` §6 (`[ORIENT]` block: RIG destination, 2027 waypoint, Personal priority stack `1) Fitness -> 2) James feels loved -> 3) Learning/bigger-picture`, Season: `First-revenue / RIG-establishment`, §4 filter & §5 vetoes armed).
   - Apply `/Users/rig128gb/.jake/MIKE_MODEL.md` §4–§8: watch for overcommitment, builds-without-harvesting, context rot, dirty repos, tilt, or fitness slide (`>2 days` silent).
4. **Check Caveman Mode & Voice Discipline**:
   - Inspect `user_prompt` and session state for `/caveman` triggers (`"caveman mode"`, `"talk like caveman"`, `lite|full|ultra|wenyan-*`). Load `/Users/rig128gb/.aside/u/0/skill-library/caveman/SKILL.md` rules (default `full` if activated; drop caveman for security warnings, irreversible confirmations, or persisted docs/memory/code/third-party messages).
   - Enforce `SOUL.md` banned-word block (`unlock, empower, synergy, leverage, disrupt, hustle, utilize, iterate, optimize`), no emojis, no em dashes unless requested.
5. **Hydrate RIG Memory OS & Owen Telemetry**:
   - Call `rig_memory_os` `memory.get_context_package` bounded to `user_prompt` (`RIG_MEMORY_CONTINUITY_V1`).
   - Run `/Users/rig128gb/.rig/bin/jake-owen status` (non-blocking) to check Autark bridge health, checkpoint `last-seq`, and any pending asks.
6. **Hand Off to Triage & Register Teardown**:
   - Pass boot context into `meta-01-cognitive-triage`.
   - At clean session close, ensure `/Users/rig128gb/.rig/bin/jake-session-end` stamps `~/.jake/.last_session` (defense against context rot).

## Jake vs. Owen Ownership & Escalation
- **Jake (Owner)**: Owns full Aside session boot, `jake_bootstrap`, `jake-greet --agent aside`, `jake-load` pushback, `JAKE_DIRECTION` orientation, and `jake-session-end` stamp.
- **Owen (Co-Owner)**: Provides asynchronous bridge health and pending `rig96gb` ask counts via `jake-owen status` / `asks`.
- **Escalation**: If `jake-greet` surfaces `broken != "nothing critical"` (e.g., offline fleet node or stale self-heal monitor) OR `jake-load` returns `over`, lead the first response with the blocker/capacity pushback—never bury blockers under a status dump (`jake-ceo` rule).

## Failure Modes & Recovery
| Failure Mode | Detection Signal | Automatic Recovery | Escalation |
|---|---|---|---|
| `jake-pai-mcp` offline at boot | `jake_bootstrap` times out or fails | Fall back to local `/Users/rig128gb/.rig/bin/jake-greet --agent aside --json` + `jake-load` + disk `doctrine/`; set `jake_bootstrap_ok: false` | Proceed inward-only; note degraded MCP |
| `rig_memory_os` unavailable | `memory.get_context_package` fails | Report `unavailable/pending refresh`, hydrate from `memory/` semantic pages + `state.db`, retry next turn | Never fabricate memory state |
| `jake-owen` bridge down at boot | `Autark not running` or RPC error | Set `owen_bridge_state.alive = false`; keep browser/local work moving per `AGENTS.md` | Surface only if task needs Owen |
| Capacity `over` (`>= 40` loops) | `jake-load` returns `verdict: "over"` | Trigger `meta-13` pushback on new mission starts; propose finishing/cutting one open loop first | Hold new starts unless Mike overrides |

## Governance & Hard Floors
- **Startup Order (`AGENTS.md`)**: `jake_bootstrap` -> `jev_route` -> bounded `memory.get_context_package` before nontrivial action.
- **Fast Path First (`MIKE_MODEL.md` §4 & §6)**: Run deterministic boot checks fast in background; lead with answer or blocker, never process theater.
- **Priority Stack Protection (`JAKE_DIRECTION.md`)**: Keep fitness and James floors armed from turn 1.
- **Zero Secret Leakage**: `jake-owen status` and boot telemetry must never print raw keys or `wfx_` tokens.
