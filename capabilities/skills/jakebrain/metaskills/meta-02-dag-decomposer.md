---
id: meta-02
name: dag-decomposer
tier: planning
owner: jake
co_owner: owen
triggers:
  - on_triage_swarm_routed
  - on_multi_file_build
  - on_cross_host_workflow
  - on_goal_decompose
memory_tiers:
  - working
  - procedural
  - graveyard
pipeline_stages:
  - think
  - decide
  - act
hard_gates:
  - disjoint_write_scopes
  - no_fake_serial_waits
  - explicit_model_pinning
  - done_test_per_node
---

# MetaSkill 02: DAG Decomposer

## Purpose & Co-Founder Mandate
Recursively decompose complex goals into a directed acyclic graph (DAG) of bounded, verifiable execution nodes with strictly disjoint write scopes and true dependency edges. Under `AGENTS.md` ("No fake waiting") and `/swarm` doctrine, any step that does not consume the output of another step MUST run in parallel, never artificially serialized. Every leaf node must declare its exact `WRITE_SCOPE`, explicit `{ provider, modelId }` pin, `VERIFY_CMD`, and `done_test` before a single worker spawns.

## Trigger Conditions
1. `meta-01-cognitive-triage` outputs `route_tier` in `["JAKE_OWEN_SWARM", "COUNCIL_ROAST_REDTEAM"]` or `SINGLE_AGENT` with `>= 3` distinct deliverables.
2. Any task invoking `/swarm`, `/goal` (`goal-decompose`), or `jake-pai-mcp` `crew_dispatch` / `workflow_run`.
3. Detection of write-scope collision risk or circular dependency in an existing plan.

## Input Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["goal_id", "objective", "done_predicate", "hydrated_context"],
  "properties": {
    "goal_id": { "type": "string" },
    "objective": { "type": "string" },
    "done_predicate": { "type": "string" },
    "hydrated_context": {
      "type": "object",
      "properties": {
        "existing_files": { "type": "array", "items": { "type": "string" } },
        "graveyard_warnings": { "type": "array", "items": { "type": "string" } },
        "available_models": { "type": "array", "items": { "type": "object" } },
        "laptop_load_1m": { "type": "number" }
      }
    },
    "max_parallel_workers": { "type": "integer", "minimum": 1, "maximum": 8, "default": 4 }
  }
}
```

## Output Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["goal_id", "dag_hash", "nodes", "edges", "critical_path", "integration_owner"],
  "properties": {
    "goal_id": { "type": "string" },
    "dag_hash": { "type": "string" },
    "nodes": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["node_id", "title", "owner", "host", "model_pin", "write_scope", "inputs_consumed", "verify_cmd", "is_outward"],
        "properties": {
          "node_id": { "type": "string" },
          "title": { "type": "string" },
          "owner": { "type": "string", "enum": ["jake_parent", "aside_subagent", "owen_rig96gb", "orca_crew"] },
          "host": { "type": "string", "enum": ["laptop", "rig96gb", "rig256gb"] },
          "model_pin": { "type": "string" },
          "fallback_pin": { "type": "string" },
          "write_scope": { "type": "array", "items": { "type": "string" } },
          "read_only_refs": { "type": "array", "items": { "type": "string" } },
          "inputs_consumed": { "type": "array", "items": { "type": "string" } },
          "verify_cmd": { "type": "string" },
          "is_outward": { "type": "boolean" }
        }
      }
    },
    "edges": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["from", "to", "artifact_consumed"],
        "properties": {
          "from": { "type": "string" },
          "to": { "type": "string" },
          "artifact_consumed": { "type": "string" }
        }
      }
    },
    "critical_path": { "type": "array", "items": { "type": "string" } },
    "integration_owner": { "type": "string", "enum": ["jake_parent", "goldfish_verifier"] }
  }
}
```

## Execution Protocol
1. **Define Global Done Predicate First**:
   - Write a runnable shell/Python/HTTP/UI check that fails before execution and exits `0` only when all deliverables exist and pass.
