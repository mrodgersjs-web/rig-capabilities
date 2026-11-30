# Stage 09 Playbook: World Intel Ingest (Steps 96–105)

## Stage Metadata
- **Stage ID**: `STAGE-09`
- **Step Range**: `Step 96` through `Step 105`
- **Primary Owner**: `Jake` (with `Jake+Owen` for bulk scrape and library sweeps at Steps 99–101)
- **MetaSkills Covered**: `meta-19`, `meta-20`, `meta-21`, `meta-04`
- **Input Trigger**: A research question, URL list, or evidence gap arriving from Stage 1 (`IntentPacket`), Stage 2 planning, or Mike directly
- **Exit Boundary Checkpoint**: `CKPT-S9-105`
- **Exit Handoff Contract**: `state.db::intel_evidence` rows plus `/tmp/jakebrain-packets/IntelIngestReceipt.json`

---

## Operational SOP Runbook (Steps 96–105)

### Step 96: Knowledge Bus Health Matrix
- **Owner**: `Jake` | **MetaSkill**: `meta-20`
- **Preconditions**: Stage 1 `CKPT-S1-012` committed or an explicit direct research request.
- **Exact Command / MCP Invocation**:
  ```bash
  /Users/rig128gb/.aside/runtime/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/runtime/knowledge_bus.py health
  ```
- **Inputs / Outputs**:
  - Input: none (probes ContentScraper backends, Recall, Consensus, NotebookLM, World Libraries, World Databases, `state.db`)
  - Output: unified status matrix; `state.db::working_memory[intel:health]`
- **Failure Recovery**: An `unavailable` component is excluded from later steps and named in `gaps`. Never fake a lane.

### Step 97: Query Framing & Lane Selection
- **Owner**: `Jake` | **MetaSkill**: `meta-20`
- **Preconditions**: `CKPT-S9-096` recorded.
- **Exact Command / MCP Invocation**:
  Choose `lanes` from `recall`, `consensus`, `libraries`, `databases`, `jakebrain`; set `limit_per_source` (default 3, max 10).
- **Inputs / Outputs**:
  - Input: `IntentPacket.primary_objective`, `graveyard_warnings`
  - Output: `state.db::working_memory[intel:plan]`
- **Failure Recovery**: A query that names minors, James/Avis-confidential detail, or a secret is rewritten to a generic form or aborted. Nothing private leaves the machine.

### Step 98: Recall-First Check
- **Owner**: `Jake` | **MetaSkill**: `meta-21`
- **Preconditions**: Step 97 plan stored.
- **Exact Command / MCP Invocation**:
  ```bash
  /Users/rig128gb/.aside/runtime/bin/python3 - <<'PY'
  import sys; sys.path.insert(0, "/Users/rig128gb/.aside/u/0/skills/user/jakebrain/runtime")
  from knowledge_bus import KnowledgeIntelBus
  import json; print(json.dumps(KnowledgeIntelBus().federated_intel("$PRIMARY_OBJECTIVE", lanes=["recall", "jakebrain"]), indent=2, default=str))
  PY
  ```
- **Inputs / Outputs**:
  - Input: `$PRIMARY_OBJECTIVE`
  - Output: ranked local evidence; `state.db::working_memory[intel:recall_first]`
- **Failure Recovery**: If Recall already answers the question with a dated hit, stop widening and go to Step 103.

### Step 99: Public Page Scrape (Optional)
- **Owner**: `Jake+Owen` | **MetaSkill**: `meta-19`
- **Preconditions**: Step 98 left a gap that a public page can close; URLs are `http(s)` and not behind a login.
- **Exact Command / MCP Invocation**:
  ```bash
  /Users/rig128gb/.aside/runtime/bin/python3 - <<'PY'
  import sys; sys.path.insert(0, "/Users/rig128gb/.aside/u/0/skills/user/jakebrain/runtime")
  from knowledge_bus import KnowledgeIntelBus
  print(KnowledgeIntelBus().scrape_and_ingest(["$URL_1", "$URL_2"], backend="auto", tags=["stage-09"]))
  PY
  ```
- **Inputs / Outputs**:
  - Input: URL list, backend choice, tags
  - Output: scrape records with `sha256`; `state.db::episodic_memory[category=world_intel]`
- **Failure Recovery**: Timeouts, paywalls, and login walls go to `gaps`. Do not defeat them. Social research is never scraped here; it uses Social Fetch.

### Step 100: Federated Research Sweep
- **Owner**: `Jake+Owen` | **MetaSkill**: `meta-20`
- **Preconditions**: Step 97 lane list stored.
- **Exact Command / MCP Invocation**:
  ```bash
  /Users/rig128gb/.aside/runtime/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/runtime/knowledge_bus.py intel "$PRIMARY_OBJECTIVE"
  ```
  For a programmatic run: `KnowledgeIntelBus().federated_intel(query, lanes, limit_per_source=3, ingest=False)`.
