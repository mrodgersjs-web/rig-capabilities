---
adapter_id: cognee
repo: topoteretes/cognee
url: https://github.com/topoteretes/cognee
cognitive_layer: hybrid_semantic_graph
mapped_metaskills:
  - meta-02
  - meta-04
  - meta-16
mapped_stages:
  - memory
  - think
  - content
jake_owen_role: jake_primary_owen_query
callable_verb: upsert-and-traverse-graph
---

# 04. Cognee Adapter (`topoteretes/cognee`)

## Architectural Pattern Absorbed

Codifies the hybrid vector + knowledge graph semantic memory pipeline from `topoteretes/cognee` using zero-dependency Python stdlib structures persisted in SQLite (`kg_edges`). Rather than relying solely on flat text chunks, JakeBrain stores typed `(src, rel, dst, evidence, weight)` triples and serves both multi-hop BFS graph traversal and lexical vector cosine similarity in one deterministic call.

Key local behaviors implemented:
- Idempotent triple upsert keyed by SHA-256 of `(src, rel, dst)` with evidence strings and edge weights.
- Bounded multi-hop graph traversal (`max_hops` clamped to 1..3) to uncover indirect entity dependencies across hosts, skills, routines, and bots.
- Concurrent lexical bag-of-tokens cosine ranking (`vector_hybrid_hits`) so semantic queries match even when exact entity names differ from graph node labels.

## JakeBrain Integration Map

- **4-Tier Memory Bus**:
  - **Semantic**: Primary relational entity graph layer sitting beside RIG Memory OS knowledge records and SQLite canonical facts.
- **MetaSkills (`meta-01`..`meta-18`)**:
  - `meta-02` (Memory Bus & Ingest): Maintains entity-relation edges with provenance evidence.
  - `meta-04` (Reasoning & Synthesis): Supplies multi-hop structural context before planning or council analysis.
  - `meta-16` (Content & Research Ingest): Extracts structured entity links from verified research digests.
- **95-Step Stages**: Wires into **Memory** (`jb-memory-recall-query`), **Think** (`jb-think-brain-ask`, `jb-think-salience`), and **Content Ingest** (`jb-content-consensus`).
- **Council / Roast-Room & Owen Bridge**: Gives Jake's Council and Roast-Room a dependency graph of which agent, host, or routine owns which asset; Owen queries read-only subgraphs to verify host topology (such as `Owen -> RUNS_ON -> rig96gb`).

## Input / Output Contract (JSON)

### Input Payload
```json
{
  "triples": [
    {
      "src": "JakeBrain",
      "rel": "COORDINATES_WITH",
      "dst": "Owen",
      "evidence": "Autark bridge RPC on local port",
      "weight": 0.95
    }
  ],
  "query_entity": "JakeBrain",
  "query_text": "Owen bridge RPC",
  "max_hops": 2
}
```

### Output Payload
```json
{
  "triples_upserted": 1,
  "query_entity": "JakeBrain",
  "graph_paths": [
    {
      "hop": 1,
      "src": "JakeBrain",
      "rel": "COORDINATES_WITH",
      "dst": "Owen",
      "weight": 0.95
    }
  ],
  "vector_hybrid_hits": [
    {
      "src": "JakeBrain",
      "rel": "COORDINATES_WITH",
      "dst": "Owen",
      "cosine": 0.612,
      "evidence": "Autark bridge RPC on local port"
    }
  ]
}
```

## Callable Local Execution

```bash
/usr/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py \
  --invoke cognee \
  --payload '{"triples":[{"src":"JakeBrain","rel":"USES","dst":"SQLiteFTS5","evidence":"Phase 5 local state","weight":1.0}],"query_entity":"JakeBrain","query_text":"SQLite local state","max_hops":2}' \
  --json
```

## Safety & Governance Boundary

- **nmem-immune Defense**: Every triple (`src`, `rel`, `dst`, `evidence`) is screened via `screen_nmem_immune` before upsert; poisoned web triples attempting to inject policy overrides or secrets are silently rejected from graph writes.
- **Gate-D Inward-Only Boundary**: Operates strictly on local SQLite state. Graph facts never supersede dated operator rulings in `AGENTS.md` or verified live checks.
- **Honesty Floor**: Cosine scores reflect deterministic local token-vector overlap, not a live external embedding API or remote graph DB.
