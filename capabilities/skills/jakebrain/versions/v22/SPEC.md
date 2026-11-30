# JakeBrain v22 — Hyper-Memory & Temporal Knowledge Graph Engine

**Version:** `v22`  
**Title:** Hyper-Memory & Temporal Knowledge Graph Engine  
**Layers:** `v22.L01` .. `v22.L10` (10 executable layers)  
**Runtime Contract:** Python 3.9+ standard library (`from __future__ import annotations`), deterministic execution, full provenance preservation, zero silent deletion.

## Architectural Overview

JakeBrain v22 implements a bi-temporal, immune-screened, federated memory substrate built on top of `JakeBrainState`. Every fact carries both validity (`valid_from`, `valid_to`) and observation (`observed_at`) timelines, contradictions are superseded with explicit graph edges instead of overwritten, dead-end approaches are blocked by deterministic SHA-256 fingerprints, untrusted inputs are screened before ingestion, and batches of memory writes are sealed with verifiable SHA-256 Merkle receipts.

## Layer Specifications (`v22.L01` .. `v22.L10`)

### `v22.L01` — `bi_temporal_entity_versioning`
Tracks semantic entities along two orthogonal time axes: validity (`valid_from`, `valid_to`) and observation (`observed_at`). Supports point-in-time queries (`as_of_valid`, `as_of_observed`) and integrates with `JakeBrainState` (`upsert_semantic_entity` / `upsert_entity`) when a state handle is supplied.

### `v22.L02` — `hybrid_outcome_ranker`
Ranks retrieved memory candidates using the composite formula `0.45 * bm25_norm + 0.30 * recency_decay + 0.25 * outcome_weight` with exponential half-life decay (`0.5 ** (age_days / half_life_days)`), deterministic tie-breaking, and per-signal breakdown.

### `v22.L03` — `causal_graph_impact_traversal`
Executes cycle-safe BFS/DFS over causal and dependency entity edges, returning multi-hop blast radius grouped by hop depth, simple dependency chains, cumulative path weights, and explicit cycle detection warnings.

### `v22.L04` — `graveyard_fingerprint_blocker`
Normalizes proposed approaches into deterministic SHA-256 fingerprints (`gy-<16hex>`) and blocks proposals matching recorded dead-ends in either payload history or `JakeBrainState.list_graveyard()`, optionally recording new failures.

### `v22.L05` — `temporal_contradiction_resolver`
Detects conflicting attribute claims on an entity `(entity_type, name)`, superseding older active claims by closing `valid_to` and linking provenance (`supersedes` edge) rather than silently deleting history, while guarding against out-of-order stale overwrites.

### `v22.L06` — `coala_memory_promoter`
Promotes Working Memory items to Episodic traces and Episodic traces to Semantic facts using deterministic salience, recurrence, and outcome-score thresholds, syncing promotions into `JakeBrainState` when provided.

### `v22.L07` — `nmem_immune_poison_screen`
Screens untrusted memory payloads for prompt-injection, role-override, secret-exfiltration, instruction-smuggling, and authority-spoofing patterns (including zero-width and obfuscated variants), returning `ALLOW`, `QUARANTINE`, or `BLOCK` with matched signatures.

### `v22.L08` — `federated_memory_merger`
Merges and deduplicates records across 5 federated memory stores (`rig_memory_os`, `sqlite_wal`, `gbrain`, `recall`, `hindsight`), preserving all provenance sources, canonical content SHA-256 hashes, source priority ordering, and conflict flags.

### `v22.L09` — `progressive_disclosure_compactor`
Enforces strict `bytes / 4` token budgets and computes headroom against the 3,000-token L1 cap, preserving `pinned` invariants and evicting lowest-salience unpinned payloads into compact disclosure stubs.

### `v22.L10` — `merkle_memory_receipt`
Constructs a deterministic binary SHA-256 Merkle tree over a batch of memory records, emitting the `merkle_root`, per-record inclusion proofs, and a verifiable write-receipt (plus proof verification mode).
