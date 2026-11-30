# Stage 10 Playbook: Knowledge Synthesis & Notebook Sync (Steps 106–115)

## Stage Metadata
- **Stage ID**: `STAGE-10`
- **Step Range**: `Step 106` through `Step 115`
- **Primary Owner**: `Jake` (with `Jake+Owen` for pack builds at Step 111)
- **MetaSkills Covered**: `meta-20`, `meta-21`, `meta-04`, `meta-11`, `meta-09`
- **Input Trigger**: `CKPT-S9-105` committed, with ingested `intel_evidence` and a `gaps` list
- **Exit Boundary Checkpoint**: `CKPT-S10-115`
- **Exit Handoff Contract**: `/tmp/jakebrain-packets/IntelligenceBrief.md` plus `state.db::episodic_memory[category=intel_brief]`

---

## Operational SOP Runbook (Steps 106–115)

### Step 106: Load Stage 9 Evidence Set
- **Owner**: `Jake` | **MetaSkill**: `meta-20`
- **Preconditions**: `CKPT-S9-105` committed.
- **Exact Command / MCP Invocation**:
  ```bash
  /Users/rig128gb/.rig/bin/jakebrain recall --query "$PRIMARY_OBJECTIVE" --include-graveyard
  ```
- **Inputs / Outputs**:
  - Input: `intel_evidence` entities, `world_intel` episode
  - Output: `state.db::working_memory[intel:synthesis_input]` with the `evidence_sha256`
- **Failure Recovery**: If the stored `evidence_sha256` does not match what Stage 9 reported, return to Step 103 and re-ingest.

### Step 107: Evidence Triage by Lane
- **Owner**: `Jake` | **MetaSkill**: `meta-20`
- **Preconditions**: Step 106 loaded.
- **Exact Command / MCP Invocation**:
  Split evidence into Consensus/Academic (`consensus`, `libraries`), Structured Data (`databases`), Recall Grounding (`recall`, `jakebrain`), and Scraped Content (`scrape`).
- **Inputs / Outputs**:
  - Input: evidence list
  - Output: four lane buckets with counts
- **Failure Recovery**: An empty bucket is kept and reported as a gap, never filled from memory.

### Step 108: Contradiction Scan
- **Owner**: `Jake` | **MetaSkill**: `meta-11`
- **Preconditions**: Step 107 buckets built.
- **Exact Command / MCP Invocation**:
  Compare claims across buckets by entity and date; list pairs that disagree with both dates and sources.
- **Inputs / Outputs**:
  - Input: lane buckets, prior `semantic_entities` on the same topic
  - Output: `contradictions[]`
- **Failure Recovery**: Do not average conflicting figures. Newer Mike words win; a canonical source beats a summary. Keep both with dates.

### Step 109: Synthesize the Intelligence Brief
- **Owner**: `Jake` | **MetaSkill**: `meta-20`
- **Preconditions**: Step 108 complete.
- **Exact Command / MCP Invocation**:
  ```bash
  /Users/rig128gb/.aside/runtime/bin/python3 - <<'PY'
  import sys; sys.path.insert(0, "/Users/rig128gb/.aside/u/0/skills/user/jakebrain/runtime")
  from knowledge_bus import KnowledgeIntelBus
  bus = KnowledgeIntelBus()
  r = bus.federated_intel("$PRIMARY_OBJECTIVE")
  open("/tmp/jakebrain-packets/IntelligenceBrief.md", "w").write(bus.synthesize_brief(r))
  PY
  ```
- **Inputs / Outputs**:
  - Input: evidence result
  - Output: markdown brief with Sources, Consensus/Academic Evidence, Structured Data, Recall Grounding, Gaps/Unverified Flags
- **Failure Recovery**: A brief with an empty Sources section is not handed off. Report "no evidence" instead.

### Step 110: Epistemic Calibration Pass
- **Owner**: `Jake` | **MetaSkill**: `meta-04`
- **Preconditions**: Step 109 brief written.
- **Exact Command / MCP Invocation**:
  Re-check every number in the brief at its source URL. Label each claim `cited` or `unverified`.
- **Inputs / Outputs**:
  - Input: `IntelligenceBrief.md`
  - Output: annotated brief; `calibration_notes`
