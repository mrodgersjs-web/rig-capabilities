---
adapter_id: reflexio
repo: ReflexioAI/reflexio
url: https://github.com/ReflexioAI/reflexio
cognitive_layer: correction_to_playbook_learning
mapped_metaskills:
  - meta-08
  - meta-11
  - meta-15
mapped_stages:
  - learn
  - govern
  - coach
jake_owen_role: jake_captures_owen_applies
callable_verb: compile-correction-patch
---

# 08. Reflexio Adapter (`ReflexioAI/reflexio`)

## Architectural Pattern Absorbed

Codifies the user-correction capture and automated procedural playbook updater pattern from `ReflexioAI/reflexio`. Whenever Mike issues an explicit correction ("read the JSON finding count from `aside-memory-lint`, never the exit code alone"), JakeBrain compiles that correction into a structured, hash-identified `playbook_patch` with an explicit `replace_behavior`, `enforced_rule`, and `verification_test` rather than letting the fix dissolve into episodic chat history.

Key local behaviors implemented:
- Deterministic patch ID generation (`rfx_<sha12>`) keyed on target skill and correction text to avoid duplicate patches.
- Integrated `nmem-immune` screening plus Jake PAI banned-word check before admitting any procedural override.
- Explicit `requires_jev_gate: true` marking so every generated playbook update flows through Jev verification before modifying a live skill or card.

## JakeBrain Integration Map

- **4-Tier Memory Bus**:
  - **Episodic**: Captures the triggering operator correction and prior failure context.
  - **Procedural**: Emits a structured procedural override candidate targeting a specific JakeBrain skill or runbook.
- **MetaSkills (`meta-01`..`meta-18`)**:
  - `meta-08` (Self-Improvement & Patch Loop): Converts live corrections into draft skill patches.
  - `meta-11` (Learning & Retros): Bridges single-turn fixes into durable doctrine updates.
  - `meta-15` (Governance & Hard Floors): Enforces Jev gating and blocks untrusted prompt text from rewriting playbooks.
- **95-Step Stages**: Wires into **Learn** (`jb-learn-lessons`, `jb-learn-retro`), **Govern** (`jb-govern-banned-words`, `jb-govern-brief-rules`), and **Coach** (`jb-coach-coach-draft`).
- **Council / Roast-Room & Owen Bridge**: Jake captures Mike's explicit corrections in Aside or Telegram and packages the `playbook_patch`; Owen applies approved patches to his local workforce playbooks on `rig96gb` after verification.

## Input / Output Contract (JSON)

### Input Payload
```json
{
  "target_skill": "jb-memory-memory-lint",
  "prior_behavior": "Trusted exit code 0 alone",
  "correction": "Always read the JSON finding count from aside-memory-lint instead of exit code alone.",
  "severity": "high",
  "source_trust": "trusted_operator"
}
```

### Output Payload
```json
{
  "patch_id": "rfx_4d8a12e9b0c3",
  "target_skill": "jb-memory-memory-lint",
  "severity": "high",
  "admitted": true,
  "immune": {
    "verdict": "CLEAN",
    "risk_score": 0.0,
    "safe_for_memory_write": true
  },
  "banned_words_in_text": [],
  "playbook_patch": {
    "rule_type": "procedural_override",
    "replace_behavior": "Trusted exit code 0 alone",
    "enforced_rule": "Always read the JSON finding count from aside-memory-lint instead of exit code alone.",
    "verification_test": "Assert runs of jb-memory-memory-lint satisfy rule rfx_4d8a12e9b0c3 without regression.",
    "requires_jev_gate": true,
    "requires_gate_d": false
  }
}
```

## Callable Local Execution

```bash
/usr/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py \
  --invoke reflexio \
  --payload '{"target_skill":"jb-wire-mcp-status","prior_behavior":"Guessed status from cache","correction":"Always probe live MCP status before reporting brain health.","severity":"high","source_trust":"trusted_operator"}' \
  --json
```

## Safety & Governance Boundary

- **nmem-immune Defense**: Screens correction text before generating an admitted patch; untrusted web or tool outputs attempting to inject fake "operator corrections" are flagged/quarantined (`admitted: false`).
- **Gate-D Inward-Only Boundary**: Produces draft patch specifications only. Never directly edits `app/jake_brain/**`, `~/.rig/live/jake-brain`, or outward communications.
- **No Self-Certification**: Sets `requires_jev_gate: true` on every patch; live skill updates still require independent verification and a Jev PASS receipt.
