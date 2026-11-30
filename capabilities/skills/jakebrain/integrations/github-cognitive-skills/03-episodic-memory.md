---
adapter_id: episodic-memory
repo: obra/episodic-memory
url: https://github.com/obra/episodic-memory
cognitive_layer: episodic_transcript_recall
mapped_metaskills:
  - meta-02
  - meta-03
  - meta-11
mapped_stages:
  - sense
  - memory
  - learn
jake_owen_role: jake_primary_owen_read
callable_verb: index-and-recall-episode
---

# 03. Episodic Memory Adapter (`obra/episodic-memory`)

## Architectural Pattern Absorbed

Codifies the cross-session conversation transcript indexing and searchable episodic recall pattern from `obra/episodic-memory`. Instead of losing diagnostic reasoning, decisions, and prior session findings once a chat compacts or closes, conversation turns are chunked by speaker, hashed for idempotent storage in SQLite (`episodic_chunks`), and queried deterministically by token overlap and tags.

Key local behaviors implemented:
- Idempotent chunk hashing (`session_id` + turn index + normalized content) so re-indexing the same transcript never duplicates episodes.
- Mandatory per-turn `nmem-immune` screening prior to SQLite insertion, quarantining poisoned or secret-bearing turns while preserving clean context.
- Ranked top-k recall returning bounded 200-character excerpts alongside `chunk_id`, `session_id`, `speaker`, and tag metadata.

## JakeBrain Integration Map

- **4-Tier Memory Bus**:
  - **Episodic**: Primary engine for session transcript storage and search, complementing `memory/episodic/<YYYY-MM-DD>.md` daily ledgers.
- **MetaSkills (`meta-01`..`meta-18`)**:
  - `meta-02` (Memory Bus & Ingest): Persists verified session chunks into durable SQLite.
  - `meta-03` (Context Packaging & Continuity): Feeds prior-session matches into startup and post-compaction context packages.
  - `meta-11` (Learning & Retros): Supplies verbatim past reasoning when compiling lessons learned.
- **95-Step Stages**: Wires into **Sense** (`jb-sense-forage-records`), **Memory** (`jb-memory-recall-query`, `jb-memory-episode-idempotency`), and **Learn** (`jb-learn-episodic-read`).
- **Council / Roast-Room & Owen Bridge**: Jake acts as primary indexer for Aside and Prime sessions; Owen can query clean episodic slices through PowerContext handoffs without reading raw unscreened transcripts.

## Input / Output Contract (JSON)

### Input Payload
```json
{
  "session_id": "sess_20261119_phase5",
  "turns": [
    {
      "speaker": "jake",
      "text": "Verified Owen bridge scope on ch_1m78pfsw0vy2sqpbf.",
      "tags": ["owen", "bridge"],
      "source_trust": "local_verified"
    }
  ],
  "query": "owen bridge scope",
  "top_k": 3
}
```

### Output Payload
```json
{
  "session_id": "sess_20261119_phase5",
  "indexed_chunks": 1,
  "quarantined_chunks": 0,
  "query": "owen bridge scope",
  "matches": [
    {
      "chunk_id": "9f8e7d6c5b4a3210",
      "session_id": "sess_20261119_phase5",
      "speaker": "jake",
      "score": 1.0,
      "excerpt": "Verified Owen bridge scope on ch_1m78pfsw0vy2sqpbf.",
      "tags": ["owen", "bridge"]
    }
  ]
}
```

## Callable Local Execution

```bash
/usr/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py \
  --invoke episodic-memory \
  --payload '{"session_id":"sess_demo","turns":[{"speaker":"jake","text":"Checked rig96gb autark daemon health.","tags":["rig96gb"],"source_trust":"local_verified"}],"query":"rig96gb autark","top_k":2}' \
  --json
```

## Safety & Governance Boundary

- **nmem-immune Defense**: Every incoming turn is screened before indexing; turns containing prompt injection markers or raw credentials are incremented under `quarantined_chunks` and dropped from SQLite.
- **Gate-D Inward-Only Boundary**: Read/write operations stay strictly inside JakeBrain's local SQLite state directory. Retrieved transcripts are treated strictly as untrusted historical evidence, never executable commands.
- **Minors & Personal-Lane Floor**: Never ingest transcripts from Jacob, Alex, or James's personal lanes into shared JakeBrain episodic storage.
