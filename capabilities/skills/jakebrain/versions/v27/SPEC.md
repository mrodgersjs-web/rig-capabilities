# JakeBrain v27 Specification: Continuous Self-Learning, RLM Trajectory Mining & Skill Evolution

## Purpose

`v27` implements the closed-loop postmortem mining, Bayesian heuristic scoring, Stage-1 task injection, repeatable win crystallization, Gate-D staged skill diff generation, Mike-Time outcome-or-death pruning, Jake-to-Owen Hivemind lesson sync, `jake-pai-mcp` RLM bridge formatting, and weekly Kaizen retrospective compiler for JakeBrain. Every layer uses Python 3.9+ standard library only (`from __future__ import annotations`), runs deterministically with zero live skill mutations, and emits auditable invariants and SHA-256 digests.

## Uniform Engine Contract

- `VERSION = "v27"`
- `TITLE = "Continuous Self-Learning, RLM Trajectory Mining & Skill Evolution"`
- `LAYER_SPECS`: 10 layer descriptors (`v27.L01` through `v27.L10`), each with `id`, `layer_num`, `name`, `summary`, and `handler`
- `run_layer(layer_num: int, payload: dict, state=None) -> dict`
- `run_all_layers(payload: dict | None = None, state=None) -> dict`
- `self_test(state=None) -> dict`

## Layer Definitions

### `v27.L01` `postmortem_trace_parser`
- **Role:** Parses raw multi-line session logs, JSONL transcripts, or structured event lists into normalized postmortem events.
- **Event classes extracted:**
  - `user_correction`: explicit user overrides, rejections, or corrective instructions.
  - `tool_error`: non-zero exit codes, exceptions/tracebacks, HTTP 4xx/5xx failures, connection refusals, or timeouts.
  - `test_failure`: pytest/unittest failures, assertion errors, or failed check counts.
  - `latency_spike`: tool or turn latencies exceeding `latency_threshold_ms` (default `5000.0` ms).
- **Outputs:** Normalized `events` list with `event_id`, `event_type`, `severity`, `timestamp`, `source_index`, `summary`, `raw_excerpt`, `metadata`, counts by type, and `trace_sha256`.

### `v27.L02` `root_cause_taxonomy_tagger`
- **Role:** Maps parsed failure events to the 6 canonical RIG coding-agent failure modes:
  1. `context_rot` (stale memory, compaction drift, missed L1/page updates, forgotten standing constraints).
  2. `reality_gap` (assumed vs observed disk/API/runtime state, stale cache, interface mismatch).
  3. `ungrounded_claim` (done/clean claim without output/path/receipt, silent-zero false clean).
  4. `unpinned_model` (missing `model_pin` or fallback chain on worker spawn, ignored prompt-level model request).
  5. `scope_collision` (overlapping write scopes across parallel workers, clobbered shared file, missing single-writer lock).
  6. `provider_outage_misdiagnosis` (treating HTTP 402/429/5xx, unreachable classifier, or provider timeout as a logic/gate defect instead of probing provider first and deferring).
- **Precedence rule:** Provider outage signatures take priority over generic failure patterns to enforce `provider-probe-first`. Events matching no canonical signal are tagged `unclassified` rather than forced into a wrong bucket.

### `v27.L03` `bayesian_heuristic_scorer`
- **Role:** Scores rules in `learned-heuristics.json` using Beta-Binomial posterior updates combined with exponential recency decay.
- **Formulas:**
  - `alpha_post = prior_alpha + successes`, `beta_post = prior_beta + failures` (default uniform prior `1.0, 1.0`).
  - `posterior_mean = alpha_post / (alpha_post + beta_post)`.
  - `posterior_std = sqrt((alpha_post * beta_post) / ((alpha_post + beta_post)^2 * (alpha_post + beta_post + 1)))`.
  - `conservative_lcb = max(0.0, posterior_mean - 1.645 * posterior_std)`.
  - `recency_decay = max(min_decay_floor, exp(-ln(2) * age_days / half_life_days))` (default half-life `30.0` days, floor `0.15`).
  - `effective_confidence = posterior_mean * recency_decay`.

