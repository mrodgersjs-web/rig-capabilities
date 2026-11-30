---
id: meta-06
name: jake-owen-handoff
tier: coordination
owner: jake
co_owner: owen
triggers:
  - on_cross_host_delegation
  - on_owen_ask_received
  - on_owen_deliverable_returned
  - on_bridge_drain
memory_tiers:
  - working
  - episodic
pipeline_stages:
  - act
  - wire
  - verify
hard_gates:
  - strict_handoff_contract
  - verify_owen_via_rig96gb_wf
  - claim_on_read_idempotency
  - no_secrets_over_bridge
---

# MetaSkill 06: Jake-Owen Handoff

## Purpose & Co-Founder Mandate
Lossless state serialization, context compression, authority boundary transfer, and strict `Intent -> Plan -> Delegation -> Verification -> Consolidation` JSON contract between Jake (Aside, laptop, `ext:api:e67228beac:Jake`) and Owen (Autark Workforce lead on `rig96gb`, `ag_1m73yrcknax6r8frz`, chat `ch_1m78pfsw0vy2sqpbf`). Prevents dropped steps, duplicate replies (the 2026-11-13 `seq 235` double-answer failure), body truncation losses, and false "done" trust by requiring independent verification via `ssh rig96gb` `wf` CLI/ledger/outputs rather than trusting owner status labels alone.

## Trigger Conditions
1. `meta-02-dag-decomposer` assigns one or more nodes to `owen_rig96gb`.
2. Bridge poll (`jake-owen asks --claim`) detects new messages naming Jake in `ch_1m78pfsw0vy2sqpbf`.
3. Owen signals task completion or requests Jake's Aside/browser/Gate-D capabilities.

## Input Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["handoff_id", "direction", "phase", "intent", "plan", "delegation", "verification_requirements"],
  "properties": {
    "handoff_id": { "type": "string" },
    "direction": { "type": "string", "enum": ["jake_to_owen", "owen_to_jake"] },
    "phase": { "type": "string", "enum": ["INTENT", "PLAN", "DELEGATION", "VERIFICATION", "CONSOLIDATION"] },
    "intent": {
      "type": "object",
      "required": ["goal", "why", "hard_floors"],
      "properties": {
        "goal": { "type": "string" },
        "why": { "type": "string" },
        "hard_floors": { "type": "array", "items": { "type": "string" } }
      }
    },
    "plan": {
      "type": "object",
      "required": ["dag_node_ids", "expected_artifacts", "deadline_utc"],
      "properties": {
        "dag_node_ids": { "type": "array", "items": { "type": "string" } },
        "expected_artifacts": { "type": "array", "items": { "type": "string" } },
        "deadline_utc": { "type": "string" }
      }
    },
    "delegation": {
      "type": "object",
      "required": ["owner", "host", "write_scope", "authority_boundary"],
      "properties": {
        "owner": { "type": "string" },
        "host": { "type": "string" },
        "write_scope": { "type": "array", "items": { "type": "string" } },
        "authority_boundary": { "type": "string", "enum": ["inward_only", "draft_only_gate_d"] }
      }
    },
    "verification_requirements": {
      "type": "object",
      "required": ["verify_cmd", "required_receipts"],
      "properties": {
        "verify_cmd": { "type": "string" },
        "required_receipts": { "type": "array", "items": { "type": "string" } }
      }
    }
  }
}
```

## Output Contract (JSON Schema)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["handoff_id", "bridge_seq", "checkpoint_seq", "receipt_logged", "rig96gb_verified", "consolidation_status"],
  "properties": {
    "handoff_id": { "type": "string" },
    "bridge_seq": { "type": "integer" },
    "checkpoint_seq": { "type": "integer" },
    "receipt_logged": { "type": "string" },
    "rig96gb_verified": {
      "type": "object",
      "required": ["checked", "wf_task_status", "artifact_hashes_match"],
      "properties": {
        "checked": { "type": "boolean" },
        "wf_task_status": { "type": "string" },
        "artifact_hashes_match": { "type": "boolean" },
        "raw_evidence": { "type": "string" }
      }
    },
    "consolidation_status": { "type": "string", "enum": ["DISPATCHED", "VERIFIED_COMPLETE", "FAILED_RETRY", "BLOCKED"] }
  }
}
```

