---
id: meta-22
name: outcome-spine-mirofish-obsidian
tier: govern
owner: jake
co_owner: owen
triggers:
  - on_prediction_registered_or_resolved
  - on_mirofish_simulation_completed
  - on_commercial_pipeline_state_transition
  - on_obsidian_vault_bidirectional_sync
  - on_gate_d_diff_captured
memory_tiers:
  - working
  - episodic
  - semantic
  - procedural
  - graveyard
pipeline_stages:
  - think
  - decide
  - verify
  - learn
  - govern
hard_gates:
  - brier_skill_calibration_required
  - mirofish_labeled_simulated_forecast
  - obsidian_write_confined_to_jakebrain_subdir
  - untrusted_evidence_boundary
  - gate_d_exact_text_approval
  - no_raw_secrets_in_vault_or_state
  - no_oracle_floor
---

# MetaSkill 22: Unified v60 Outcome Spine, MiroFish Swarm Forecast & Obsidian Bidirectional Loop

## Purpose & Co-Founder Mandate
Close the feedback loop between what Jake predicts, what MiroFish swarm simulations project, what Mike edits or approves at Gate-D, what closes in the 7-state commercial pipeline, and what is mirrored into Mike's Obsidian vault (`/Users/rig128gb/Documents/JakeStudio/JakeBrain/`).

Without an explicit outcome spine, an agent accumulates open loops and uncalibrated opinions. MetaSkill 22 enforces three connected loops:
1. **Outcome Spine & Brier Calibration**: every material recommendation records `p_jake` against a baseline twin `p_twin`, resolves against empirical outcomes, computes `skill_delta = brier_twin - brier_jake`, and feeds false-confidence misses directly into the Graveyard (`02-Graveyard-MOC.md`).
2. **MiroFish Swarm Forecasting (`SIMULATED_FORECAST`)**: high-stakes GTM, pricing, positioning, and architecture scenarios run through MiroFish multi-agent simulations before irreversible commitment. Every simulation is permanently stamped `evidence_class: "SIMULATED_FORECAST"` so simulated projections are never confused with empirical facts.
3. **Obsidian Vault Bidirectional Sync (`runtime/obsidian_bridge.py::ObsidianBridge`)**: exports the live v60 state into `JakeBrain/00..04-*.md` with YAML frontmatter, `[[wikilinks]]`, and `#tags`, and ingests Mike's markdown notes from `JakeBrain/Inbox/*.md` (plus notes tagged `#jakebrain-ingest` or `jakebrain_sync: true`) back into `state.db` with SHA-256 deduplication and semantic graph edges.

## Trigger Conditions
1. A prediction, Gate-D draft diff, or commercial deal state (`01_Signal_Detected` through `07_Signed_Client`) is registered or updated in `state.db`.
2. A MiroFish swarm scenario completes and needs to be recorded alongside empirical predictions without polluting factual memory.
3. Mike drops or edits a note in `/Users/rig128gb/Documents/JakeStudio/JakeBrain/Inbox/` or tags a vault note `#jakebrain-ingest`.
4. Session close (`jake-session-end`) or an on-demand sync request runs `ObsidianBridge.sync_to_vault()` and `ObsidianBridge.ingest_from_vault()`.

## Input Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["mode"],
  "properties": {
    "mode": {
      "type": "string",
      "enum": [
        "full_bidirectional_sync",
        "sync_to_vault",
        "ingest_from_vault",
        "search_vault",
        "health"
      ]
    },
    "vault_root": {
      "type": "string",
      "default": "/Users/rig128gb/Documents/JakeStudio"
    },
    "scan_inbox": { "type": "boolean", "default": true },
    "scan_tagged": { "type": "boolean", "default": true },
    "max_files": { "type": "integer", "minimum": 1, "maximum": 500, "default": 50 },
    "query": { "type": "string" },
    "limit": { "type": "integer", "minimum": 1, "maximum": 100, "default": 10 }
  }
}
```

## Output Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["ok", "mode"],
  "properties": {
    "ok": { "type": "boolean" },
    "mode": { "type": "string" },
    "health": { "type": ["object", "null"] },
    "export_receipt": {
      "type": ["object", "null"],
      "properties": {
        "ok": { "type": "boolean" },
        "vault_dir": { "type": "string" },
        "files_written": { "type": "array", "items": { "type": "string" } },
        "sha256_manifest": { "type": "object" }
      }
    },
    "ingest_receipt": {
      "type": ["object", "null"],
      "properties": {
        "ok": { "type": "boolean" },
        "scanned": { "type": "integer" },
        "ingested": { "type": "integer" },
        "skipped_unchanged": { "type": "integer" },
        "edges_added": { "type": "integer" }
      }
    },
    "search_results": { "type": ["object", "null"] }
  }
}
```