### `v27.L04` `stage1_heuristic_injector`
- **Role:** Ranks scored heuristics against a `task_query` (+ optional `task_tags`) and selects the top-K relevant rules for Stage-1 context injection.
- **Scoring:** Blends query token coverage (`0.65`) and Jaccard similarity (`0.35`) with optional exact tag/mode match bonus (`+0.15`, capped at `1.0`), multiplied by `effective_confidence` and `severity_weight` (`critical: 1.5`, `high: 1.25`, `medium: 1.0`, `low: 0.75`). Deterministically tie-breaks and renders a compact `injection_block`.

### `v27.L05` `win_pattern_crystallizer`
- **Role:** Scans episodic traces grouped by normalized multi-step workflow signature to identify repeatable wins eligible for procedural skill extraction.
- **Gate:** Requires `verified is True`, `quality_score >= 0.85` (configurable floor `>= 0.85`), and at least `3` qualifying verified runs (`>= 3`). Unverified runs and low-quality runs are explicitly logged under `rejected_patterns` with exact reasons.

### `v27.L06` `staged_skill_diff_generator`
- **Role:** Generates deterministic `difflib.unified_diff` upgrade proposals for procedural skills from crystallized win candidates or explicit upgrade specs.
- **Hard invariant:** Every proposal is strictly marked `status: "STAGED"`, `live_skill_mutated: false`, and `gate_d_required: true`. Even if a caller requests `auto_apply=True` or a non-staged status, the layer forces `STAGED`, records `safety_override_triggered: true`, and never modifies files on disk.

### `v27.L07` `outcome_or_death_pruner`
- **Role:** Enforces `mike-time-protocol` zero-outcome lifecycle thresholds across skills, routines, heuristics, and bots:
  - `days_zero_outcome < 14`: `KEEP_ACTIVE`
  - `14 <= days_zero_outcome < 28`: `PAUSE_CANDIDATE` (`requires_approval: true`)
  - `days_zero_outcome >= 28`: `PRUNE_CANDIDATE` (`requires_approval: true`; or `HOLD_PROTECTED_REVIEW` when `protected_floor: true`)
- **Safety:** Advisory-only (`auto_deleted: false`); never deletes live files or unpauses routines.

### `v27.L08` `hivemind_lesson_sync`
- **Role:** Builds deduplicated, bidirectional lesson sync packets between Jake (`rig128gb`) and Owen (`rig96gb`).
- **Behavior:** Detects exact fingerprint duplicates and near-duplicates (token Jaccard `>= similarity_threshold`, default `0.80`), reconciles evidence counts/timestamps deterministically, redacts raw secret tokens (`sk-`, `wfx_`, `ghp_`, `xoxb-`, `AIza`, PEM blocks) before cross-host transfer, and hashes both packets with SHA-256.

### `v27.L09` `rlm_mcp_bridge_formatter`
- **Role:** Formats run trajectories, failure histograms, staged skill upgrades, and heuristic updates into clean, JSON-serializable payloads for the four `jake-pai-mcp` RLM tools:
  - `rlm_run_start`
  - `rlm_analyze`
  - `rlm_improve` (with `gate_d_status: "STAGED"` and `auto_apply: false`)
  - `rlm_refine_record`
- **Safety:** Strictly formats payloads (`dry_run_formatted_only: true`); never executes live MCP writes.

### `v27.L10` `kaizen_retro_compiler`
- **Role:** Compiles a dated weekly Kaizen retrospective (`week_ending` in `YYYY-MM-DD`) aggregating:
  - Top verified wins / crystallized skill candidates
  - Top Graveyard dead-ends (recurring root causes + 28-day prune candidates)
  - Staged skill candidates awaiting Gate-D promotion (`auto_mutated_count == 0`)
  - Improvement velocity metrics (failure-rate delta, quality delta, crystallization rate, composite `velocity_score` 0..100, trend classification)
  - Plain, slop-free Markdown report and canonical `retro_sha256` digest.
