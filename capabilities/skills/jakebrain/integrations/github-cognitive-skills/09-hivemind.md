---
adapter_id: hivemind
repo: activeloopai/hivemind
url: https://github.com/activeloopai/hivemind
cognitive_layer: cross_agent_trace_distillation
mapped_metaskills:
  - meta-07
  - meta-11
  - meta-13
mapped_stages:
  - act
  - learn
  - wire
jake_owen_role: bidirectional_jake_owen_sync
callable_verb: distill-shared-skill
---

# 09. Hivemind Adapter (`activeloopai/hivemind`)

## Architectural Pattern Absorbed

Codifies the execution-trace to shared-agent skill extraction pattern from `activeloopai/hivemind`. When either Jake (Aside/Prime) or Owen (Autark workforce on `rig96gb`) solves a multi-step engineering or diagnostic workflow, raw execution traces contain both successful moves and dead-end retries. This adapter filters out failed or poisoned steps, compacts verified moves into a clean numbered `shared_procedure`, and attaches a SHA-256 provenance hash for cross-agent transfer.

Key local behaviors implemented:
- Trace sanitization that drops failed steps (`ok: false`), empty actions, and any step triggering `nmem-immune`.
- Bidirectional `source_agent` -> `target_agent` provenance tagging (`jake` <-> `owen`) bound to `autark_jake_owen_inward_sync`.
- Stable `distilled_skill_id` (`hm_<sha14>`) so identical verified traces deduplicate cleanly when synced between machines.

## JakeBrain Integration Map

- **4-Tier Memory Bus**:
  - **Episodic**: Reads raw execution traces from finished runs.
  - **Procedural**: Emits clean, shareable multi-step procedures ready for runbook indexing or skill packaging.
- **MetaSkills (`meta-01`..`meta-18`)**:
  - `meta-07` (Action & Delegation): Turns completed delegated runs into reusable workflows.
  - `meta-11` (Learning & Retros): Prevents knowledge silos between Jake on `rig128gb` and Owen on `rig96gb`.
  - `meta-13` (Wiring & Bridges): Structures payloads for the Autark Jake-Owen bridge (`~/.rig/bin/jake-owen`).
- **95-Step Stages**: Wires into **Act** (`jb-act-mission-ledger`), **Learn** (`jb-learn-lessons`), and **Wire** (`jb-wire-bridge-plan`).
- **Council / Roast-Room & Owen Bridge**: Primary bidirectional learning pipe between Jake and Owen. Owen's verified engineering recipes flow into JakeBrain, and Jake's verified strategy/governance procedures flow back to Owen's skill store.

## Input / Output Contract (JSON)

### Input Payload
```json
{
  "source_agent": "owen",
  "target_agent": "jake",
  "trace": [
    {"action": "check_disjoint_scopes", "result": "0 overlaps", "ok": true},
    {"action": "run_self_test", "result": "22/22 pass", "ok": true},
    {"action": "stale_step", "result": "timeout", "ok": false}
  ]
}
```

### Output Payload
```json
{
  "distilled_skill_id": "hm_7a6b5c4d3e2f10",
  "source_agent": "owen",
  "target_agent": "jake",
  "accepted_steps": 2,
  "skipped_or_failed_steps": 1,
  "shared_procedure": [
    {"step": 1, "action": "check_disjoint_scopes", "expected_signal": "0 overlaps"},
    {"step": 2, "action": "run_self_test", "expected_signal": "22/22 pass"}
  ],
  "bridge_channel": "autark_jake_owen_inward_sync",
  "provenance_sha256": "7a6b5c4d3e2f10"
}
```

## Callable Local Execution

```bash
/usr/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py \
  --invoke hivemind \
  --payload '{"source_agent":"owen","target_agent":"jake","trace":[{"action":"probe_autark_rpc","result":"200 ok","ok":true},{"action":"mark_seq_max","result":"seq=384","ok":true}]}' \
  --json
```

## Safety & Governance Boundary

- **nmem-immune Defense**: Screens every `action` and `result` entry before inclusion so prompt injections embedded in tool outputs cannot propagate from Owen to Jake or vice versa.
- **Gate-D Inward-Only Boundary**: Strictly inward trace distillation. Does not invoke Autark RPC `messages.send`, post to external chats, or deploy skills without operator/Jev review.
- **Provenance Honesty**: Records exact `source_agent` and `skipped_or_failed_steps` counts; never invents execution steps not present in the input trace.
