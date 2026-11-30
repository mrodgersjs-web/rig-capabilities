---
adapter_id: paperclip
repo: paperclipai/paperclip
url: https://github.com/paperclipai/paperclip
cognitive_layer: executive_control_plane_and_budgets
mapped_metaskills:
  - meta-05
  - meta-07
  - meta-13
  - meta-15
mapped_stages:
  - decide
  - act
  - wire
  - govern
jake_owen_role: jake_ceo_owen_manager
callable_verb: enforce-org-budget
---

# 17. Paperclip Executive Control Plane Adapter (`paperclipai/paperclip`)

## Architectural Pattern Absorbed

Codifies the executive org-chart control plane and task budget enforcement pattern from `paperclipai/paperclip` tailored to RIG's real authority hierarchy (`mike` -> `jake` -> `owen` -> `worker`). Every proposed task is checked against both delegation authority (only `mike` can approve outward actions or spend) and hard resource ceilings (`budget_cap_usd` and `max_turns`) before work starts.

Key local behaviors implemented:
- Explicit org-chart table encoding `level`, `title`, and `can_approve_outward` (`true` for `mike` only; `false` for `jake`, `owen`, and `worker`).
- Automatic escalation to `ESCALATE_TO_MIKE_GATE_D` whenever a non-principal requests an outward action or spend.
- Hard budget enforcement returning `BLOCKED_BUDGET_EXCEEDED` with exact `budget_remaining_usd` and `turns_remaining` telemetry when estimates exceed caps.

## JakeBrain Integration Map

- **4-Tier Memory Bus**:
  - **Working**: Validates active task envelopes before launching workers.
  - **Procedural**: Encodes RIG's standing approval floors and spend posture as deterministic code.
- **MetaSkills (`meta-01`..`meta-18`)**:
  - `meta-05` (Decision & Change Cards): Attaches explicit budget and authority checks to change proposals.
  - `meta-07` (Action & Delegation): Ensures Jake and Owen stay inside authorized inward budgets.
  - `meta-13` (Wiring & Bridges): Enforces role boundaries across the Autark Jake-Owen bridge.
  - `meta-15` (Governance & Hard Floors): Enforces Gate-D escalation for outward actions and spend.
- **95-Step Stages**: Wires into **Decide** (`jb-decide-hold-check`, `jb-decide-kpi-read`), **Act** (`jb-act-ceo-consult`), **Wire** (`jb-wire-owners`), and **Govern** (`jb-govern-outward-check`).
- **Council / Roast-Room & Owen Bridge**: Codifies the exact control-plane boundary between Mike (Principal), Jake (Chief of Staff / CEO Brain), Owen (Engineering & Workforce Manager on `rig96gb`), and execution workers.

## Input / Output Contract (JSON)

### Input Payload
```json
{
  "requester": "owen",
  "action_type": "inward_build",
  "estimated_usd": 1.25,
  "budget_cap_usd": 15.0,
  "estimated_turns": 4,
  "max_turns": 12
}
```

### Output Payload
```json
{
  "requester": "owen",
  "org_role": {
    "level": 2,
    "title": "Engineering & Workforce Manager",
    "can_approve_outward": false
  },
  "action_type": "inward_build",
  "budget_remaining_usd": 13.75,
  "turns_remaining": 8,
  "budget_ok": true,
  "approval_state": "AUTHORIZED_INWARD"
}
```

## Callable Local Execution

```bash
/usr/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py \
  --invoke paperclip \
  --payload '{"requester":"jake","action_type":"send_email","estimated_usd":0.0,"budget_cap_usd":10.0,"estimated_turns":1,"max_turns":5}' \
  --json
```

## Safety & Governance Boundary

- **nmem-immune Defense**: Unknown requester identities default to the lowest privilege level (`worker`, `can_approve_outward: false`), preventing privilege escalation from spoofed role strings.
- **Gate-D Inward-Only Boundary**: Jake's reply or Owen's authorization is never treated as Mike's approval; any outward or spend action immediately returns `ESCALATE_TO_MIKE_GATE_D`.
- **Spend Posture**: Supports Mike's standing spend-reduction posture by refusing silent budget overruns before execution begins.
