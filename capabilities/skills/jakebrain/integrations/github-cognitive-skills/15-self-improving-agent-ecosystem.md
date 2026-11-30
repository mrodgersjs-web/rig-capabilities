---
adapter_id: self-improving-agent-ecosystem
repo: Git-on-my-level/self-improving-agent-ecosystem
url: https://github.com/Git-on-my-level/self-improving-agent-ecosystem
cognitive_layer: experiment_kernel_and_health_observer
mapped_metaskills:
  - meta-08
  - meta-10
  - meta-14
  - meta-18
mapped_stages:
  - verify
  - learn
  - observe
  - build_checks
jake_owen_role: jake_evaluates_owen_monitors
callable_verb: evaluate-experiment
---

# 15. Self-Improving Agent Ecosystem Adapter (`Git-on-my-level/self-improving-agent-ecosystem`)

## Architectural Pattern Absorbed

Codifies the decoupled experiment kernel, hard evaluation gates, and continuous health observer pattern from `Git-on-my-level/self-improving-agent-ecosystem`. Self-improvement loops fail silently when the agent that builds a tweak also grades it or ignores rising error rates. This adapter separates experiment execution from promotion judgment by requiring three simultaneous conditions: health within `max_error_rate`, an explicit `independent_verifier: true` flag, and a measured gain meeting `min_gain`.

Key local behaviors implemented:
- Four deterministic promotion verdicts: `PROMOTE_CANDIDATE`, `REJECT_INSUFFICIENT_GAIN`, `HOLD_NEED_INDEPENDENT_VERIFIER`, and `ROLLBACK_HEALTH_BREACH`.
- Automatic `rollback_required: true` trigger whenever candidate `error_rate` exceeds `max_error_rate`, regardless of headline metric gain.
- Explicit numeric `metric_delta` calculation without rounding up or masking noise.

## JakeBrain Integration Map

- **4-Tier Memory Bus**:
  - **Episodic**: Records experiment outcomes and rollback triggers into the JSONL event ledger.
  - **Procedural**: Controls whether a candidate procedural tweak is allowed to graduate into a skill card proposal.
- **MetaSkills (`meta-01`..`meta-18`)**:
  - `meta-08` (Self-Improvement & Patch Loop): Core promotion/rejection decision gate for nightly experiments.
  - `meta-10` (Critique & Roast-Room): Enforces independent verifier separation (Goldfish rule).
  - `meta-14` (Observability & Health): Enforces error-rate ceilings and rollback safety.
  - `meta-18` (Build Checks & Preflight): Integrates shadow-cycle replays before promotion.
- **95-Step Stages**: Wires into **Verify** (`jb-verify-judge-done`, `jb-verify-math-fixtures`), **Learn** (`jb-learn-soak-read`), **Observe** (`jb-observe-status-md`, `jb-observe-cycles`), and **Build Checks** (`jb-build-shadow-cycle`).
- **Council / Roast-Room & Owen Bridge**: Jake runs the decoupled evaluation verdict; Owen's health watcher on `rig96gb` supplies real error-rate telemetry and executes rollback on `ROLLBACK_HEALTH_BREACH`.

## Input / Output Contract (JSON)

### Input Payload
```json
{
  "experiment_id": "exp_fts_rank_v2",
  "baseline_metric": 0.78,
  "candidate_metric": 0.86,
  "error_rate": 0.01,
  "max_error_rate": 0.05,
  "min_gain": 0.03,
  "independent_verifier": true
}
```

### Output Payload
```json
{
  "experiment_id": "exp_fts_rank_v2",
  "metric_delta": 0.08,
  "health_ok": true,
  "independent_verifier": true,
  "decision": "PROMOTE_CANDIDATE",
  "rollback_required": false
}
```

## Callable Local Execution

```bash
/usr/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py \
  --invoke self-improving-agent-ecosystem \
  --payload '{"experiment_id":"exp_01","baseline_metric":0.80,"candidate_metric":0.85,"error_rate":0.09,"max_error_rate":0.05,"min_gain":0.02,"independent_verifier":true}' \
  --json
```

## Safety & Governance Boundary

- **nmem-immune Defense**: Evaluates strictly typed numeric and boolean telemetry; never parses untrusted prose as evaluation instructions.
- **Gate-D Inward-Only Boundary**: `PROMOTE_CANDIDATE` authorizes drafting a `CARD-n` proposal only. It never modifies live deployments or bypasses `HOLD-DEPLOY`.
- **No Self-Grading**: Setting `independent_verifier: false` unconditionally returns `HOLD_NEED_INDEPENDENT_VERIFIER` even on large metric gains.
