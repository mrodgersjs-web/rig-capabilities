#!/bin/bash
# install-daemon.sh — Safe installer for com.jakebrain.daemon launchd service.
#
# Defaults to --dry-run (NEVER modifies ~/Library/LaunchAgents or launchd without --yes).
# With --yes: validates plist, copies to ~/Library/LaunchAgents/, appends audit record
# to ~/.rig/live/control-plane/council/actions.jsonl, and prints the exact
# `launchctl bootstrap` command for operator execution.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLIST_SRC="${SCRIPT_DIR}/com.jakebrain.daemon.plist"
LAUNCH_AGENTS_DIR="${LAUNCH_AGENTS_DIR:-$HOME/Library/LaunchAgents}"
PLIST_DEST="${LAUNCH_AGENTS_DIR}/com.jakebrain.daemon.plist"
LOG_DIR="${JAKEBRAIN_LOG_DIR:-/Users/rig128gb/.aside/u/0/data/jakebrain/logs}"
COUNCIL_ACTIONS_LOG="${COUNCIL_ACTIONS_LOG:-$HOME/.rig/live/control-plane/council/actions.jsonl}"

DRY_RUN=1
JSON_MODE=0

while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run)
      DRY_RUN=1
      ;;
    --yes)
      DRY_RUN=0
      ;;
    --json)
      JSON_MODE=1
      ;;
    -h|--help)
      echo "Usage: install-daemon.sh [--dry-run | --yes] [--json]"
      exit 0
      ;;
    *)
      echo "install-daemon.sh: unknown option '$1' (use --dry-run, --yes, or --json)" >&2
      exit 1
      ;;
  esac
  shift
done

if [ ! -f "$PLIST_SRC" ]; then
  echo "install-daemon.sh: plist missing at $PLIST_SRC" >&2
  exit 2
fi

/usr/bin/plutil -lint "$PLIST_SRC" >/dev/null

UID_NUM="$(id -u)"
BOOTSTRAP_CMD="launchctl bootstrap gui/${UID_NUM} \"${PLIST_DEST}\""

PY_SYS=(/usr/bin/env -u PYTHONHOME -u PYTHONPATH /usr/bin/python3)

if [ "$DRY_RUN" -eq 1 ]; then
  if [ "$JSON_MODE" -eq 1 ]; then
    "${PY_SYS[@]}" -c '
import json, sys
print(json.dumps({
    "ok": True,
    "dry_run": True,
    "label": "com.jakebrain.daemon",
    "plist_source": sys.argv[1],
    "plist_dest": sys.argv[2],
    "log_dir": sys.argv[3],
    "audit_log": sys.argv[4],
    "bootstrap_cmd": sys.argv[5],
    "note": "Dry-run only. Re-run with --yes to stage plist into LaunchAgents and log action."
}, indent=2))
' "$PLIST_SRC" "$PLIST_DEST" "$LOG_DIR" "$COUNCIL_ACTIONS_LOG" "$BOOTSTRAP_CMD"
  else
    echo "[DRY-RUN] Validated plist: $PLIST_SRC"
    echo "[DRY-RUN] Would ensure log dir: $LOG_DIR"
    echo "[DRY-RUN] Would copy plist to: $PLIST_DEST"
    echo "[DRY-RUN] Would append audit entry to: $COUNCIL_ACTIONS_LOG"
    echo "[DRY-RUN] Exact command after --yes: $BOOTSTRAP_CMD"
  fi
  exit 0
fi

mkdir -p "$LOG_DIR"
mkdir -p "$LAUNCH_AGENTS_DIR"
mkdir -p "$(dirname "$COUNCIL_ACTIONS_LOG")"

cp -f "$PLIST_SRC" "$PLIST_DEST"
chmod 0644 "$PLIST_DEST"
/usr/bin/plutil -lint "$PLIST_DEST" >/dev/null

"${PY_SYS[@]}" -c '
import datetime, json, sys
entry = {
    "ts": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
    "actor": "jakebrain/install-daemon.sh",
    "action": "stage_launch_agent_plist",
    "label": "com.jakebrain.daemon",
    "plist_source": sys.argv[1],
    "plist_dest": sys.argv[2],
    "launchd_loaded": False,
    "bootstrap_cmd": sys.argv[3],
}
with open(sys.argv[4], "a", encoding="utf-8") as fh:
    fh.write(json.dumps(entry, sort_keys=True) + "\n")
' "$PLIST_SRC" "$PLIST_DEST" "$BOOTSTRAP_CMD" "$COUNCIL_ACTIONS_LOG"

if [ "$JSON_MODE" -eq 1 ]; then
  "${PY_SYS[@]}" -c '
import json, sys
print(json.dumps({
    "ok": True,
    "dry_run": False,
    "installed_plist": sys.argv[1],
    "audit_logged_to": sys.argv[2],
    "bootstrap_cmd": sys.argv[3]
}, indent=2))
' "$PLIST_DEST" "$COUNCIL_ACTIONS_LOG" "$BOOTSTRAP_CMD"
else
  echo "Installed plist to: $PLIST_DEST"
  echo "Logged action to:   $COUNCIL_ACTIONS_LOG"
  echo "To load into launchd, run:"
  echo "  $BOOTSTRAP_CMD"
fi
