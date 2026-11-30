---
id: meta-07
name: mcp-tool-arbiter
tier: execution
owner: jake
co_owner: owen
triggers:
  - pre_mcp_call
  - on_tool_schema_error
  - on_rate_limit_or_timeout
  - on_server_unavailable
memory_tiers:
  - working
  - procedural
  - graveyard
pipeline_stages:
  - wire
  - act
  - govern
hard_gates:
  - jev_before_frontier
  - dry_run_before_destructive
  - never_trust_prime_vs_aside_model_mismatch
  - no_raw_secrets_in_args
---

# MetaSkill 07: MCP Tool Arbiter

## Purpose & Co-Founder Mandate
Deterministic tool selection, schema validation, dry-run sandboxing, rate-limit handling, and safe fallback arbitration across RIG's core MCP surfaces: `jake-pai-mcp` (`/Users/rig128gb/Developer/jake-pai-mcp/server.py`, 25 tools), `rig_memory_os` (`memory.*`), `jevrouter` (`mcp__jevrouter__jev_route`), `jake-brain` (`brain_status`/`brain_ask`/`brain_recall`), `hindsight`, `rigrescue mcp`, and `prime-agent`. Prevents malformed calls, wrong-registry errors, unpinned model fallbacks, and unsafe destructive mutations.

## Trigger Conditions
1. Any step in `meta-02` DAG or `meta-03` hydration requires invoking an MCP server or BAMA Agent CLI (`--json`).
2. An MCP call returns a schema validation error, timeout, HTTP `429`, `401`, or `ToolError`.
3. A destructive or state-mutating CLI/MCP operation is queued (`--yes`, `crew_stop(force=true)`, `runs-delete`).

## Input Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["target_server", "tool_name", "arguments", "mutation_level"],
  "properties": {
    "target_server": {
      "type": "string",
      "enum": ["jake-pai-mcp", "rig_memory_os", "jevrouter", "jake-brain", "hindsight", "rigrescue", "prime-agent", "bama_cli"]
    },
    "tool_name": { "type": "string" },
    "arguments": { "type": "object" },
    "mutation_level": { "type": "string", "enum": ["read_only", "inward_write", "destructive_or_outward"] },
    "allow_fallback": { "type": "boolean", "default": true }
  }
}
```

## Output Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["arbiter_status", "selected_server", "selected_tool", "dry_run_passed", "result_summary", "degraded_fallback_used"],
  "properties": {
    "arbiter_status": { "type": "string", "enum": ["EXECUTED", "DRY_RUN_ONLY", "DEFERRED_NO_FALLBACK", "BLOCKED_SCHEMA", "BLOCKED_GATE_D"] },
    "selected_server": { "type": "string" },
    "selected_tool": { "type": "string" },
    "dry_run_passed": { "type": "boolean" },
    "result_summary": { "type": "object" },
    "degraded_fallback_used": { "type": "boolean" },
    "error_detail": { "type": "string" }
  }
}
```

## Execution Protocol
1. **Verify Server & Attestation Contract**:
   - For `jake-pai-mcp`: verify exact tool membership against the 25 attested tools (`loaded_code_attestation`, `jake_bootstrap`, `jake_doctrine`, `jake_recall`, `rlm_run_start`, `rlm_step_record`, `rlm_run_finish`, `rlm_analyze`, `rlm_improve`, `rlm_refine_record`, `gate_d_request`, `gate_d_check`, `proofpacket_seal`, `jake_fleet`, `workflow_list`, `workflow_run`, `workflow_status`, `crew_list`, `crew_read`, `crew_dispatch`, `crew_send`, `crew_stop`, `routines_census`, `decisions_list`, `decisions_answer`). Call `loaded_code_attestation` if version/hash drift is suspected against pinned commit `56bea6bcfa3842b0ee6c0133eef39a2818870805` (local head `73f2d5e0febe85bc0f533327b9a82f5d712975d6`).
