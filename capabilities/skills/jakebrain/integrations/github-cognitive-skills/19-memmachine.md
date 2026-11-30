---
adapter_id: memmachine
repo: MemMachine/MemMachine
url: https://github.com/MemMachine/MemMachine
cognitive_layer: working_to_profile_bridge
mapped_metaskills:
  - meta-02
  - meta-03
  - meta-13
mapped_stages:
  - memory
  - wire
  - coach
jake_owen_role: shared_profile_promoter
callable_verb: promote-working-buffer
---

# 19. MemMachine Working-to-Profile Bridge Adapter (`MemMachine/MemMachine`)

## Architectural Pattern Absorbed

Codifies the short-term working buffer to durable SQL profile and entity graph promotion bridge from `MemMachine/MemMachine`. During live sessions, agents observe both transient scratch notes and stable attributes (like system capabilities, validated counts, or durable user preferences). This adapter thresholds incoming `working_buffer` attributes by `min_confidence`: high-confidence clean items are promoted atomically into both SQLite `profile_records` and the `kg_edges` graph, while low-confidence items remain in the ephemeral working buffer without polluting long-term profiles.

Key local behaviors implemented:
- Confidence-gated promotion (`conf >= min_confidence`) from short-term working items into dual SQL (`profile_records`) + Graph (`kg_edges`) persistence.
- Integrated `nmem-immune` screening on every `(entity_id, key, value)` triple so untrusted scratchpad text cannot poison long-term profiles.
- Immediate read-back of the entity's consolidated `durable_profile` dictionary after commit for verifiable proof.

## JakeBrain Integration Map

- **4-Tier Memory Bus**:
  - **Working**: Consumes ephemeral session attributes and keeps low-confidence items isolated there.
  - **Semantic**: Promotes verified high-confidence attributes into SQLite `profile_records` and `kg_edges`.
- **MetaSkills (`meta-01`..`meta-18`)**:
  - `meta-02` (Memory Bus & Ingest): Automates clean promotion from Working to Semantic memory.
  - `meta-03` (Context Packaging & Continuity): Supplies compact entity profiles for startup briefs.
  - `meta-13` (Wiring & Bridges): Keeps entity profile views consistent between SQL tables and the Cognee graph.
- **95-Step Stages**: Wires into **Memory** (`jb-memory-ingest-contract`, `jb-memory-aside-memory-read`), **Wire** (`jb-wire-bridge-plan`), and **Coach** (`jb-coach-coach-read`).
- **Council / Roast-Room & Owen Bridge**: Shared promoter ensuring durable project/system attributes learned during Owen's execution or Jake's planning graduate cleanly into structured profiles without bloated prose.

## Input / Output Contract (JSON)

### Input Payload
```json
{
  "entity_id": "jakebrain_v20",
  "min_confidence": 0.75,
  "working_buffer": [
    {"key": "adapter_count", "value": "22", "confidence": 0.98},
    {"key": "tentative_note", "value": "recheck later", "confidence": 0.40}
  ]
}
```

### Output Payload
```json
{
  "entity_id": "jakebrain_v20",
  "promoted_count": 1,
  "retained_in_working_buffer": 1,
  "quarantined_count": 0,
  "durable_profile": {
    "adapter_count": "22"
  }
}
```

## Callable Local Execution

```bash
/usr/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py \
  --invoke memmachine \
  --payload '{"entity_id":"rig96gb","min_confidence":0.8,"working_buffer":[{"key":"role","value":"owen_host","confidence":0.95},{"key":"guess","value":"maybe_idle","confidence":0.3}]}' \
  --json
```

## Safety & Governance Boundary

- **nmem-immune Defense**: Screens every working-buffer key/value pair before SQL or graph writes; flagged items increment `quarantined_count` and are dropped.
- **Gate-D Inward-Only Boundary**: Writes strictly to local SQLite state; never modifies `memory/USER.md`, `memory/MEMORY.md`, or minors/James personal profiles.
- **Confidence Discipline**: Unverified guesses below `min_confidence` are explicitly returned under `retained_in_working_buffer` and never prematurely promoted.
