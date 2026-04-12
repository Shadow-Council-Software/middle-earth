#!/usr/bin/env bash
# Prints exact commands to see GZDoom position/yaw flow into MIDDLE-EARTH (FPS slot).
# Prereqs: brew install --cask gzdoom; pip install -e . from repo root; legal IWAD path.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PK3="${ROOT}/integrations/gzdoom_me_bridge/middle_earth_bridge.pk3"
LOG="${TMPDIR:-/tmp}/me_gzdoom.log"

if [[ ! -f "$PK3" ]]; then
  echo "Build PK3 first: ${ROOT}/integrations/gzdoom_me_bridge/scripts/build_pk3.sh" >&2
  exit 1
fi

cat <<EOF
=== Middle-Earth + GZDoom (see inputs in bridge terminal) ===

Terminal A — server:
  cd ${ROOT} && middle-earth-server server --host 127.0.0.1 --port 8765

Terminal B — GZDoom (set DOOMWAD to your IWAD):
  gzdoom -iwad "\$DOOMWAD" -file "${PK3}" +logfile ${LOG}

Terminal C — bridge (trace on by default; use --no-trace-inputs to reduce noise):
  cd ${ROOT} && PYTHONPATH=src python3 integrations/bridge/me_gzdoom_bridge.py \\
    --log-file ${LOG} --client-id gzdoom-p1 --team alpha --role FPS \\
    --min-x 0 --max-x 4096 --min-y 0 --max-y 4096

Optional fourth client (RTS) — e.g. Python REPL:
  PYTHONPATH=src python3 integrations/bridge/me_rts_repl.py --client-id repl-rts --team beta

Hub smoke (no GZDoom):
  PYTHONPATH=src python3 ${ROOT}/scripts/smoke_hub_two_clients.py

EOF
