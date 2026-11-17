# agentsroom-ctl — defect inspection + exact patch/test plan (AR-RIG-20261116-01)

Status: PLAN ONLY. Root startup packet `startup-e64351f859f045c1aa2d2da8348e87f7` has a
blocking Temporal-owner evidence failure (`owner_evidence_invalid`); per captain directive the
gate is not bypassed and no adapter source is written until startup is legitimately clear.
Owner diagnostic (other workstream, `work/startup-owner-diagnostic.md`) traced
`startup-3e534700653a417185be06bc93dcafde` failing with `owner_inventory_incomplete`
(`~/Library/LaunchAgents` `owner_inventory_churn`) — that lane owns the fix.

- Target unit (canonical candidate, NOT yet created): `/Users/rig128gb/Developer/rig-capabilities/capabilities/commands/agentsroom-ctl`
- Installed wrapper (to be replaced only through the canonical capability mechanism + reversible backup):
  `/Users/rig128gb/.rig/bin/agentsroom-ctl`
- Preimage (for backup name + restore-if-hash-matches rollback):
  `69e25e2a7762e3d0f5a72c2dc4e821f40cadab5830adfde0910380bbcd0f9424  /Users/rig128gb/.rig/bin/agentsroom-ctl`
- Credential posture (unchanged): machine credential `~/.agentsroom/mcp-host/machine-session`,
  console credential `AGENTSROOM_MCP_SESSION`. Tokens are read from env/file and NEVER printed;
  any echoed error is redacted (`[REDACTED]`).
- Native IDs used for validation: project `proj-1794869849823-9nubcx` "Autark RIG — Build & Integration"
  (`/Users/rig128gb/Developer/rig-capabilities`) is this workstream's project.
  Read-only references: `proj-1794857490827-dxjepq` aside-rig-os (DO NOT WRITE), Owen `ag_1m73yrcknax6r8frz`
  / Ellis `task_8451bva0` / Design Studio child `task_79gfyp11` / Rex `task_vdzx3agq` (owned by the other
  chat; snapshots only).

## Confirmed defects (reproduced 2026-11-16, read-only)

