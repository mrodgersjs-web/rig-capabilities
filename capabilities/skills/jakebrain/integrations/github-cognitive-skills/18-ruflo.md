---
adapter_id: ruflo
repo: ruvnet/ruflo
url: https://github.com/ruvnet/ruflo
cognitive_layer: swarm_state_and_adaptive_routing
mapped_metaskills:
  - meta-07
  - meta-09
  - meta-13
  - meta-14
mapped_stages:
  - act
  - wire
  - observe
jake_owen_role: swarm_coordinator_bus
callable_verb: sync-swarm-state
---

# 18. Ruflo Swarm State & Adaptive Routing Adapter (`ruvnet/ruflo`)

## Architectural Pattern Absorbed

Codifies the swarm state synchronization and adaptive routing memory pattern from `ruvnet/ruflo` into JakeBrain's SQLite `swarm_state` table. When multiple parallel slices or worker lanes execute concurrently (such as a 4-slice `/swarm` build), the coordinator needs a single durable view of each lane's owner, status, write scope, and quality score - plus an adaptive hint naming the highest-performing lane for follow-on routing.

Key local behaviors implemented:
- Atomic upsert of parallel lane records (`lane_id`, `owner`, `status`, `write_scope`, `score`, `updated_at`) in SQLite `swarm_state`.
- Live aggregation of `status_counts` (`running`, `completed`, `blocked`, etc.) across the whole swarm registry.
- Deterministic `top_performing_lane` and `adaptive_route_hint` extraction ranked by recorded lane score.

## JakeBrain Integration Map

- **4-Tier Memory Bus**:
  - **Working**: Tracks live parallel lane state during an active swarm run.
  - **Episodic**: Logs every sync snapshot hash to `adapter_events.jsonl`.
  - **Procedural**: Feeds historical lane performance into future `/swarm` and `/ruflo` worker routing.
- **MetaSkills (`meta-01`..`meta-18`)**:
  - `meta-07` (Action & Delegation): Coordinates parallel worker execution states.
  - `meta-09` (Swarm & Multi-Lane Context): Core durable state bus for multi-slice builds.
  - `meta-13` (Wiring & Bridges): Synchronizes lane statuses across Jake (Aside) and Owen (`rig96gb`).
  - `meta-14` (Observability & Health): Exposes stuck or blocked lanes via `status_counts`.
- **95-Step Stages**: Wires into **Act** (`jb-act-board-queue`), **Wire** (`jb-wire-owners`), and **Observe** (`jb-observe-status-md`, `jb-observe-watcher`).
- **Council / Roast-Room & Owen Bridge**: Complements RIG's installed `/ruflo` pack by giving JakeBrain a zero-dependency local SQLite swarm ledger that survives session compactions and bridge restarts.

## Input / Output Contract (JSON)

### Input Payload
```json
{
  "lanes": [
    {
      "lane_id": "slice-4",
      "owner": "gemini-4-neon-high",
      "status": "completed",
      "write_scope": "integrations/github-cognitive-skills",
      "score": 0.97
    },
    {
      "lane_id": "slice-3",
      "owner": "worker-3",
      "status": "running",
      "write_scope": "memory-bus",
      "score": 0.88
    }
  ]
}
```

### Output Payload
```json
{
  "synced_lanes": 2,
  "total_active_registry": 2,
  "status_counts": {
    "completed": 1,
    "running": 1
  },
  "top_performing_lane": {
    "lane_id": "slice-4",
    "owner": "gemini-4-neon-high",
    "status": "completed",
    "write_scope": "integrations/github-cognitive-skills",
    "score": 0.97
  },
  "adaptive_route_hint": "gemini-4-neon-high"
}
```

## Callable Local Execution

```bash
/usr/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py \
  --invoke ruflo \
  --payload '{"lanes":[{"lane_id":"lane_a","owner":"owen","status":"completed","write_scope":"build/a","score":0.95}]}' \
  --json
```

## Safety & Governance Boundary

- **nmem-immune Defense**: Stores bounded structured lane metadata only; never treats `write_scope` or `status` strings as executable commands.
- **Gate-D Inward-Only Boundary**: Syncs local swarm state exclusively; never spawns new subagents, alters model pinning, or triggers outward messages.
- **Honest Status**: Reports exact persisted status counts from SQLite; never fabricates completion for lanes still marked `running` or `blocked`.
