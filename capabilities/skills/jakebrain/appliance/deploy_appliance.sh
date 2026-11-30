#!/usr/bin/env bash
# deploy_appliance.sh - Safe deployer for JakeBrain v30 Dedicated Cognitive Appliance.
#
# Defaults to --dry-run (NEVER touches remote hosts or launchd without --apply).
# With --apply --host rig48gb (or rig36gb):
#   1. Validates com.jakebrain.appliance.plist via plutil -lint.
#   2. Syncs skills/user/jakebrain/{architecture,appliance,runtime,rules,versions} via rsync to ~/.jakebrain-v30/.
#   3. Renders and installs ~/Library/LaunchAgents/com.jakebrain.appliance.plist on target host.
#   4. Reloads via launchctl bootout (waiting until fully unloaded to avoid EIO exit 5) + launchctl bootstrap gui/$(id -u).
#   5. Verifies live health via curl -fsS http://<host_ip>:18890/v1/brain/health.

set -euo pipefail
unset PYTHONHOME PYTHONPATH

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
PLIST_TEMPLATE="${SCRIPT_DIR}/com.jakebrain.appliance.plist"

MODE="dry-run"
TARGET_HOST="rig48gb"
PORT="18890"
PULSE_INTERVAL="300"
JSON_MODE=0

usage() {
  cat <<'EOF'
Usage: deploy_appliance.sh [--dry-run | --apply] [--host rig48gb|rig36gb|<ssh-host>] [--port 18890] [--pulse-interval 300] [--json]

Defaults:
  --dry-run          (print planned commands, lint plist, verify local tree; zero remote side effects)
  --host rig48gb     (primary appliance 192.168.68.62; also supports rig36gb 192.168.68.52)
  --port 18890
  --pulse-interval 300
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run)
      MODE="dry-run"
      ;;
    --apply)
      MODE="apply"
      ;;
    --host)
      shift
      if [ $# -eq 0 ]; then
        echo "deploy_appliance.sh: --host requires an argument" >&2
        exit 2
      fi
      TARGET_HOST="$1"
      ;;
    --port)
      shift
      PORT="${1:?--port requires a value}"
      ;;
    --pulse-interval)
      shift
      PULSE_INTERVAL="${1:?--pulse-interval requires a value}"
      ;;
    --json)
      JSON_MODE=1
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "deploy_appliance.sh: unknown option '$1'" >&2
      usage >&2
      exit 2
      ;;
  esac
  shift
done

# Resolve node profile
case "$TARGET_HOST" in
  rig48gb)
    SSH_USER="mikerodgers"
    HOST_IP="192.168.68.62"
    SSH_DEST="mikerodgers@192.168.68.62"
    REMOTE_HOME="/Users/mikerodgers"
    NODE_ROLE="PRIMARY"
    PEER_URL="http://192.168.68.52:18890"
    ;;
  rig36gb)
    SSH_USER="rig36gb"
    HOST_IP="192.168.68.52"
    SSH_DEST="rig36gb@192.168.68.52"
    REMOTE_HOME="/Users/rig36gb"
    NODE_ROLE="HOT_STANDBY"
    PEER_URL="http://192.168.68.62:18890"
    ;;
  *)
    SSH_USER="${USER}"
    HOST_IP="${TARGET_HOST#*@}"
    SSH_DEST="${TARGET_HOST}"
    REMOTE_HOME="/Users/${SSH_USER}"
    NODE_ROLE="LOCAL_APPLIANCE"
    PEER_URL=""
    ;;
esac

REMOTE_ROOT="${REMOTE_HOME}/.jakebrain-v30"
REMOTE_PLIST="${REMOTE_HOME}/Library/LaunchAgents/com.jakebrain.appliance.plist"
HEALTH_URL="http://${HOST_IP}:${PORT}/v1/brain/health"
SYNC_DIRS=(architecture appliance runtime rules versions)

