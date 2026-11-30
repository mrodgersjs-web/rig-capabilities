---
adapter_id: cognitive-core-skills
repo: eli-labz/Cognitive-Core-Skills
url: https://github.com/eli-labz/Cognitive-Core-Skills
cognitive_layer: governance_and_skill_contracts
mapped_metaskills:
  - meta-01
  - meta-05
  - meta-12
  - meta-15
mapped_stages:
  - sense
  - decide
  - verify
  - govern
jake_owen_role: shared_contract
callable_verb: validate-skill-card
---

# 01. Cognitive Core Skills Adapter (`eli-labz/Cognitive-Core-Skills`)

## Architectural Pattern Absorbed

Codifies the structured cognitive skill card pattern from `eli-labz/Cognitive-Core-Skills` as a local JakeBrain schema validator and governance gate. Instead of treating skills as free-form prose prompts, every cognitive capability is normalized into an inspectable card carrying explicit `skill_id`, `objective`, `inputs`, `outputs`, `invariants`, `done_test`, and `side_effects`.

Key local behaviors implemented without claiming a live upstream clone:
- Deterministic completeness scoring across required contract fields so malformed skills fail closed before dispatch.
- Automatic outward side-effect detection against RIG's restricted action set (`send_email`, `post_linkedin`, `post_x`, `git_push`, `deploy_prod`, `purchase`, `submit_application`, `dm_external`).
- Banned-copy linting against Jake PAI voice constraints and content hashing (`card_sha256`) for reproducible Jev gate subjects.

## JakeBrain Integration Map

- **4-Tier Memory Bus**:
  - **Procedural**: Primary home. Validates skill cards before registration into `skills/user/jakebrain` or the local SQLite runbook store.
  - **Semantic**: Stores card hashes and contract compliance provenance for downstream audits.
- **MetaSkills (`meta-01`..`meta-18`)**:
  - `meta-01` (Intake & Surface Routing): Rejects underspecified skill cards before routing.
  - `meta-05` (Decision & Change Cards): Enforces `CARD-n` style diff/test/rollback discipline.
  - `meta-12` (Verification & Evidence): Supplies deterministic schema completeness and SHA-256 subject IDs.
  - `meta-15` (Governance & Hard Floors): Flags outward side effects and escalates to Gate-D.
- **95-Step Stages**: Wires into **Sense** (`jb-sense-forage-allowlist`), **Decide** (`jb-decide-card-write`), **Verify** (`jb-verify-s1gate`), and **Govern** (`jb-govern-outward-check`, `jb-govern-banned-words`).
- **Council / Roast-Room & Owen Bridge**: Shared contract across both Jake (CEO/strategist) and Owen (Autark manager on `rig96gb`). Any new skill card exchanged across the Autark bridge must pass this validator before Roast-Room review or Jev gating.

## Input / Output Contract (JSON)

### Input Payload
```json
{
  "skill_card": {
    "skill_id": "jb-audit-skill-card",
    "objective": "Validate a cognitive skill contract before execution",
    "inputs": ["candidate_card"],
    "outputs": ["validation_report"],
    "invariants": ["inward_only", "no_raw_secrets"],
    "done_test": "python3 adapter_runner.py --invoke cognitive-core-skills --payload '...'",
    "side_effects": []
  },
  "source_trust": "local_verified"
}
```

### Output Payload
```json
{
  "valid": true,
  "schema_completeness": 1.0,
  "missing_fields": [],
  "banned_word_hits": [],
  "gate_d_required": false,
  "outward_actions_flagged": [],
  "immune_check": {
    "verdict": "CLEAN",
    "risk_score": 0.0,
    "safe_for_memory_write": true
  },
  "card_sha256": "a1b2c3d4e5f60718",
  "recommended_gate_action": "ALLOW_INWARD"
}
```

## Callable Local Execution

```bash
/usr/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py \
  --invoke cognitive-core-skills \
  --payload '{"skill_card":{"skill_id":"jb-demo","objective":"Check schema","inputs":["q"],"outputs":["a"],"invariants":["inward_only"],"done_test":"exit 0","side_effects":[]}}' \
  --json
```

## Safety & Governance Boundary

- **nmem-immune Defense**: Serializes the entire candidate skill card and screens it for instruction overrides, fake `<system_message>` tags, raw API keys/tokens, and Gate-D bypass phrases before approving admission.
- **Gate-D Inward-Only Boundary**: Any card listing an outward side effect automatically returns `gate_d_required: true` and `recommended_gate_action: "HOLD_FOR_REVIEW"`. No external action is ever executed by this adapter.
- **Jev & Secrets Compliance**: Emits a stable `card_sha256` subject for hosted Jev gating; never prints raw credentials (keychain names only).
