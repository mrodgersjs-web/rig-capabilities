---
adapter_id: hindsight
repo: vectorize-io/hindsight
url: https://github.com/vectorize-io/hindsight
cognitive_layer: outcome_weighted_retrieval
mapped_metaskills:
  - meta-02
  - meta-04
  - meta-11
mapped_stages:
  - memory
  - think
  - verify
  - learn
jake_owen_role: shared_ranking_kernel
callable_verb: rank-by-outcome
---

# 10. Hindsight Adapter (`vectorize-io/hindsight`)

## Architectural Pattern Absorbed

Codifies the outcome-weighted memory retention and retrieval ranking pattern from `vectorize-io/hindsight`. Plain semantic similarity treats stale, unverified, or previously misleading memories the same as fresh, battle-tested ones. This adapter re-ranks candidate memories by combining lexical relevance, exponential time-decay (`half_life_days`), Laplace-smoothed outcome success rate (`(successes + 1) / (successes + failures + 2)`), and an explicit verified-evidence multiplier.

Key local behaviors implemented:
- Deterministic exponential decay (`exp(-ln(2) / half_life_days * age_days)`) so older memories gracefully cool unless reinforced by high success rates.
- Evidence bonus (`1.15x`) for records backed by verified receipts versus a penalty (`0.90x`) for unverified assertions.
- Explicit retention guidance per memory (`RETAIN_PROMOTE`, `RETAIN_COOL`, `PRUNE_ARCHIVE`) aligned with RIG's L1 trim and rotation policy.

## JakeBrain Integration Map

- **4-Tier Memory Bus**:
  - **Episodic & Semantic**: Re-ranks recall hits from both `episodic_chunks` and `semantic_facts` before presenting them to reasoning stages.
- **MetaSkills (`meta-01`..`meta-18`)**:
  - `meta-02` (Memory Bus & Ingest): Drives periodic memory pruning and promotion decisions.
  - `meta-04` (Reasoning & Synthesis): Surfaces the highest-utility past evidence first.
  - `meta-11` (Learning & Retros): Identifies repeatedly failing heuristics for retirement.
- **95-Step Stages**: Wires into **Memory** (`jb-memory-recall-query`, `jb-memory-history-ceiling`), **Think** (`jb-think-salience`), **Verify** (`jb-verify-math-fixtures`), and **Learn** (`jb-learn-soak-read`).
- **Council / Roast-Room & Owen Bridge**: Shared ranking kernel for both Jake and Owen, complementing Mike's existing Hindsight store in RIG's 5-store recall hierarchy (`MEMORY-SYSTEM.md`).

## Input / Output Contract (JSON)

### Input Payload
```json
{
  "half_life_days": 14,
  "candidates": [
    {
      "id": "mem_a",
      "relevance": 0.9,
      "age_days": 2,
      "success_count": 5,
      "failure_count": 0,
      "verified_evidence": true
    },
    {
      "id": "mem_b",
      "relevance": 0.8,
      "age_days": 45,
      "success_count": 1,
      "failure_count": 4,
      "verified_evidence": false
    }
  ]
}
```

### Output Payload
```json
{
  "half_life_days": 14.0,
  "ranked_memories": [
    {
      "id": "mem_a",
      "final_score": 0.8926,
      "outcome_rate": 0.857,
      "decay_factor": 0.906,
      "retention_action": "RETAIN_PROMOTE"
    },
    {
      "id": "mem_b",
      "final_score": 0.1755,
      "outcome_rate": 0.286,
      "decay_factor": 0.108,
      "retention_action": "PRUNE_ARCHIVE"
    }
  ]
}
```

## Callable Local Execution

```bash
/usr/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py \
  --invoke hindsight \
  --payload '{"half_life_days":14,"candidates":[{"id":"fact_new","relevance":0.85,"age_days":1,"success_count":4,"failure_count":0,"verified_evidence":true},{"id":"fact_old","relevance":0.85,"age_days":60,"success_count":0,"failure_count":3,"verified_evidence":false}]}' \
  --json
```

## Safety & Governance Boundary

- **nmem-immune Defense**: Operates on structured numeric metadata only; never executes or echoes untrusted text bodies.
- **Gate-D Inward-Only Boundary**: Pure deterministic scoring. `PRUNE_ARCHIVE` is a recommendation only - this adapter never deletes records from RIG Memory OS or Aside memory pages automatically.
- **No Inflated Scores**: `final_score` is strictly clamped to `[0.0, 1.0]` using closed-form math with zero synthetic randomness.