# 1. Verify template plist and local directories
if [ ! -f "$PLIST_TEMPLATE" ]; then
  echo "deploy_appliance.sh: missing plist template at $PLIST_TEMPLATE" >&2
  exit 2
fi
/usr/bin/plutil -lint "$PLIST_TEMPLATE" >/dev/null

for d in "${SYNC_DIRS[@]}"; do
  if [ ! -d "${SKILL_ROOT}/${d}" ]; then
    echo "deploy_appliance.sh: missing required source directory ${SKILL_ROOT}/${d}" >&2
    exit 2
  fi
done

# Render host-specific plist into temp file and lint it
TMP_PLIST="$(mktemp /tmp/com.jakebrain.appliance.XXXXXX.plist)"
trap 'rm -f "$TMP_PLIST"' EXIT

sed \
  -e "s|/Users/mikerodgers|${REMOTE_HOME}|g" \
  -e "s|<string>18890</string>|<string>${PORT}</string>|g" \
  -e "s|<string>300</string>|<string>${PULSE_INTERVAL}</string>|g" \
  -e "s|<string>PRIMARY</string>|<string>${NODE_ROLE}</string>|g" \
  -e "s|<string>http://192.168.68.52:18890</string>|<string>${PEER_URL}</string>|g" \
  "$PLIST_TEMPLATE" > "$TMP_PLIST"

/usr/bin/plutil -lint "$TMP_PLIST" >/dev/null

RSYNC_SOURCES=()
for d in "${SYNC_DIRS[@]}"; do
  RSYNC_SOURCES+=("${SKILL_ROOT}/${d}")
done

RSYNC_CMD=(
  rsync -avz --delete
  --exclude '__pycache__'
  --exclude '*.pyc'
  --exclude '.DS_Store'
  "${RSYNC_SOURCES[@]}"
  "${SSH_DEST}:${REMOTE_ROOT}/"
)

if [ "$MODE" = "dry-run" ]; then
  if [ "$JSON_MODE" -eq 1 ]; then
    /usr/bin/python3 -c '
import json, sys
print(json.dumps({
    "ok": True,
    "mode": "dry-run",
    "target_host": sys.argv[1],
    "ssh_dest": sys.argv[2],
    "role": sys.argv[3],
    "peer_url": sys.argv[7],
    "remote_root": sys.argv[4],
    "remote_plist": sys.argv[5],
    "health_url": sys.argv[6],
    "sync_dirs": ["architecture", "appliance", "runtime", "rules", "versions"],
    "plist_lint": "OK",
    "note": "Dry-run only. Re-run with --apply --host <rig48gb|rig36gb> to deploy."
}, indent=2))
' "$TARGET_HOST" "$SSH_DEST" "$NODE_ROLE" "$REMOTE_ROOT" "$REMOTE_PLIST" "$HEALTH_URL" "$PEER_URL"
  else
    echo "[DRY-RUN] JakeBrain v30 Appliance Deployment Plan"
    echo "  Target host:  ${TARGET_HOST} (${SSH_DEST}, role=${NODE_ROLE})"
    echo "  Peer URL:     ${PEER_URL:-<none>}"
    echo "  Plist lint:   OK (${PLIST_TEMPLATE})"
    echo "  Remote root:  ${REMOTE_ROOT}"
    echo "  Remote plist: ${REMOTE_PLIST}"
    echo "  Step 1 (mkdir): ssh ${SSH_DEST} 'mkdir -p ${REMOTE_ROOT}/{data,logs} ${REMOTE_HOME}/Library/LaunchAgents'"
    echo "  Step 2 (rsync): ${RSYNC_CMD[*]}"
    echo "  Step 3 (plist): scp <rendered-plist> ${SSH_DEST}:${REMOTE_PLIST}"
    echo "  Step 4 (reload): ssh ${SSH_DEST} 'UID_NUM=\$(id -u); launchctl bootout gui/\${UID_NUM} ${REMOTE_PLIST} 2>/dev/null || true; for i in \$(seq 1 20); do launchctl print gui/\${UID_NUM}/com.jakebrain.appliance >/dev/null 2>&1 || break; sleep 0.5; done; launchctl bootstrap gui/\${UID_NUM} ${REMOTE_PLIST}'"
    echo "  Step 5 (verify): curl -fsS ${HEALTH_URL}"
    echo "[DRY-RUN] No remote changes performed. Pass --apply --host ${TARGET_HOST} to execute."
  fi
  exit 0
