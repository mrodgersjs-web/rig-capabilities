---
id: meta-15
name: autonomic-healer
tier: resilience
owner: jake
co_owner: owen
triggers:
  - on_service_or_port_down
  - on_http_502_or_429_or_connection_refused
  - on_crashloop_or_host_outage
  - on_mcp_or_bridge_failure
memory_tiers:
  - working
  - procedural
  - graveyard
pipeline_stages:
  - observe
  - verify
  - govern
hard_gates:
  - rigrescue_before_restart
  - never_trust_launchd_running_lie
  - gate_d_for_restarts_and_destructive_ops
  - never_unpause_paused_routine
  - probe_provider_first
---

# MetaSkill 15: Autonomic Healer

## Purpose & Co-Founder Mandate
Runtime fault interception, deterministic log diagnosis (`rigrescue`), provider probing (`provider-probe-first`), circuit breakers, exponential backoff, safe rollback execution, and self-repair staging. Enforces `rigrescue` doctrine ("before you restart anything: run the triage, read the signature, then decide"), `fleet-host-outages.md` ("logins dead + HTTP alive = memory starvation"), and `models-and-secrets.md` ("launchd `state=running` can lie when a workerless PID is stuck in `U` state without listening on its port").

## Trigger Conditions
1. Connection refused, HTTP `502`/`503`/`429`, MCP server crash, or Autark bridge `exit 2`.
2. `jake-greet` or `rig-load-top` surfaces offline fleet nodes, stale monitors, or recent `.err` logs.
3. Unexpected `BLOCK` or `ESCALATE` verdicts from model gates (`provider-probe-first`: always probe the provider with a real completion before blaming code or rubrics).
4. Test regression or broken migration requiring rollback.

## Input Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["fault_id", "service_or_surface", "symptom", "host"],
  "properties": {
    "fault_id": { "type": "string" },
    "service_or_surface": { "type": "string" },
    "symptom": { "type": "string" },
    "host": { "type": "string", "enum": ["laptop", "rig96gb", "rig256gb", "blackwell", "external_api"] },
    "port": { "type": "integer" },
    "log_path": { "type": "string" },
    "last_good_commit_or_backup": { "type": "string" }
  }
}
```

## Output Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["fault_id", "diagnosis_status", "provider_probe", "rigrescue_signatures", "circuit_state", "remediation_plan", "draft_commands_gate_d"],
  "properties": {
    "fault_id": { "type": "string" },
    "diagnosis_status": { "type": "string", "enum": ["TRANSIENT_RECOVERED", "ROLLED_BACK_SAFE", "DIAGNOSED_DRAFT_HEAL", "UNKNOWN_LOG_NEEDS_INSPECT", "BLOCKED_HOST_STARVATION"] },
    "provider_probe": { "type": "object" },
    "rigrescue_signatures": { "type": "array", "items": { "type": "object" } },
    "circuit_state": { "type": "string", "enum": ["CLOSED", "HALF_OPEN", "OPEN_TRIPPED"] },
    "remediation_plan": { "type": "string" },
    "draft_commands_gate_d": { "type": "array", "items": { "type": "string" } },
    "gate_d_request_id": { "type": "string" }
  }
}
```

## Execution Protocol
1. **Probe Model Provider & Real Socket First (`provider-probe-first` + `models-and-secrets.md`)**:
   - If a gate, rubric, or model call failed unexpectedly, send a minimal live completion probe to the provider/router first so a provider outage is never misdiagnosed as a code or rubric bug.
   - If diagnosing a local service (`rig-auto-router` `:18768`, `rigopt` `:4878`, `mimo-plan` `:8660`, `LiteLLM` `192.168.68.53:4000`, `Hindsight` `:8890`, `Autark` `:47811`), check the actual TCP socket (`lsof -nP -iTCP:<port>`) and HTTP health endpoint—NEVER trust `launchctl` `state=running` alone.
2. **Run Deterministic `rigrescue` Triage Before Any Restart**:
   - Run `~/.local/bin/rigrescue triage run --service <service> --json` (or `rigrescue analyze <log_path> --json`).
   - Treat matched signatures as leads and quoted log lines as facts. If no signature matches (`UNKNOWN`), inspect raw tail + system memory/disk (`df -h`, `vm_stat`, `ssh` responsiveness for memory-starvation signature).
3. **Circuit Breaker & Backoff / Failover**:
   - For transient `429` or brief timeouts: exponential backoff (`1s`, `3s`, `9s`, max 3 attempts) and trip circuit `OPEN_TRIPPED` for that provider seat, failing over to healthy Seat-Spread pools (`chatgpt-pool`, `google-antigravity`, `aside`, `rigopt/auto`) without silent capability downgrades.
4. **Inward Safe Rollback vs. Service Restart Gate**:
   - If a local file edit broke a test or `Aside` tmp backup exists, restore from timestamped backup and re-run `VERIFY_CMD`.
   - Per `rigrescue` rule 4 ("Every command under draft commands needs Mike's approval of the exact text before it runs, especially restarts"), stage service restarts, `launchctl` changes, or remote reboots via `gate_d_request` as `draft_commands_gate_d`—unless inside an explicitly authorized local sandbox/session cleanup.
5. **Log Incident & Write Graveyard Entry**:
   - Record fault signature, evidence lines, and verified fix/draft into `meta-09` (`Graveyard` / `rigrescue` provenance format).

## Jake vs. Owen Ownership & Escalation
- **Jake (Owner)**: Runs `rigrescue`, provider/socket probes, Seat-Spread failover in Aside, local backup rollbacks, and `gate_d_request` staging for host/service restarts.
- **Owen (Co-Owner)**: Monitors `rig96gb` `wf` daemon health and OWC mount stability; reports exact process/log failures to Jake via `meta-06` and halts crashing workers.
- **Escalation**: Host-level memory starvation (`logins dead + HTTP alive`), Blackwell SSH policy denials, or `OPEN_TRIPPED` critical gateways (`LiteLLM`, `Hindsight`, `Jev`) escalate immediately per `mike-time-protocol.md` interrupt criteria (`account/service at risk`).

## Failure Modes & Recovery
| Failure Mode | Detection Signal | Automatic Recovery | Escalation |
|---|---|---|---|
| Provider outage blamed on code/rubric | Unexpected `BLOCK` / empty output on valid input | Run `provider-probe-first` real completion check before editing code | Failover seat or report `DEFERRED` |
| `launchd` reports `running` but port dead | `lsof -nP -iTCP:<port>` empty despite `state=running` | Flag portless/workerless `U`-state daemon via `rigrescue` | Stage restart draft via Gate-D |
| Host memory starvation (`rig256gb`/`rig96gb`) | HTTP responds while SSH/logins hang or fail | Avoid hammering host with parallel spawns; throttle load | Surface host starvation alert to Mike |
| Disk full (`/System/Volumes/Data` 100%) | SQLite WAL / `openTab` / `tmp/` creation fails | Report disk-full signature; point to `~/.rig/offload/clean_tmp.sh` (dry-check) | Escalate cleanup approval |

## Governance & Hard Floors
- **Never Unpause Paused Routines (`AGENTS.md`)**: Healing NEVER re-arms a paused routine without Mike's explicit word.
- **Restart Approval (`rigrescue`)**: Service restarts generated by `rigrescue` remain `DRAFT` until approved (`Gate-D`).
- **No Unaudited `rigrescue` Rules**: Only add new signatures to `rig.json` with exact quoted log provenance (`file:line`).
- **No Load-Testing Live Aside (`AGENTS.md`)**: Never stress-test the live Aside daemon as a diagnostic step.
