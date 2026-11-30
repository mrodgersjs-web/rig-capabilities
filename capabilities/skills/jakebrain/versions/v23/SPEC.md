# JakeBrain v23 — Adversarial Council & Roast Room Swarm Intelligence

**Version:** `v23`  
**Title:** Adversarial Council & Roast Room Swarm Intelligence  
**Layers:** `v23.L01` .. `v23.L10` (10 executable layers)  
**Runtime Contract:** Python 3.9+ standard library (`from __future__ import annotations`), zero-anchoring isolation, doc-ID-backed seats only, unweighted honest tallies, and `render-room.mjs`-validated Roast Room output.

## Architectural Overview

JakeBrain v23 enforces disciplined multi-perspective deliberation across the 18 Council of High Intelligence seats and 7 Roast Room advisor lenses. It prevents common swarm failure modes—vague umbrella options, seat personas without backing document hashes, Round-1 peer anchoring, invented probability metrics, silent consensus groupthink, hidden vote weighting, and multi-option "menu" outputs.

## Layer Specifications (`v23.L01` .. `v23.L10`)

### `v23.L01` — `falsifiable_decision_framer`
Validates decision question, time horizon, observable outcome metric, and mutual distinctness of options `A..D`, rejecting overlapping or umbrella choices (`do both`, `combine A and B`, high Jaccard token similarity).

### `v23.L02` — `dynamic_25_seat_selector`
Discovers real backing documents from `/Users/rig128gb/.claude/agents/council-*.md` (18 seats) and `/Users/rig128gb/.aside/u/0/skill-library/roast-room/references/brains/*.md` (7 seats), verifies readable files and SHA-256 `doc_sha256` digests ("no doc ID = no seat"), and selects the optimal panel by domain (`strategy`, `architecture`, `offer`, `risk`, `hybrid`, `roast`).

### `v23.L03` — `frozen_brief_sealer`
Compiles and seals an immutable zero-anchoring brief packet (`brief_sha256`) and generates isolated Round-1 prompts that omit peer identity/opinion hints.

### `v23.L04` — `round1_vote_validator`
Validates Round-1 seat votes: unique seats, legal option keys, finite `0..10` scores, non-empty rationale, explicit unknown, and failure/kill case; rejects fabricated or ungrounded metric claims (`invented_metrics_rejected`).

### `v23.L05` — `max_disagreement_rebuttal_router`
Computes pairwise Euclidean/L1 score distances across Round-1 seats, routes maximum-disagreement opponents into Round-2 rebuttal pairs, and forces a 2-seat steelman challenge whenever Round-1 is unanimous.

### `v23.L06` — `bayesian_conviction_tracker`
Tracks Round-1 to Round-2 conviction deltas, per-option mean/standard-deviation convergence, pick flips, and identifies decisive rebuttal arguments that moved seats.

### `v23.L07` — `premortem_blackswan_extractor`
Aggregates seat failure cases into a `severity x likelihood` risk matrix, strictly separating reversible Type-2 risks from ruinous Type-1 risks.

### `v23.L08` — `unweighted_tally_and_dissent`
Tallies vote counts and unweighted arithmetic mean scores across options without hidden weights, explicitly flags ties, and isolates the strongest minority dissent plus its required answer.

### `v23.L09` — `roast_room_artifact_builder`
Builds and validates the `render-room.mjs`-compatible `final.json` artifact schema, enforcing all required top-level keys and the exact 7-distinct-seat structure in `roast` mode.

### `v23.L10` — `cofounder_verdict_sealer`
Emits ONE decisive co-founder recommendation (rejecting multi-option menus), one concrete internal next step with explicit owner and deadline, and a falsifiable stop criterion, persisting the verdict via `state.save_council_verdict` when `state` is provided.
