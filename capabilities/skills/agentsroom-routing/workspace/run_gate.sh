#!/usr/bin/env bash
set -e
cd /Users/rig128gb/.rig/agentsroom-routing
D=$(mktemp -d); printf 'smoke job body\n' > $D/d.txt
for S in autark hermes paperclip; do
  python3 scripts/ar_dispatch.py route --source $S --title "[routing-smoke] $S probe 2026-11-30" --detail-file $D/d.txt || true
done
TOK=$(python3 -c 'import json,os;print(json.load(open(os.path.expanduser("~/.agentsroom/local-api.json")))["token"])')
PORT=$(python3 -c 'import json,os;print(json.load(open(os.path.expanduser("~/.agentsroom/local-api.json")))["port"])')
for P in /Users/rig128gb/Developer/rig-capabilities /Users/rig128gb/.rig/agentsroom-workspaces/rig-omp-prime /Users/rig128gb/Developer/rig-enhanced-agent-ops; do
  curl -sf -H "Authorization: Bearer $TOK" "http://127.0.0.1:$PORT/v1/backlog?project=$P&limit=50" | grep -q 'routing-smoke'; done
python3 -c "import json;rs=[json.loads(l) for l in open('state/receipts.jsonl')];src=sorted({r['source'] for r in rs if r['exit_code']==0});assert src==['autark','hermes','paperclip'],src;print('sources_ok',json.dumps(src))"
test $(grep -c 'ar_dispatch.py route --source' /Users/rig128gb/.aside/u/0/integrations/autark-bots/INTERFACE.md) -ge 1 && echo 'marker autark OK'
test $(ssh -o BatchMode=yes rig256gb 'grep -c "ar_dispatch.py route --source" /Users/rig256gb/Developer/paperclip/AGENTS.md') -ge 1 && echo 'marker paperclip OK'
test $(ssh -o BatchMode=yes rig256gb 'grep -c "ar_dispatch.py route --source" /Users/rig256gb/.rig/repos/hermes-agent/AGENTS.md') -ge 1 && echo 'marker hermes OK'
