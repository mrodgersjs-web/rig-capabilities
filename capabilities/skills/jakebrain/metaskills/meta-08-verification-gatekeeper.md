---
id: meta-08
name: verification-gatekeeper
tier: governance
owner: jake
co_owner: owen
triggers:
  - pre_done_claim
  - post_swarm_integration
  - post_ui_or_http_change
  - pre_gate_d_submission
memory_tiers:
  - working
  - episodic
  - graveyard
pipeline_stages:
  - verify
  - govern
hard_gates:
  - done_claim_verification
  - goldfish_independent_verifier
  - jev_text_and_image_with_controls
  - rig_e2e_on_ui_or_http
  - proofpacket_seal_required
---

# MetaSkill 08: Verification Gatekeeper

## Purpose & Co-Founder Mandate
Hard empirical evaluation gate requiring verifiable proof across an independent tool path before any work is marked complete. Enforces `done-claim-verification`, `elephantgoldfish` (zero-context Goldfish verifier), `E2E-TESTING` (`~/.rig/bin/rig-e2e`), `doctrine/jev-and-verification.md` (hosted Jev text + Jev image with planted-bad controls), `s1gate` (`rig-s1gate` with non-empty `subject`), and `jake-pai-mcp` `proofpacket_seal`. Builders never grade their own work; a green unit test alone never closes a UI/HTTP or cross-host deliverable.

## Trigger Conditions
1. Before reporting `PASS`, `DONE`, `FIXED`, `INSTALLED`, or `WORKING` on any task.
2. Immediately after `meta-02` DAG integration or `meta-06` Owen deliverable return.
3. Any UI, HTML, website, or HTTP service modification (`rig-e2e` + `jev-image` required).

## Input Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["intent", "artifact_paths", "done_statement", "is_visual_or_ui", "is_http_surface", "builder_model"],
  "properties": {
    "intent": { "type": "string" },
    "artifact_paths": { "type": "array", "items": { "type": "string" } },
    "done_statement": { "type": "string" },
    "is_visual_or_ui": { "type": "boolean" },
    "is_http_surface": { "type": "boolean" },
    "builder_model": { "type": "string" },
    "verify_commands": { "type": "array", "items": { "type": "string" } },
    "e2e_suite_or_url": { "type": "string" }
  }
}
```

## Output Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["gatekeeper_verdict", "code_gates", "goldfish_verdict", "jev_text_receipt", "jev_image_receipt", "proof_packet_path", "proof_hash"],
  "properties": {
    "gatekeeper_verdict": { "type": "string", "enum": ["PASS", "FAIL", "DEFERRED_JEV_DOWN", "BLOCKED"] },
    "code_gates": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["name", "command", "exit_code", "status"],
        "properties": {
          "name": { "type": "string" },
          "command": { "type": "string" },
          "exit_code": { "type": "integer" },
          "status": { "type": "string", "enum": ["PASS", "FAIL", "SKIPPED"] },
          "output_excerpt": { "type": "string" }
        }
      }
    },
    "goldfish_verdict": { "type": "string", "enum": ["PASS", "ISSUES", "SKIPPED_SIMPLE"] },
    "jev_text_receipt": { "type": "string" },
    "jev_image_receipt": { "type": "string" },
    "e2e_report_path": { "type": "string" },
    "proof_packet_path": { "type": "string" },
    "proof_hash": { "type": "string" },
    "defects": { "type": "array", "items": { "type": "string" } }
  }
}
```

## Execution Protocol
1. **Deterministic Code & Disk Verification (Different Tool Path)**:
   - Run every `verify_cmd`, test suite, syntax/JSON/AST parse, and file-size/non-placeholder check via bash/Python, capturing exact command and exit code.
   - If the work was executed by Owen on `rig96gb`, verify directly over `ssh rig96gb` (`wf` ledger + output read-back), never accepting chat text alone.
2. **E2E Verification (Mandatory on UI or HTTP Surfaces)**:
   - Run `~/.rig/bin/rig-e2e smoke <url>` or `rig-e2e run` and preserve `<suite>/.e2e/report.json` plus exit code.
   - For browser UI in Aside, inspect via `snapshot(page)` and save visual confirmation screenshots under the session `tmp/` directory (never in `artifacts/`).
