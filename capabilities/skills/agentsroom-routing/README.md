# AgentsRoom Routing (ar-dispatch)
Deterministic dispatcher: coding/heavy-build jobs from Autark, Paperclip and Hermes land as AgentsRoom backlog tickets.

Dispatch one job:
    python3 /Users/rig128gb/.rig/agentsroom-routing/scripts/ar_dispatch.py route --source {autark|paperclip|hermes} --title "<t>" --detail-file <path> [--repo <abs>] [--project-key <key>] [--type feature|bug|refactor|chore|docs|style|perf|test|security]
Status + receipts tail:
    python3 /Users/rig128gb/.rig/agentsroom-routing/scripts/ar_dispatch.py status
Tests: cd this dir && python3 -m unittest discover -s tests -v
Gate: bash bin/run_gate.sh
Exit codes: 0 ok · 1 usage · 2 unreachable/config · 3 refused/surface-empty · 4 not-found
Destinations: routes.json (data, not code). status=todo ⇒ no agent auto-started (Gate-D neutral).
