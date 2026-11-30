---
adapter_id: omnimem
repo: richarvey/OmniMem
url: https://github.com/richarvey/OmniMem
cognitive_layer: experience_and_graveyard_memory
mapped_metaskills:
  - meta-02
  - meta-08
  - meta-11
  - meta-14
mapped_stages:
  - memory
  - verify
  - learn
  - observe
jake_owen_role: shared_learning_bus
callable_verb: record-experience
---

# 02. OmniMem Adapter (`richarvey/OmniMem`)

## Architectural Pattern Absorbed

Codifies the experience-scoring, dead-end Graveyard ledger, and procedural skill-compilation loop from `richarvey/OmniMem` into JakeBrain's local SQLite + JSONL state store. Rather than letting agents repeatedly bang into identical failing paths across sessions, every task attempt is fingerprinted, scored for outcome and execution efficiency, and routed to one of three durable buckets: `graveyard`, `episodic_watch`, or `compiled_skill`.

Key local behaviors implemented:
- Deterministic experience scoring combining outcome polarity (`success`, `partial`, `failure`) with retry and latency friction penalties.
- Stable SHA-256 dead-end fingerprinting (`task_signature` + normalized failure reason) persisted in SQLite `graveyard_experiences` to flag repeat failures immediately (`repeat_dead_end_detected`).
- Automatic compilation of high-scoring runs (`>= 0.75`) into concise reusable rule lines and failing runs into explicit `AVOID[fingerprint]` guardrails.

## JakeBrain Integration Map

- **4-Tier Memory Bus**:
  - **Episodic**: Persists individual execution outcome records and friction signals in `graveyard_experiences`.
  - **Procedural**: Promotes high-score verified runs into `SKILL[...]` rules and failures into `AVOID[...]` constraints.
- **MetaSkills (`meta-01`..`meta-18`)**:
  - `meta-02` (Memory Bus & Ingest): Writes experience receipts to SQLite and JSONL.
  - `meta-08` (Self-Improvement & Patch Loop): Feeds compiled rules and dead-end alerts into candidate updates.
  - `meta-11` (Learning & Retros): Powers weekly retros and failure-avoidance ledgers.
  - `meta-14` (Observability & Health): Tracks dead-end recurrence across brain and workforce cycles.
- **95-Step Stages**: Wires into **Memory** (`jb-memory-episode-idempotency`), **Verify** (`jb-verify-judge-done`), **Learn** (`jb-learn-lessons`, `jb-learn-retro`), and **Observe** (`jb-observe-issues`).
- **Council / Roast-Room & Owen Bridge**: Shared learning bus between Jake and Owen. When Owen hits a build or CLI dead end on `rig96gb`, recording the fingerprint here prevents Jake or another subagent from retrying the exact same broken command.

## Input / Output Contract (JSON)

### Input Payload
```json
{
  "task_signature": "sqlite_fts_reindex",
  "outcome": "failure",
  "reason": "locked database under concurrent writer",
  "retries": 2,
  "duration_sec": 42,
  "steps": ["open_db", "reindex"]
}
```

### Output Payload
```json
{
  "fingerprint": "c9f8e7d6b5a43210",
  "experience_score": 0.0,
  "bucket": "graveyard",
  "repeat_dead_end_detected": false,
  "compiled_rule": "AVOID[c9f8e7d6b5a43210]: sqlite_fts_reindex -> blocked by 'locked database under concurrent writer'; switch strategy before retrying.",
  "graveyard_total_entries": 1
}
```

## Callable Local Execution

```bash
/usr/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py \
  --invoke omnimem \
  --payload '{"task_signature":"autark_mark_seq","outcome":"failure","reason":"parsed human status instead of chats.get","retries":1,"duration_sec":15,"steps":["status","mark"]}' \
  --json
```

## Safety & Governance Boundary

- **nmem-immune Defense**: Callers must screen untrusted external error logs through `nmem` before passing raw tool output into `reason` or `steps`, preventing adversarial web text from planting false `AVOID` rules.
- **Gate-D Inward-Only Boundary**: Strictly inward local SQLite/JSONL writes. Compiled `SKILL[...]` rules are draft procedural recommendations and never auto-modify live production code under `app/jake_brain/**` or `~/.rig/live/jake-brain`.
- **Jev & Audit Trail**: Every invocation appends a hashed event record to `adapter_events.jsonl` so Jev verification can trace rule provenance.
