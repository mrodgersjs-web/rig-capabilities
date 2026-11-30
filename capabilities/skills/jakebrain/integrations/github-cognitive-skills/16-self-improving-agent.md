---
adapter_id: self-improving-agent
repo: Alchedata/self-improving-agent
url: https://github.com/Alchedata/self-improving-agent
cognitive_layer: eval_gated_drift_governance
mapped_metaskills:
  - meta-08
  - meta-10
  - meta-14
  - meta-15
mapped_stages:
  - verify
  - observe
  - govern
jake_owen_role: roast_room_and_jev_gate
callable_verb: check-drift-and-gate-patch
---

# 16. Self-Improving Agent Drift & Gate Adapter (`Alchedata/self-improving-agent`)

## Architectural Pattern Absorbed

Codifies the eval-gated self-modification and runtime drift governance pattern from `Alchedata/self-improving-agent`. Before an agent proposes any edit to its own prompts, rules, or skills, this adapter compares current eval distributions against baseline scores to detect runtime drift (`<= -0.05`), checks whether the proposed diff touches protected system surfaces (`app/jake_brain`, `.rig/live/jake-brain`, `s1gate`, `judge`), and enforces the presence of both `eval_passed: true` and a non-empty `jev_receipt`.

Key local behaviors implemented:
- Deterministic mean comparison between `baseline_scores` and `current_scores` with explicit `drift_alert` thresholding.
- Hard protected-surface blocklist enforcing RIG's rule that no agent edits its own judge or live production brain tree.
- Strict fail-closed `self_mod_verdict`: returns `APPROVED_FOR_CARD` only when unprotected, eval-green, and Jev-receipted; otherwise returns `BLOCKED_OR_DEFERRED`.

## JakeBrain Integration Map

- **4-Tier Memory Bus**:
  - **Semantic**: Tracks baseline vs. current quality distributions over time.
  - **Procedural**: Governs whether a self-modification proposal may be packaged as a `CARD-n` change card.
- **MetaSkills (`meta-01`..`meta-18`)**:
  - `meta-08` (Self-Improvement & Patch Loop): Prevents unverified self-edits from slipping into skills.
  - `meta-10` (Critique & Roast-Room): Supplies drift telemetry into Roast-Room audits.
  - `meta-14` (Observability & Health): Raises `drift_alert` when runtime scores regress.
  - `meta-15` (Governance & Hard Floors): Blocks edits to protected judges and live runtime directories.
- **95-Step Stages**: Wires into **Verify** (`jb-verify-s1gate`, `jb-verify-evidence-file`), **Observe** (`jb-observe-issues`, `jb-observe-status-md`), and **Govern** (`jb-govern-brief-rules`, `jb-govern-outward-check`).
- **Council / Roast-Room & Owen Bridge**: Mandatory Roast-Room and Jev checkpoint whenever Jake or Owen proposes upgrading a skill or prompt template.

## Input / Output Contract (JSON)

### Input Payload
```json
{
  "baseline_scores": [0.90, 0.89, 0.91],
  "current_scores": [0.89, 0.90, 0.90],
  "proposed_diff_path": "skills/user/jakebrain/integrations/github-cognitive-skills/proposal.md",
  "eval_passed": true,
  "jev_receipt": "jev_dec_20261119_demo"
}
```

### Output Payload
```json
{
  "baseline_mean": 0.9,
  "current_mean": 0.8967,
  "runtime_drift": -0.0033,
  "drift_alert": false,
  "protected_surface_touched": false,
  "jev_receipt_present": true,
  "self_mod_verdict": "APPROVED_FOR_CARD"
}
```

## Callable Local Execution

```bash
/usr/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py \
  --invoke self-improving-agent \
  --payload '{"baseline_scores":[0.9,0.9],"current_scores":[0.8,0.82],"proposed_diff_path":"app/jake_brain/core.py","eval_passed":true,"jev_receipt":"jev_123"}' \
  --json
```

## Safety & Governance Boundary

- **nmem-immune Defense**: Never evaluates executable code from payloads; inspects only numeric score vectors, path strings, and receipt metadata.
- **Gate-D Inward-Only Boundary**: Even `APPROVED_FOR_CARD` authorizes drafting a reviewable change card only - never auto-commits, auto-deploys, or touches `app/jake_brain/**` or `~/.rig/live/jake-brain`.
- **Jev Before Done**: An empty `jev_receipt` guarantees `BLOCKED_OR_DEFERRED`, enforcing RIG's "classifier unreachable = defer, never self-certify" floor.