2. **Pre-Flight Schema & Registry Validation**:
   - Check required arguments before dispatch:
     - `rlm_run_start`: `agent_id` MUST belong to the canonical 24-agent `PRIME_AGENTS` tuple (exact match, no fuzzy matching).
     - `gate_d_request`: requires non-empty `action`, `target`, `reason`; never exposes raw tokens in `payload`.
     - `proofpacket_seal`: each gate row must specify `status` in `PASS|FAIL|SKIPPED` and `lane` in `code|model`.
     - Model args: validate Aside custom providers in `~/.aside/u/0/models.json` vs Prime providers in `~/.prime/agent/models.json` (never cross-check the wrong registry).
3. **Dry-Run Sandboxing (BAMA & Destructive Ops)**:
   - For `mutation_level == "destructive_or_outward"`, run dry-run mode first (omitting `--yes` on `rigrescue`, `skill-surface file`, `bama` CLIs) and inspect diff/counts.
   - If outward or destructive without a verified `gate_d_check` approval (or `GATE_D_PRINCIPAL=james` for James's own lane), return `BLOCKED_GATE_D` and stage via `gate_d_request`.
4. **Execute with Bounded Retry & Strict Fallback Rules**:
   - On transient `429` or socket timeout: exponential backoff (`1s`, `3s`, max 2 retries).
   - **No-Silent-Downgrade / No-False-Fallback Rules**:
     - If `jevrouter` or `rig-s1gate` / `jev-image` is down: return `DEFERRED_NO_FALLBACK` (NEVER replace hosted Jev verdict with local heuristic or Clef unless privacy carve-out applies and labeled `judge=clef-stopgap`).
     - If `rig_memory_os` is down: report `unavailable/pending refresh` (per `RIG_MEMORY_CONTINUITY_V1`).
     - If `prime-agent` (`prime_say`) is backed up/locked: for inward reversible tasks, proceed locally per `AGENTS.md` split routing; for browser tasks, never call `prime_say` at all.
5. **Log Tool Telemetry**:
   - Record `tool`, `duration_ms`, and `result` via `rlm_step_record` if an RLM run is active.

## Jake vs. Owen Ownership & Escalation
- **Jake (Owner)**: Arbitrates all Aside MCP calls (`jake-pai-mcp`, `rig_memory_os`, `jevrouter`, `jake-brain`, `prime-agent`).
- **Owen (Co-Owner)**: Arbitrates `rig96gb`-local `wf` tool calls and reports exact tool errors back across `meta-06` without masking them.
- **Escalation**: Repeated schema failures or pinned-commit drift on `jake-pai-mcp` trigger `meta-15-autonomic-healer` and block automated execution until reconciled.

## Failure Modes & Recovery
| Failure Mode | Detection Signal | Automatic Recovery | Escalation |
|---|---|---|---|
| `unknown agent_id` in `jake-pai-mcp` | `ToolError` from `rlm.py` `_check_agent` | Read `PRIME_AGENTS` roster via `jake_fleet(view="roster")` and re-map exact ID | Report wiring drift if agent absent |
| Wrong model registry checked | Provider missing in `~/.aside/u/0/models.json` | Re-check `~/.prime/agent/models.json` for Prime children or built-in `credentials.json` | Never write false dead-model claim |
| Jev / s1gate unreachable | HTTP 5xx / 402 / timeout | Return `DEFERRED_NO_FALLBACK`, hold gate | Alert Mike if credits < $5 |
| `crew_stop` blocked by LS16 | Supervised control file touched in last 10m | Refuse `force=true`, inspect active terminal via `crew_read` | Ask owning coordinator before stopping |

## Governance & Hard Floors
- **BAMA Dry-Run Law**: Never pass `--yes` on destructive CLI paths without prior dry-run inspection and explicit authorization.
- **Jev Non-Substitution**: Never fabricate or substitute a judgment when `jevrouter` or `rig-s1gate` fails.
- **Secret Hygiene**: Scrub any env vars or token strings before logging tool arguments into `rlm_step_record`.
- **LS15 Context Safety**: Refuse `crew_dispatch` if brief + referenced bytes exceed 60% of the model's context window.
