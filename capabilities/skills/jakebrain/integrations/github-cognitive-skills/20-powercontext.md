---
adapter_id: powercontext
repo: oceanbase/powercontext
url: https://github.com/oceanbase/powercontext
cognitive_layer: structured_context_handoff
mapped_metaskills:
  - meta-03
  - meta-07
  - meta-13
mapped_stages:
  - memory
  - act
  - wire
jake_owen_role: jake_owen_handoff_packet
callable_verb: build-handoff-packet
---

# 20. PowerContext Handoff Packet Adapter (`oceanbase/powercontext`)

## Architectural Pattern Absorbed

Codifies the structured cross-session and cross-agent context handoff packet pattern from `oceanbase/powercontext`. Informal chat handoffs drop artifact paths, blur verified facts with open questions, and omit safety boundaries. This adapter packs `from_agent`, `to_agent`, `objective`, bounded `verified_facts`, `open_questions`, `artifacts`, and explicit inward/Gate-D boundaries into a checksummed `powercontext-v1` JSON envelope with deterministic token budgeting.

Key local behaviors implemented:
- Deterministic `packet_sha256` checksum over the canonical JSON packet for lossless verification across session boundaries.
- Explicit token estimation (`ceil(bytes / 4)`) compared against `max_tokens` (`within_budget`) so handoffs stay lean for Autark bridge drains and subagent prompts.
- Built-in `nmem-immune` check (`immune_clean`) across objective and facts so poisoned context cannot ride inside a handoff packet.

## JakeBrain Integration Map

- **4-Tier Memory Bus**:
  - **Working**: Serializes current working state cleanly for transfer to a fresh agent or resumed session.
  - **Episodic**: Anchors handoff checksums in `adapter_events.jsonl` for post-mortem traceability.
- **MetaSkills (`meta-01`..`meta-18`)**:
  - `meta-03` (Context Packaging & Continuity): Standard packet schema for compaction recovery and cross-session transfer.
  - `meta-07` (Action & Delegation): Packages briefs for subagents, coding agents, and board cards.
  - `meta-13` (Wiring & Bridges): Canonical payload format for Jake <-> Owen communication over `~/.rig/bin/jake-owen`.
- **95-Step Stages**: Wires into **Memory** (`jb-memory-aside-memory-read`), **Act** (`jb-act-caller-client`, `jb-act-board-queue`), and **Wire** (`jb-wire-bridge-plan`).
- **Council / Roast-Room & Owen Bridge**: Primary structured envelope exchanged between Jake (Aside/Prime) and Owen (Autark on `rig96gb`), ensuring Owen always receives exact verified facts, file paths, and hard boundaries.

## Input / Output Contract (JSON)

### Input Payload
```json
{
  "from_agent": "jake",
  "to_agent": "owen",
  "objective": "Run Phase 5 local cognitive adapter verification",
  "verified_facts": ["All 22 adapters use Python stdlib only", "State uses SQLite plus JSONL"],
  "open_questions": ["Should rig96gb mirror the SQLite store nightly?"],
  "artifacts": ["adapter_runner.py", "registry.json"],
  "max_tokens": 800
}
```

### Output Payload
```json
{
  "packet_sha256": "5c4d3e2f1a0b9c8d",
  "estimated_tokens": 96,
  "within_budget": true,
  "immune_clean": true,
  "handoff_packet": {
    "protocol": "powercontext-v1",
    "issued_at": "2026-11-19T17:40:00Z",
    "from_agent": "jake",
    "to_agent": "owen",
    "objective": "Run Phase 5 local cognitive adapter verification",
    "verified_facts": ["All 22 adapters use Python stdlib only", "State uses SQLite plus JSONL"],
    "open_questions": ["Should rig96gb mirror the SQLite store nightly?"],
    "artifacts": ["adapter_runner.py", "registry.json"],
    "boundaries": {
      "inward_only": true,
      "gate_d_required_for_outward": true
    }
  }
}
```

## Callable Local Execution

```bash
/usr/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py \
  --invoke powercontext \
  --payload '{"from_agent":"jake","to_agent":"owen","objective":"Verify build slice","verified_facts":["Tests green"],"open_questions":[],"artifacts":["registry.json"],"max_tokens":400}' \
  --json
```

## Safety & Governance Boundary

- **nmem-immune Defense**: Runs `screen_nmem_immune` over `objective` and `verified_facts`; callers must halt handoff if `immune_clean` is `false`.
- **Gate-D Inward-Only Boundary**: Hardcodes `boundaries: {"inward_only": true, "gate_d_required_for_outward": true}` inside every emitted packet and never transmits packets over network channels itself.
- **No Unbounded Bloat**: Caps fact and artifact arrays (`<= 20` items) and reports `within_budget` explicitly.