- **Failure Recovery**: A number that cannot be re-found at its source is removed or flagged `unverified`, never kept as fact.

### Step 111: NotebookLM Source Pack Build
- **Owner**: `Jake+Owen` | **MetaSkill**: `meta-21`
- **Preconditions**: Step 110 complete; Mike wants a pack or the topic is long-lived.
- **Exact Command / MCP Invocation**:
  `KnowledgeIntelBus().federated_intel(query, compile_notebooklm=True, notebook_id="6584b266")`, or `NotebookLMConnector.build_from_jakebrain` for local memory.
- **Inputs / Outputs**:
  - Input: calibrated evidence, notebook id
  - Output: `pack_id`; `NotebookLMConnector.list_packs` read-back
- **Failure Recovery**: One writer per notebook. If `list_packs` shows no new pack, report the pack as pending.

### Step 112: Recall & Consensus Back-Sync
- **Owner**: `Jake` | **MetaSkill**: `meta-21`
- **Preconditions**: Step 110 complete.
- **Exact Command / MCP Invocation**:
  `RecallConnector.sync_to_jakebrain` and `ConsensusConnector.sync_to_jakebrain` for the cards and papers used in the brief.
- **Inputs / Outputs**:
  - Input: card and paper refs from the evidence
  - Output: receipts (`ref`, `sha256`, `written_at`)
- **Failure Recovery**: A sync without a receipt is not counted. Duplicates are skipped as `deduped`.

### Step 113: NotebookLM Export Return Path (Optional)
- **Owner**: `Jake` | **MetaSkill**: `meta-21`
- **Preconditions**: Mike supplied an export file path.
- **Exact Command / MCP Invocation**:
  `NotebookLMConnector.ingest_export(export_path)`
- **Inputs / Outputs**:
  - Input: NotebookLM export
  - Output: ingested rows tagged `UNTRUSTED_EVIDENCE` at lower confidence than cited sources
- **Failure Recovery**: NotebookLM answers are model output, so they never override a cited source.

### Step 114: Episodic Consolidation & Lesson Capture
- **Owner**: `Jake` | **MetaSkill**: `meta-09`
- **Preconditions**: Steps 109–113 complete.
- **Exact Command / MCP Invocation**:
  ```bash
  /Users/rig128gb/.rig/bin/jakebrain learn --category intel_brief --summary "<one line: what the evidence showed and what stayed unverified>"
  ~/.rig/bin/aside-memory-lint --only "<page>" --json
  ```
- **Inputs / Outputs**:
  - Input: brief, calibration notes, gaps
  - Output: `state.db::episodic_memory[category=intel_brief]` with write receipt
- **Failure Recovery**: Read `finding_count` from the lint JSON, never the exit code. A dead-end goes to the Graveyard with `jakebrain graveyard add`.

### Step 115: Brief Seal & Stage 10 Boundary Gate (`CKPT-S10-115`)
- **Owner**: `Jake` | **MetaSkill**: `meta-09`
- **Preconditions**: Steps 106–114 complete.
- **Exact Command / MCP Invocation**:
  ```bash
  /Users/rig128gb/.aside/runtime/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/runtime/test_knowledge_bus.py
  ```
  Then run the hosted `rig-s1gate` Jev check on `IntelligenceBrief.md`. If the classifier is unreachable, defer; never self-certify.
- **Inputs / Outputs**:
  - Input: `IntelligenceBrief.md`, test exit code, gate verdict
  - Output: `state.db::checkpoints[CKPT-S10-115]`
- **Failure Recovery**: A failed test or a BLOCK verdict returns the stage to Step 109. A brief is a recommendation, never approval for an outward action.

---

## Stage 10 Boundary Verification Checklist (`CKPT-S10-115`)
- [ ] `IntelligenceBrief.md` contains all five sections and a non-empty Sources list
- [ ] Every number is labeled `cited` or `unverified`; no unsourced figure remains
- [ ] Contradictions kept with dates, not averaged
- [ ] NotebookLM pack (if requested) confirmed by `list_packs`, not by the return value alone
- [ ] Back-sync receipts recorded for every Recall card and Consensus paper used
- [ ] Hosted Jev gate result recorded, or `DEFERRED` stated
- [ ] No outward action taken, no secrets stored, no Oracle/`Matt Colmia` content kept