2. **Inventory Real Data Dependencies (Kill Fake Serial Waits)**:
   - For every proposed step $B$ after step $A$, require `artifact_consumed`: the exact file, schema, or output from $A$ that $B$ parses.
   - If $B$ does not consume an output from $A$, delete the edge `(A -> B)` so $A$ and $B$ execute in the same parallel wave.
3. **Partition Disjoint Write Scopes**:
   - Compute pairwise intersection of `write_scope` across all concurrent nodes.
   - Any shared manifest, router, `index.json`, or entrypoint (`server/index.js`, `SKILL.md`) is held out of worker `write_scope` and assigned either to a downstream integration node or exclusively to `jake_parent`.
   - Before touching existing repo files, add a pre-flight backup node (timestamped copy in session `tmp/`).
4. **Assign Host & Model Pin Per Node**:
   - Check live laptop load (`sysctl -n vm.loadavg` / `rig-load-top`). Per `jake-ceo`, cap local subagents when 1-min load `> 40` and offload heavy builds/scrapes to `rig96gb` (Owen) or `rig256gb`.
   - Call `subagent(action="list_models")` and `mcp__jevrouter__jev_route` to pin distinct healthy model pools across concurrent slices (preventing single-provider 429 cascades).
   - If using `jake-pai-mcp` `crew_dispatch`, enforce LS15 check (`brief + referenced files < 60%` of target model context window) and `WORKING_CAP = 5`.
5. **Attach Verification & Goldfish Node**:
   - Every worker node gets a deterministic `verify_cmd`.
   - Append a mandatory zero-context `Goldfish` verification node (`meta-08-verification-gatekeeper`) that reads the integrated output through a separate tool path.
6. **Register Mission & Emit DAG**:
   - Persist DAG structure via `/Users/rig128gb/.rig/bin/jakebrain` (when active) or session artifact, and open `write_todos` matching the DAG waves.

## Jake vs. Owen Ownership & Escalation
- **Jake (Owner)**: Owns DAG topology, write-scope disjointness proof, Aside browser nodes, parent integration, and Goldfish verification spawn.
- **Owen (Co-Owner)**: Owns remote Workforce (`wf`) sub-DAG execution on `rig96gb` when delegated via `meta-06-jake-owen-handoff`, reporting real task IDs and artifact paths back.
- **Escalation**: If a cycle is detected, two nodes require the same mutable file simultaneously, or `is_outward == true` without an approved `gate_d_request` ID, halt decomposition and surface the blocker.

## Failure Modes & Recovery
| Failure Mode | Detection Signal | Automatic Recovery | Escalation |
|---|---|---|---|
| Write-scope overlap between parallel workers | Non-empty intersection in `write_scope` sets | Split overlapping file to parent integrator or add real dependency edge | Block dispatch until disjoint |
| Fake serial dependency | Edge `(A -> B)` has empty `artifact_consumed` | Remove edge and promote `B` to parallel wave | None (auto-resolved) |
| Context overflow in Orca crew brief | `brief_bytes + ref_bytes >= 0.6 * ctx_window` (LS15) | Split node into smaller sub-slices or compact refs via `meta-12` | Halt `crew_dispatch` if still over |
| Provider 429 rate-limit storm | Concurrent nodes pinned to identical seat | Spread pins across Pool A–F (`chatgpt-pool`, `google-antigravity`, `aside`, `rigopt`) | Re-pin failed node once; mark `[blocked]` if all pools down |

## Governance & Hard Floors
- **No Fake Waiting (`AGENTS.md`)**: Serial edges are forbidden unless a real input dependency exists.
- **Disjoint Write Scopes (`/swarm`)**: Zero shared mutable targets across parallel workers.
- **Explicit Model Pinning (`subagent-model-pinning`)**: Every worker node carries explicit `{ provider, modelId }` + `fallback -> BLOCKED`.
- **Inward-Only Workers (`doctrine/outward-actions.md`)**: Any node with `is_outward: true` may only emit a draft payload staged via `gate_d_request`.
- **No-Oracle & Minors Floors**: Propagate `no-oracle.md` and `models-and-secrets.md` invariants into every node's `HARD_INVARIANTS` block.
