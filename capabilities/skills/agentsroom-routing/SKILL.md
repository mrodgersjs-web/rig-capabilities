---
name: agentsroom-routing
outcome: "every RIG coding/heavy-build job from Autark, Paperclip and Hermes lands as a todo ticket on one AgentsRoom board within seconds, with a receipt; no agent auto-started, no spend"
done_when:
  - "cmd:cd ~/.rig/agentsroom-routing && python3 -m unittest discover -s tests -q"
  - "cmd:cd ~/.rig/agentsroom-routing && bash bin/run_gate.sh >/dev/null && echo GATE_OK"
  - "file:/Users/rig128gb/.rig/agentsroom-routing/routes.json"
great_example: "gate prints sources_ok [autark, hermes, paperclip] and marker lines for all three producer docs while GET /v1/backlog shows the smoke cards status=todo"
quality_floor: "0.85"
compatibility: "stdlib-only python3; runs on rig128gb where the AgentsRoom desktop app exposes its loopback MCP host. Producers call it over local shell (Autark bridge) or ssh."
description: Deterministic dispatcher filing AgentsRoom backlog tickets for coding/heavy-build jobs coming from Autark bots, Paperclip tickets and Hermes workers. Use when a lane must hand off repo work to AgentsRoom, when asked 'where did this build job go', when routes change (edit routes.json only), or when verifying the board entry-point wiring (bash bin/run_gate.sh).
---

# agentsroom-routing

One-way routing: Autark | Paperclip | Hermes -> AgentsRoom backlog (status todo, Gate-D neutral).

## Use
    python3 ~/.rig/agentsroom-routing/scripts/ar_dispatch.py route --source {autark|paperclip|hermes} --title "<t>" --detail-file <f> [--repo <abs>] [--project-key <k>] [--type feature|bug|refactor|chore|docs|style|perf|test|security]
    python3 ~/.rig/agentsroom-routing/scripts/ar_dispatch.py status

Exit codes: 0 ok · 1 usage · 2 unreachable/config · 3 refused/surface-empty · 4 not-found.

## Destinations (data, not code)
`routes.json`: autark→Autark RIG — Build & Integration (/Users/rig128gb/Developer/rig-capabilities); hermes→RIG OMP + Prime (~/.rig/agentsroom-workspaces/rig-omp-prime); paperclip→rig-robonuggets-ops (/Users/rig128gb/Developer/rig-enhanced-agent-ops). No dedicated paperclip project exists yet — Mike may retarget by editing this file only.

## Mechanics
MCP streamable-HTTP POST to `http://127.0.0.1:<mcp-port>/mcp/app?AR_PROJECT_ID=<id>&AR_PROJECT_PATH=<abs>` (port + machine-session bearer read per call; measured 2026-11-30: without the two query params tools/list answers 0 tools, with them 199 incl backlog_create). Independent read-back: loopback read API (`~/.agentsroom/local-api.json`). Producer registration: marker-delimited blocks in autark-bots INTERFACE.md, rig256gb paperclip AGENTS.md, rig256gb hermes-agent AGENTS.md (backups in state/producers.bak/). BLUEPRINT.md beside this file records the architecture (the-architect validated).