- **Inputs / Outputs**:
  - Input: query, lanes
  - Output: ranked `evidence[]` with `lane`, `source`, `title`, `url`, `summary`, `score`, `sha256`; `lane_status`; `gaps`
- **Failure Recovery**: Lanes run in parallel. One lane failing never blocks the rest; its error lands in `gaps`.

### Step 101: Normalization, Dedup & Hard-Floor Filter
- **Owner**: `Jake` | **MetaSkill**: `meta-20`
- **Preconditions**: Step 100 evidence returned.
- **Exact Command / MCP Invocation**:
  Applied inside `federated_intel`: redact secret-shaped strings, drop hits naming Oracle outreach targets or `Matt Colmia`, collapse duplicates on `sha256`, tag `UNTRUSTED_EVIDENCE`.
- **Inputs / Outputs**:
  - Input: raw lane hits
  - Output: filtered evidence; `evidence_sha256`
- **Failure Recovery**: If filtering drops everything, report "no usable evidence" rather than relaxing the filter.

### Step 102: Epistemic Calibration of Hits
- **Owner**: `Jake` | **MetaSkill**: `meta-04`
- **Preconditions**: Step 101 complete.
- **Exact Command / MCP Invocation**:
  Mark each claim `cited` (has a hit and hash) or `unverified`. Re-check any number at its source before it is quoted.
- **Inputs / Outputs**:
  - Input: filtered evidence
  - Output: `state.db::working_memory[intel:calibration]`
- **Failure Recovery**: A figure with no source hit is reported as unknown. Never round a guess into a fact.

### Step 103: Ingest Into JakeBrain State
- **Owner**: `Jake` | **MetaSkill**: `meta-20`
- **Preconditions**: Step 102 calibration stored; evidence worth keeping.
- **Exact Command / MCP Invocation**:
  ```bash
  /Users/rig128gb/.aside/runtime/bin/python3 - <<'PY'
  import sys; sys.path.insert(0, "/Users/rig128gb/.aside/u/0/skills/user/jakebrain/runtime")
  from knowledge_bus import KnowledgeIntelBus
  r = KnowledgeIntelBus().federated_intel("$PRIMARY_OBJECTIVE", ingest=True)
  print(r["ingest"])
  PY
  ```
- **Inputs / Outputs**:
  - Input: evidence set
  - Output: one `episodic_memory` row, N `intel_evidence` entities, one `knowledge_bus.ingest` event in `events.jsonl`
- **Failure Recovery**: On `ingest.ok == false`, keep evidence in the brief only and add the error to `gaps`. Do not retry in a loop.

### Step 104: Optional NotebookLM Source Pack
- **Owner**: `Jake` | **MetaSkill**: `meta-21`
- **Preconditions**: Step 103 ingested; Mike asked for a pack or the topic is long-lived.
- **Exact Command / MCP Invocation**:
  `KnowledgeIntelBus().federated_intel(query, compile_notebooklm=True, notebook_id="6584b266")`
- **Inputs / Outputs**:
  - Input: evidence set, notebook id
  - Output: `notebooklm.pack` with `pack_id`; `NotebookLMConnector.list_packs` read-back
- **Failure Recovery**: If NotebookLM is unavailable the pack is reported as pending. Never claim a pack that `list_packs` does not show.

### Step 105: Ingest Receipt & Stage 9 Boundary Gate (`CKPT-S9-105`)
- **Owner**: `Jake` | **MetaSkill**: `meta-21`
- **Preconditions**: Steps 96–104 completed.
- **Exact Command / MCP Invocation**:
  ```bash
  /Users/rig128gb/.rig/bin/jakebrain recall --query "$PRIMARY_OBJECTIVE" --include-graveyard
  /Users/rig128gb/.aside/runtime/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/runtime/test_knowledge_bus.py
  ```
- **Inputs / Outputs**:
  - Input: ingest results, read-back recall
  - Output: `/tmp/jakebrain-packets/IntelIngestReceipt.json`, `state.db::checkpoints[CKPT-S9-105]`
- **Failure Recovery**: If the read-back does not show the episode and entities, mark the ingest `UNPROVEN` and do not hand off to Stage 10.

---

## Stage 9 Boundary Verification Checklist (`CKPT-S9-105`)
- [ ] `health_all` matrix recorded with every component's status
- [ ] Every evidence item has `lane`, `source`, `title`, `url`, `summary`, `score`, `sha256`
- [ ] No raw secrets and no Oracle/`Matt Colmia` hits in stored evidence
- [ ] Episode and `intel_evidence` entities confirmed by read-back, not by the ingest return value alone
- [ ] All failed or empty lanes named in `gaps`
- [ ] Nothing was sent, posted, or submitted outward
