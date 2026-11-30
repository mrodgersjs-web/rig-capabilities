# AgentsRoom Routing
## Commands
Dispatch:  python3 /Users/rig128gb/.rig/agentsroom-routing/scripts/ar_dispatch.py route --source {autark|paperclip|hermes} --title "<t>" --detail-file <path> [--repo <abs>] [--type feature|bug|refactor|chore]
Status:    python3 /Users/rig128gb/.rig/agentsroom-routing/scripts/ar_dispatch.py status
Tests:     cd /Users/rig128gb/.rig/agentsroom-routing && python3 -m unittest discover -s tests -v
Gate:      bash /Users/rig128gb/.rig/agentsroom-routing/bin/run_gate.sh
Exit codes: 0 ok · 1 usage · 2 agentsroom-unreachable/config · 3 refused · 4 not-found
## Layout & rules
scripts/ talks MCP (POST-only, loopback); routes.json owns destinations; never write ~/.agentsroom; receipts go to state/ (gitignored); created tickets stay todo unless Mike moves them.

This lane is Gate-D neutral: creating tickets is reversible interior work; starting agents, sending outward, and closing remain Mike's.