1. **Removed-tool drift.** `tool_map["status"] = ("projects_get_current", {})` — that tool is gone from
   the server's 189-tool list. Repro: `agentsroom-ctl status --project-id proj-1794856994989-n33zpu
   --project-path /Users/rig128gb/Developer/rig-enhanced-agent-ops --json` → `{"ok": false, "text":
   "Unknown tool: projects_get_current"}`. `projects` (`projects_list`) works and returns the 4 live
   projects. Hardcoded argparse defaults (`proj-1794856994989-n33zpu` / `.../rig-enhanced-agent-ops`)
   compound this: a caller who omits the target silently queries the WRONG project.
2. **Optimistic `ok:true` on semantic refusal.** `_mcp_call` returns `{"ok": not res.get("isError", False), ...}`.
   `agents_spawned_list` under a non-AgentsRoom-launched process returns a text refusal
   ("...the desktop cannot tell which runs are yours") WITHOUT `isError` → wrapper reports `ok:true`.
3. **45s tools/call timeout + single-format parsing.** Native spawn confirmation window is 210s; a
   45s client timeout yields a `requests.Timeout` with an UNKNOWN outcome (the spawn may have been
   confirmed). Also `_mcp_call` only parses SSE lines starting `"data: "` and takes the FIRST one:
   a plain-JSON response body falls through to `{"ok": False, "error": "empty_response"}`, and a
   non-first `data:` line (e.g. a preceding notification) can be returned as the response.

## Exact patch (smallest compatible repair; python3 stdlib only, no new deps)

Rewrite `/Users/rig128gb/Developer/rig-capabilities/capabilities/commands/agentsroom-ctl` as the
canonical unit; keep the CLI surface (`status`, `projects`, `teams`, `backlog`, `live`) and add only
what the acceptance contract needs (`dispatch`/`stop` stubs stay behind the ownership gate below).

1. **Transport `_mcp_request(session, body)`** — initialize once per invocation (retain
   `Mcp-Session-Id`), then `tools/call`. Parse BOTH observed formats: `Content-Type: application/json`
   → whole body is the JSON-RPC response; `text/event-stream` → concatenate `data:` lines and select
   the response whose `id` matches the request (fall back to the last complete data object; a
   `notifications/*` object is never treated as the response).
2. **Structured envelope, never an optimistic boolean.** `classify(response)` returns
   `{ok, state, data|text, error}` with `state` ∈
   - `ok` — JSON-RPC `result` present, no refusal marker, payload shape checked (e.g. `projects_list`
     must contain a project list/array). `ok:true` ONLY here.
   - `refused` — `isError:true` OR text matches the observed refusal grammar (`refused:`,
     `Unknown tool:`, `does not exist`, `cannot tell which runs are yours`, `declined`).
   - `invalid_response` — JSON-RPC `error` object, unparseable body, or `empty_response`.
   - `transport_error` — connection refused / non-2xx / protocol failure (sanitized).
   - `timeout_unknown` — `requests.Timeout` on a non-idempotent call (`agents_spawn`, sends):
     echoes tool + sanitized args + request id and NEVER auto-retries; recovery only via
     reconciliation (`agents_spawned_list`/`agents_spawned_get` matched on a prompt marker and an
     idempotency key) before any resend. A replayed attempt with a known key → explicit
     `duplicate_rejected`.
   Exit codes: 0 ok, 1 tool/refused, 2 usage/invalid input, 3 project validation failure,
   4 ownership refusal, 5 transport, 6 timeout_unknown.
3. **`status` via `projects_list` identity validation.** Require `--project-id` AND `--project-path`
   (or `AR_PROJECT_ID`/`AR_PROJECT_PATH` env) — argparse defaults REMOVED. Exit 0 only when the
   returned project list contains an entry with matching `id` AND matching `path` (print the native
   `name` as the identity receipt). Mismatch → exit 3 `project_mismatch`; unknown id → exit 3
   `project_invalid`; missing args → exit 2. NEVER fall back to a default project (acceptance
   contract: "A deliberately invalid project must fail visibly and must not fall back to the default").
4. **Ownership gate before any dispatch.** `dispatch` first calls `agents_spawned_list`; if it comes
   back `refused` (no `AGENTSROOM_AGENT_ID` provenance), the adapter refuses to spawn
   (exit 4, reason `not_agentsroom_owner`) — native owner identity must come from an
   AgentsRoom-launched console, never from a caller-supplied/forged id. No nested fleet launch, no
   automatic dispatch until owner + stop controls are verified.
5. **Stop control honesty.** There is NO generic single-worker interrupt API (only `team_cancel_run`,
   `commands_stop`). `stop` therefore: (a) sends `agents_send` "stop request" text (best effort,
   documented as non-interrupting), (b) offers `agents_close --force` only behind an explicit
   operator flag with the caveat recorded in the receipt. Never claims interruption it cannot do.
6. **Secret hygiene.** `_redact()` scrubs the bearer token and any `--mcp-token` value from every
   echoed error/output. Never print tokens to stdout/stderr.

## Test plan — `capabilities/commands/tests/test_agentsroom_ctl.py` (unittest + mock, offline)

The HTTP/MCP layer is behind `_mcp_request`, so tests stub it; each test names the defect it regresses.

- T1 removed-tool drift: server returns `{"error":{"code":-32601,"message":"Unknown tool: projects_get_current"}}`
  → `status` exits 1, state `refused`/`invalid_response`, NEVER `ok:true`; assert the adapter never
  emits a `projects_get_current` request at all.
- T2 refusal without isError: `tools/call` result = `{content:[{type:"text",text:"agents_spawned_list
  refused: this process was started without AGENTSROOM_AGENT_ID, so the desktop cannot tell which runs
  are yours."}]}` (no `isError`) → envelope `ok:false, state:"refused"`, exit 4 on the dispatch path.
- T3 wrong/invalid project: mocked `projects_list` returns id X/path Y.
  - invoke with id X'/path Y → exit 3 `project_mismatch`;
  - unknown id Z → exit 3 `project_invalid`;
  - omit `--project-id` → exit 2 (usage), and NO default project is contacted;
  - matching id+path → exit 0 with the native project name in the JSON receipt.
- T4 JSON vs SSE parity: identical `result` delivered (a) as `application/json` body and (b) as
  `text/event-stream` with a leading `notifications/initialized` data line + the response data line →
  byte-identical envelopes; a body with no `data:` line must NOT yield `empty_response`.
- T5 ambiguous timeout: mock raises `requests.Timeout` during `agents_spawn` → `timeout_unknown`
  envelope echoing tool+sanitized args, zero automatic resend (assert call count == 1); a reconcile
  step returning a run whose prompt carries the idempotency marker resolves it, and a second attempt
  with the same idempotency key is `duplicate_rejected`.
- T6 secret redaction: transport error text embedding the token value → output contains
  `[REDACTED]`, never the token.

Live post-install smoke (real app, real MCP endpoint, receipts retained): `projects` returns the 4
known projects incl. `proj-1794869849823-9nubcx`; `status` with `proj-1794869849823-9nubcx` +
`/Users/rig128gb/Developer/rig-capabilities` exits 0 with the project name; `status` with a
deliberately wrong path exits 3; `live`/`backlog` remain usable reads.

## Install + rollback (only after gate clears and reviewer passes)

1. `capability_add` the unit into `capabilities/commands/agentsroom-ctl` (git-versioned canonical).
2. Backup `cp /Users/rig128gb/.rig/bin/agentsroom-ctl{,.bak-69e25e2a}` (preimage hash verified first).
3. Distribute through the canonical capability mechanism (`capability_install` target resolved from
   its live schema at implementation time — the installed location is `~/.rig/bin`, which is not a
   harness root; do not invent a route: if the mechanism cannot target it, stop and report).
4. Re-run T1–T6 against the installed file + the live smoke; independent reviewer (read-only)
   inspects the diff and re-runs the tests before the live claim.
5. Rollback: restore ONLY the managed artifact, ONLY if its current hash matches what was installed.

## Boundaries carried forward

No writes to `/Users/rig128gb/Developer/aside-rig-os` (busy design agent) or
`capabilities/harnesses/autark-workforce` (other chat's unit). No Temporal/launchd changes, no
credential changes, no nested fleet launch before owner/stop verification, no touching existing
Aside design jobs. Unrelated dirty files in the working tree are preserved untouched.