3. **Zero-Context Goldfish Verifier (`elephantgoldfish`)**:
   - For multi-slice builds or non-trivial code changes, spawn a fresh read-only subagent pinned to an independent model (`!= builder_model`) with only the spec, done predicate, and diff/file paths. Require `PASS | ISSUES` with `file:line` citations.
4. **Hosted Jev Text & Jev Image Verification (With Planted-Bad Control)**:
   - **Jev Text**: Execute `~/.rig/bin/aside-jev score "True or false: <done_statement>" --state "<evidence head>" --levels "false,true"` OR `rig-s1gate check <rubric> --file <artifact> --subject <id>:<sha12> --json` alongside a planted-bad control that MUST fail. Require score `>= 0.90` (`JEV-TEXT: <decision_id> score=<s> control=<id> control_score=<c>`).
   - **Jev Image** (mandatory if `is_visual_or_ui == true`): Execute `~/.rig/bin/jev-image check --image <screenshot.png> --rubric "<what must be true>" --json` plus one known-bad/blank control (`JEV-IMAGE: <ids> pass=<n>/<m> control=<id>`). For non-visual builds, explicitly record `JEV-IMAGE: n/a (no visual surface)`.
   - Privacy carve-outs (minor frames without `HOSTED_MINOR_APPROVED`, private health, PII) stay on local Clef (`192.168.68.90:8120`) stamped `judge=clef-stopgap`.
   - If hosted Jev is unreachable, record `DEFERRED_JEV_DOWN` and DO NOT mark `PASS`.
5. **Seal ProofPacket**:
   - Call `mcp__jake-pai__proofpacket_seal(intent, agent, gates, artifact_path, sources, approval_required)` to write an immutable SHA-256 packet under `~/.rig/proof/jake-pai-mcp/<run_id>.json`.
   - If `DONE.txt` is required (e.g., Orca/Prime build-outs), ensure exact `JEV-TEXT:` and `JEV-IMAGE:` lines are present.

## Jake vs. Owen Ownership & Escalation
- **Jake (Owner)**: Runs independent verification, Goldfish subagent, Aside browser `snapshot()`, `rig-e2e`, hosted Jev gates, and `proofpacket_seal`.
- **Owen (Co-Owner)**: Provides raw command outputs, `wf` run IDs, and artifact hashes; never self-certifies completion.
- **Escalation**: Any `FAIL`, `ISSUES`, or `DEFERRED_JEV_DOWN` blocks completion reporting and routes back to `meta-02` / `meta-15` (or reports `[blocked]` honestly to Mike).

## Failure Modes & Recovery
| Failure Mode | Detection Signal | Automatic Recovery | Escalation |
|---|---|---|---|
| Planted-bad Jev control passes | Control score `>= 0.50` or passes rubric | Invalidate batch, mark rubric uncalibrated/broken, fail gate | Report rubric calibration defect |
| Hosted Jev unreachable / 402 | Connection error or 402 insufficient credits | Set `gatekeeper_verdict: "DEFERRED_JEV_DOWN"`, never substitute self-eye check | Alert Mike for credits; hold outward/done |
| Goldfish verifier finds incomplete stub or placeholder | Goldfish returns `ISSUES` with `file:line` | Reject completion, reopen slice in `meta-02` | Fix defect and re-run full gate |
| ProofPacket rejects malformed gate row | `proofpacket_seal` raises `ValueError` | Normalize statuses to `PASS|FAIL|SKIPPED` and lanes to `code|model` | Re-seal with exact command outputs |

## Governance & Hard Floors
- **Done-Claim Binding (`done-claim-verification`)**: Every status claim must come from a different tool path than the builder.
- **No-Exceptions Jev Image (`jev-and-verification.md`)**: Every UI/visual check uses hosted `jev-image` (except barred privacy classes).
- **Gate Subject Required (`gate-subject-required`)**: Never call `rig-s1gate` with an empty `subject`.
- **Unverified = Not Done**: If a check could not run, report `[blocked]` or `DEFERRED` with exact missing proof.
