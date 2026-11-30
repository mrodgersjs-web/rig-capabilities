---
adapter_id: agentic-memory
repo: ALucek/agentic-memory
url: https://github.com/ALucek/agentic-memory
cognitive_layer: coala_memory_router
mapped_metaskills:
  - meta-02
  - meta-04
  - meta-06
mapped_stages:
  - memory
  - think
  - decide
jake_owen_role: shared_memory_bus_router
callable_verb: route-coala-memory
---

# 07. Agentic Memory CoALA Router Adapter (`ALucek/agentic-memory`)

## Architectural Pattern Absorbed

Codifies the Cognitive Architectures for Language Agents (CoALA) 4-tier memory router pattern from `ALucek/agentic-memory`. Incoming agent queries and intents are classified deterministically across **Working**, **Episodic**, **Semantic**, and **Procedural** memory stores, returning an ordered retrieval plan so JakeBrain queries the right local store first instead of scanning everything blindly.

Key local behaviors implemented:
- Deterministic signal scoring over query and intent tokens for all four CoALA tiers (`working`, `episodic`, `semantic`, `procedural`).
- Primary plus optional secondary tier selection (`>= 0.55`) mapped directly to JakeBrain's concrete backing stores (`session_scratch_ring`, `memory/episodic + sqlite.episodic_chunks`, `RIG Memory OS + sqlite.semantic_facts + kg_edges`, `skills/user/jakebrain + sqlite.runbook_fts`).
- Zero-LLM-cost sub-millisecond routing suitable for pre-flight lookup before invoking heavier reasoning steps.

## JakeBrain Integration Map

- **4-Tier Memory Bus**:
  - **Working / Episodic / Semantic / Procedural**: Acts as the canonical traffic controller across all four Memory Bus tiers.
- **MetaSkills (`meta-01`..`meta-18`)**:
  - `meta-02` (Memory Bus & Ingest): Directs read and write calls to the right persistence store.
  - `meta-04` (Reasoning & Synthesis): Supplies ordered retrieval plans before answering multi-source questions.
  - `meta-06` (Planning & Execution Design): Distinguishes factual lookup from procedural runbook execution.
- **95-Step Stages**: Wires into **Memory** (`jb-memory-recall-query`, `jb-memory-aside-memory-read`), **Think** (`jb-think-brain-ask`), and **Decide** (`jb-decide-jev-route`).
- **Council / Roast-Room & Owen Bridge**: Shared router for both Jake and Owen so both agents follow the same RIG recall hierarchy (`MEMORY-SYSTEM.md`) instead of diverging into ad-hoc file scans.

## Input / Output Contract (JSON)

### Input Payload
```json
{
  "query": "How do we run the runbook procedure to gate a new skill?",
  "intent": "lookup_procedure"
}
```

### Output Payload
```json
{
  "query": "How do we run the runbook procedure to gate a new skill?",
  "primary_coala_tier": "procedural",
  "secondary_tiers": [],
  "tier_scores": {
    "working": 0.2,
    "episodic": 0.2,
    "semantic": 0.2,
    "procedural": 1.6
  },
  "retrieval_plan": [
    {
      "order": 1,
      "tier": "procedural",
      "target_store": "skills/user/jakebrain + sqlite.runbook_fts"
    }
  ]
}
```

## Callable Local Execution

```bash
/usr/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py \
  --invoke agentic-memory \
  --payload '{"query":"What happened in yesterday session incident on rig96gb?","intent":"diagnose"}' \
  --json
```

## Safety & Governance Boundary

- **nmem-immune Defense**: Routing operates strictly on token classification without writing untrusted query text to durable stores; any downstream store write must pass `nmem`.
- **Gate-D Inward-Only Boundary**: Read-only classification and retrieval planning; never dispatches external API calls or outward messages.
- **Jev Alignment**: For high-stakes capability routing decisions, pair this local CoALA hint with hosted `jev_route` so typed decisions carry a logged Jev decision ID.