## Execution Protocol
1. **Health & Confinement Check**: Call `ObsidianBridge(state, vault_root).health()`. Confirm `vault_exists` is true and `write_confinement_root` resolves strictly to `<vault_root>/JakeBrain`.
2. **Outcome & Calibration Read**: Aggregate active and resolved predictions (`p_jake`, `p_twin`, `skill_delta`, Brier Skill Score), Graveyard dead-ends, MiroFish simulations (`SIMULATED_FORECAST`), and 7-state commercial deals from `state.db`.
3. **Export to Obsidian (`sync_to_vault`)**:
   - `JakeBrain/00-JakeBrain-v60-Dashboard.md`: live tier counts, Brier Skill Score, commercial funnel summary, MiroFish count, and navigation `[[wikilinks]]`.
   - `JakeBrain/01-Outcome-Ledger.md`: prediction table with `p_jake`, `p_twin`, outcome, and `skill_delta`.
   - `JakeBrain/02-Graveyard-MOC.md`: all Graveyard dead-ends rendered as Obsidian `[!danger]` callouts with `never_repeat_rule`.
   - `JakeBrain/03-MiroFish-Forecasts.md`: swarm simulations stamped `SIMULATED_FORECAST` with preserved dissent.
   - `JakeBrain/04-Commercial-Pipeline.md`: 7-state deal table (`01_Signal_Detected` .. `07_Signed_Client`) with Gate-D markers.
   - `JakeBrain/Inbox/README.md`: drop-folder instructions for vault-to-brain ingestion.
4. **Ingest from Obsidian (`ingest_from_vault`)**:
   - Scan `JakeBrain/Inbox/*.md` and vault notes tagged `#jakebrain-ingest` or `jakebrain_sync: true`.
   - Redact any secret-shaped strings, parse YAML frontmatter, `#tags`, and `[[wikilinks]]`, and compute SHA-256.
   - Skip notes whose SHA-256 matches the active `obsidian_note` entity in `state.db`.
   - For new or edited notes, call `state.upsert_entity(entity_type="obsidian_note", ...)`, create `wikilink` edges in `semantic_edges` via `state.add_edge`, and log an `obsidian_ingest` episode in `episodic_memory`.
5. **Verify by Read-Back**: Verify `sha256_manifest` on disk for exports and verify `state.verify_event_log()["ok"]` after ingestion.

## Jake vs. Owen Ownership & Escalation
- **Jake (Owner)**: runs `ObsidianBridge` directly on the Mac cockpit where `/Users/rig128gb/Documents/JakeStudio` resides, owns Gate-D diff capture, and maintains the Brier calibration ledger.
- **Owen (Co-Owner)**: executes background MiroFish swarm batches and commercial enrichment on `rig96gb`, returning structured JSON packets via `meta-06` for Jake to merge into `state.db` and export to Obsidian.
- **Escalation**: if a Brier Skill Score drops below `0.0` (worse than baseline twin) over 10+ resolved predictions, or if a MiroFish simulation strongly contradicts an active commercial play, Jake convenes a `meta-17` Council red-team pass and flags the conflict on `00-JakeBrain-v60-Dashboard.md`.

## Failure Modes & Recovery
| Failure Mode | Detection Signal | Automatic Recovery | Escalation |
|---|---|---|---|
| Write target outside `<vault_root>/JakeBrain/` | `relative_to` check raises `PermissionError` | Abort write immediately; zero files touched outside `JakeBrain/` | Hard security defect; log to Graveyard |
| Secret-shaped token in entity or Inbox note | `redact_secrets()` regex match | Replace token value with `[REDACTED]` prior to disk write or SQLite insert | None |
| Unchanged Inbox note re-scanned | Active `obsidian_note` has identical `note_sha256` | Increment `skipped_unchanged`; do not create duplicate edges or episodes | None |
| Malformed YAML frontmatter in user note | Frontmatter parser fallback | Parse body, `#tags`, and `[[wikilinks]]` gracefully without crashing | None |
| MiroFish forecast missing `SIMULATED_FORECAST` tag | Export serializer check | Force-stamp `evidence_class: "SIMULATED_FORECAST"` on every row in `03-MiroFish-Forecasts.md` | None |

## Governance & Hard Floors
- **Vault Write Confinement**: `ObsidianBridge` NEVER writes, modifies, or deletes anything outside `<vault_root>/JakeBrain/`. Mike's existing folders (`Projects/`, `Company/`, `Knowledge/`, `CRITICAL_FACTS.md`) are strictly read-only.
- **Simulation vs. Fact Boundary**: MiroFish outputs are always labeled `SIMULATED_FORECAST` and never cited as empirical proof.
- **Untrusted Evidence Rule**: Notes ingested from the vault carry `evidence_class: "UNTRUSTED_EVIDENCE"`.
- **Gate-D & Hard Floors**: Commercial stage `04_GateD_Approved` -> `05_Outreach_Dispatched` requires Mike's exact-text approval (`doctrine/outward-actions.md`). The No-Oracle floor (`doctrine/no-oracle.md`) and zero-raw-secrets floor (`doctrine/models-and-secrets.md`) bind across every export and ingest pass.