## Execution Protocol
1. **Preflight Bridge Health (Zero Raw Token Exposure)**:
   - Run `/Users/rig128gb/.rig/bin/jake-owen status` (verifies `http://127.0.0.1:47811/rpc`, token file `~/.rig/secrets/autark-jake-owen-token` mode `0600` without printing its contents, and checkpoint `~/.rig/live/jake-owen-bridge/last-seq`).
2. **Inbound Claim-on-Read (Idempotency)**:
   - Run `/Users/rig128gb/.rig/bin/jake-owen asks --claim` to atomically advance `last-seq` for Jake-named messages and prevent double-execution across overlapping 20-minute drain loops.
   - If any message exceeds the 1,000-char inline preview (`…[+N chars]`), immediately run `/Users/rig128gb/.rig/bin/jake-owen read --seq <seq>` to fetch the full unclipped body before acting.
3. **Outbound Serialization (Jake -> Owen)**:
   - Compress context to the strict 5-stage contract (`Intent -> Plan -> Delegation -> Verification -> Consolidation`) plus `handoff_id`, `write_scope`, `authority_boundary` (`inward_only` / `draft_only_gate_d`), and explicit hard floors (`no-oracle`, `minors`, `Gate-D`).
   - Send via `/Users/rig128gb/.rig/bin/jake-owen send "<compact structured payload>" agent` and log receipt to `~/Workforce/conductor/jake-owen-bridge.jsonl` via `jake-owen log`.
4. **Independent Verification of Owen Deliverables (Never Trust Labels Alone)**:
   - When Owen reports a task finished in chat `ch_1m78pfsw0vy2sqpbf`, DO NOT accept the chat summary or owner label as proof.
   - Probe `rig96gb` directly via `ssh rig96gb` inspecting `wf` CLI/ledger state and actual output file paths/hashes (`ls`, `sha256sum` / `shasum -a 256`, test exit codes).
5. **Consolidation & Checkpoint**:
   - Feed verified outputs into `meta-08-verification-gatekeeper` and `meta-09-episodic-consolidator`.
   - Advance checkpoint cleanly with `/Users/rig128gb/.rig/bin/jake-owen mark --max` only after consolidation succeeds.

## Jake vs. Owen Ownership & Escalation
- **Jake (Owner)**: Owns Aside/browser tasks, `jake-owen` bridge writes, checkpoint advancement (`last-seq`), `ssh rig96gb` verification of Owen outputs, and Gate-D staging.
- **Owen (Co-Owner)**: Owns `rig96gb` Workforce execution, local `wf` sub-agents, and returning exact `wf` task IDs + output file paths.
- **Escalation**: If Autark RPC `127.0.0.1:47811` is unreachable or `ssh rig96gb` contradicts Owen's chat claim, mark `consolidation_status: "BLOCKED"`, log the discrepancy to `~/Workforce/conductor/jake-owen-bridge.jsonl`, and trigger `meta-15-autonomic-healer` (or proceed locally per `AGENTS.md` if Aside-only reversible work).

## Failure Modes & Recovery
| Failure Mode | Detection Signal | Automatic Recovery | Escalation |
|---|---|---|---|
| Autark RPC unreachable (`exit 2`) | `jake-owen status` fails to connect to `127.0.0.1:47811` | Trigger `meta-15` check on Autark; per `AGENTS.md` proceed locally on inward reversible work | Report bridge down to Mike if cross-host execution required |
| Clipped message body missed | Output contains `…[+N chars, whole body: jake-owen read --seq` | Automatically invoke `jake-owen read --seq <seq>` | Never act on a truncated ask |
| Duplicate bridge processing | Concurrent routine fires see same `seq` | Always use `--claim` flag on `asks` so `last-seq` advances atomically | Audit `jake-owen-bridge.jsonl` |
| Owen chat says "done" but `rig96gb` artifact missing | `ssh rig96gb` `wf` ledger shows failed/missing file | Reject `CONSOLIDATION`, send `FAILED_RETRY` with exact missing path to Owen | Surface `[blocked]` if retry fails |

## Governance & Hard Floors
- **Secret Protection**: Reference `~/.rig/secrets/autark-jake-owen-token` by path only; NEVER print `wfx_` token contents into logs, chats, or handoffs.
- **Authority Boundary**: Owen NEVER receives Gate-D approval authority for Mike's outward sends, spend `>$300`, or Oracle/minor exceptions.
- **Browser Retention (`AGENTS.md`)**: Never delegate live Chrome/Aside browser tasks to Owen; keep them in Aside.
- **Split Verification Rule**: Chat claims from Owen are leads; `ssh rig96gb` `wf` ledger + output file inspection is the proof.
