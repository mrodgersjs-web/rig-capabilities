---
adapter_id: metagpt
repo: FoundationAgents/MetaGPT
url: https://github.com/FoundationAgents/MetaGPT
cognitive_layer: sop_role_contracts
mapped_metaskills:
  - meta-05
  - meta-07
  - meta-10
  - meta-15
mapped_stages:
  - decide
  - act
  - verify
  - govern
jake_owen_role: ceo_jake_to_engineer_owen_sop
callable_verb: emit-sop-envelope
---

# 22. MetaGPT SOP Role-Contract Adapter (`FoundationAgents/MetaGPT`)

## Architectural Pattern Absorbed

Codifies the Standard Operating Procedure (SOP) role-contract architecture from `FoundationAgents/MetaGPT` ("Code = SOP(Team)") directly for RIG's executive-to-engineering division of labor: **CEO/Jake** defines the deliverable, constraints, and acceptance criteria; **Engineer/Owen** executes inside scoped artifacts; and an **Independent Goldfish Verifier** validates the output through a separate tool path before any done-claim ships.

Key local behaviors implemented:
- Deterministic SOP envelope validation (`metagpt-rig-v1`) requiring a non-empty `deliverable`, non-empty `acceptance_criteria`, and strictly distinct `sender_role` vs `receiver_role` (blocking self-handoffs).
- Automatic attachment of `verifier_role: "Independent_Goldfish_Verifier"` and RIG's mandatory `gate_policy` (`inward_only`, `jev_required`, `gate_d_for_outward`).
- Canonical `envelope_sha256` checksum so the exact SOP contract handed to Owen can be audited against the final proof packet.

## JakeBrain Integration Map

- **4-Tier Memory Bus**:
  - **Procedural**: Primary SOP contract schema standardizing role handoffs across JakeBrain and Owen's Autark workforce.
- **MetaSkills (`meta-01`..`meta-18`)**:
  - `meta-05` (Decision & Change Cards): Encodes executive decisions into unambiguous engineering contracts.
  - `meta-07` (Action & Delegation): Structures board cards and Owen work orders.
  - `meta-10` (Critique & Roast-Room): Enforces independent verifier separation on every deliverable.
  - `meta-15` (Governance & Hard Floors): Embeds inward-only, Jev, and Gate-D invariants into every SOP envelope.
- **95-Step Stages**: Wires into **Decide** (`jb-decide-card-write`), **Act** (`jb-act-mission-add`, `jb-act-board-queue`), **Verify** (`jb-verify-judge-done`, `jb-verify-s1gate`), and **Govern** (`jb-govern-outward-check`).
- **Council / Roast-Room & Owen Bridge**: Formalizes the exact contract boundary between CEO/Jake (Aside/Prime) and Engineer/Owen (Autark on `rig96gb`), eliminating ambiguous handoffs and self-graded work.

## Input / Output Contract (JSON)

### Input Payload
```json
{
  "sop_stage": "build_verification_handoff",
  "sender_role": "CEO_Jake",
  "receiver_role": "Engineer_Owen",
  "deliverable": "22 GitHub cognitive skill adapters wired into JakeBrain",
  "acceptance_criteria": [
    "22 markdown specs >= 1200 bytes",
    "adapter_runner.py --self-test passes 22/22"
  ],
  "artifacts": ["registry.json", "adapter_runner.py", "README.md"]
}
```

### Output Payload
```json
{
  "sop_valid": true,
  "sop_errors": [],
  "envelope_sha256": "1b2c3d4e5f6a7b8c",
  "sop_envelope": {
    "sop_version": "metagpt-rig-v1",
    "sop_stage": "build_verification_handoff",
    "sender_role": "CEO_Jake",
    "receiver_role": "Engineer_Owen",
    "deliverable": "22 GitHub cognitive skill adapters wired into JakeBrain",
    "acceptance_criteria": [
      "22 markdown specs >= 1200 bytes",
      "adapter_runner.py --self-test passes 22/22"
    ],
    "artifacts": ["registry.json", "adapter_runner.py", "README.md"],
    "verifier_role": "Independent_Goldfish_Verifier",
    "gate_policy": {
      "inward_only": true,
      "jev_required": true,
      "gate_d_for_outward": true
    }
  }
}
```

## Callable Local Execution

```bash
/usr/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py \
  --invoke metagpt \
  --payload '{"sop_stage":"spec_to_build","sender_role":"CEO_Jake","receiver_role":"Engineer_Owen","deliverable":"SQLite backup script","acceptance_criteria":["Exit 0 on verify"],"artifacts":["backup.py"]}' \
  --json
```

## Safety & Governance Boundary

- **nmem-immune Defense**: Callers must screen untrusted requirements through `nmem` before assembling an SOP envelope so external text cannot redefine roles or acceptance criteria.
- **Gate-D Inward-Only Boundary**: Produces a local JSON SOP contract only. Never dispatches external messages, pushes commits, or authorizes production deploys.
- **Separation of Duties**: Rejects envelopes where `sender_role == receiver_role` and always binds `Independent_Goldfish_Verifier`, upholding RIG's no-self-certification standard.
