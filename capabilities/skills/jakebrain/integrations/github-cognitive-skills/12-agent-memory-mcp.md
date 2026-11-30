---
adapter_id: agent-memory-mcp
repo: ipiton/agent-memory-mcp
url: https://github.com/ipiton/agent-memory-mcp
cognitive_layer: fts5_runbook_and_adr_recall
mapped_metaskills:
  - meta-02
  - meta-13
  - meta-18
mapped_stages:
  - memory
  - wire
  - build_checks
jake_owen_role: shared_local_sqlite_store
callable_verb: query-runbook-fts
---

# 12. Agent Memory MCP Adapter (`ipiton/agent-memory-mcp`)

## Architectural Pattern Absorbed

Codifies the SQLite FTS5 + tag-weighted hybrid local runbook and Architectural Decision Record (ADR) recall pattern from `ipiton/agent-memory-mcp`. Built entirely on Python's bundled `sqlite3` with FTS5 virtual tables (`runbook_fts` paired with `runbook_docs`), it gives JakeBrain sub-millisecond full-text BM25 search over operational runbooks, ADRs, and verified troubleshooting guides without requiring external vector servers or network round-trips.

Key local behaviors implemented:
- Synchronized upsert into both relational metadata (`runbook_docs`) and full-text index (`runbook_fts`) keyed by `doc_id`.
- BM25 ranking combined with tag filtering and explicit `tag_bonus` scoring for high-precision runbook recall.
- Automatic `nmem-immune` screening on document titles and bodies prior to indexing.

## JakeBrain Integration Map

- **4-Tier Memory Bus**:
  - **Semantic & Procedural**: Stores durable ADRs (semantic architecture rationale) alongside operational runbooks (procedural fix steps).
- **MetaSkills (`meta-01`..`meta-18`)**:
  - `meta-02` (Memory Bus & Ingest): Provides zero-dependency FTS5 recall over local knowledge.
  - `meta-13` (Wiring & Bridges): Mirrors MCP-style local store contracts directly over CLI JSON.
  - `meta-18` (Build Checks & Preflight): Supplies ADR and preflight runbooks during build verification.
- **95-Step Stages**: Wires into **Memory** (`jb-memory-recall-query`), **Wire** (`jb-wire-mcp-source`, `jb-wire-owners`), and **Build Checks** (`jb-build-deploy-preflight`).
- **Council / Roast-Room & Owen Bridge**: Shared local SQLite runbook store pattern usable identically on `rig128gb` (Jake) and `rig96gb` (Owen), giving engineers instant recall of why a past architectural choice was made before changing it.

## Input / Output Contract (JSON)

### Input Payload
```json
{
  "documents": [
    {
      "doc_id": "adr-005",
      "title": "ADR-005 SQLite FTS5 Local Runbook Store",
      "doc_type": "adr",
      "tags": ["sqlite", "fts5", "jakebrain"],
      "body": "Use stdlib sqlite3 with FTS5 for zero-dependency local runbook recall."
    }
  ],
  "query": "sqlite fts5 runbook",
  "tags": ["jakebrain"],
  "limit": 3
}
```

### Output Payload
```json
{
  "upserted": 1,
  "query": "sqlite fts5 runbook",
  "results": [
    {
      "doc_id": "adr-005",
      "title": "ADR-005 SQLite FTS5 Local Runbook Store",
      "doc_type": "adr",
      "tags": ["fts5", "jakebrain", "sqlite"],
      "bm25_raw": -0.0001,
      "tag_bonus": 0.2,
      "excerpt": "Use stdlib sqlite3 with FTS5 for zero-dependency local runbook recall."
    }
  ]
}
```

## Callable Local Execution

```bash
/usr/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py \
  --invoke agent-memory-mcp \
  --payload '{"documents":[{"doc_id":"rb-01","title":"Autark Bridge Mark Max","doc_type":"runbook","tags":["owen","bridge"],"body":"Use chats.get lastSeq via jake-owen mark --max instead of parsing human status output."}],"query":"autark mark max","tags":["owen"],"limit":3}' \
  --json
```

## Safety & Governance Boundary

- **nmem-immune Defense**: Screens `title` and `body` before writing to `runbook_docs` / `runbook_fts`; injected instructions or raw credentials are never indexed.
- **Gate-D Inward-Only Boundary**: Operates exclusively on local SQLite files inside the configured `--state-dir`. Does not open network sockets or call remote services.
- **Query Hygiene**: Tokenizes search terms via strict `[a-z0-9_]+` extraction before constructing FTS5 `MATCH` queries, eliminating SQL/FTS syntax injection.