fi

# --apply execution path
echo "[APPLY] Deploying JakeBrain v30 Appliance to ${TARGET_HOST} (${SSH_DEST}, role=${NODE_ROLE})..."

AUDIT_LOG="${HOME}/.rig/live/control-plane/council/actions.jsonl"
mkdir -p "$(dirname "$AUDIT_LOG")"
/usr/bin/python3 -c '
import datetime, json, sys
entry = {
    "ts": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
    "actor": "deploy_appliance.sh",
    "kind": "launchd_apply",
    "detail": f"Deploy JakeBrain v30 appliance to {sys.argv[1]} ({sys.argv[2]}, role={sys.argv[3]}, plist={sys.argv[4]})",
    "undo": f"ssh {sys.argv[2]} \"launchctl bootout gui/$(id -u) {sys.argv[4]}\"",
}
with open(sys.argv[5], "a", encoding="utf-8") as fh:
    fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
' "$TARGET_HOST" "$SSH_DEST" "$NODE_ROLE" "$REMOTE_PLIST" "$AUDIT_LOG"

ssh -o BatchMode=yes -o ConnectTimeout=10 "$SSH_DEST" \
  "mkdir -p '${REMOTE_ROOT}/data' '${REMOTE_ROOT}/logs' '${REMOTE_HOME}/Library/LaunchAgents'"

"${RSYNC_CMD[@]}"

scp -o BatchMode=yes -o ConnectTimeout=10 "$TMP_PLIST" "${SSH_DEST}:${REMOTE_PLIST}"

ssh -o BatchMode=yes -o ConnectTimeout=10 "$SSH_DEST" bash -s -- "$REMOTE_PLIST" <<'REMOTE_SH'
set -euo pipefail
PLIST_PATH="$1"
UID_NUM="$(id -u)"
DOMAIN="gui/${UID_NUM}"
SERVICE="${DOMAIN}/com.jakebrain.appliance"

chmod 0644 "$PLIST_PATH"
/usr/bin/plutil -lint "$PLIST_PATH" >/dev/null

# Bootout existing job if present and WAIT until completely unloaded to avoid EIO exit 5
launchctl bootout "$DOMAIN" "$PLIST_PATH" >/dev/null 2>&1 || launchctl bootout "$SERVICE" >/dev/null 2>&1 || true
for _ in $(seq 1 30); do
  if ! launchctl print "$SERVICE" >/dev/null 2>&1; then
    break
  fi
  sleep 0.5
done

launchctl bootstrap "$DOMAIN" "$PLIST_PATH"
launchctl kickstart -k "$SERVICE" >/dev/null 2>&1 || true
REMOTE_SH

echo "[APPLY] Verifying health endpoint: ${HEALTH_URL}"
HEALTH_OK=0
for _ in $(seq 1 15); do
  if HEALTH_OUT="$(curl -fsS --max-time 3 "$HEALTH_URL" 2>/dev/null)"; then
    HEALTH_OK=1
    echo "$HEALTH_OUT"
    break
  fi
  sleep 1
done

if [ "$HEALTH_OK" -ne 1 ]; then
  echo "deploy_appliance.sh: health check failed for ${HEALTH_URL}" >&2
  exit 1
fi

echo "[APPLY] Deployment to ${TARGET_HOST} verified healthy."
