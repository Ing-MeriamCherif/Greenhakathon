#!/usr/bin/env bash
# Try the whole edge setup on this laptop, CPU only and pinned to 4 cores (roughly the Pi's shape):
# one process serves the console and the live API at http://localhost:8000/console  ->  "Live · Pi" tab.
#   edge/demo_local.sh            # replay of the 30 test frames only
#   edge/demo_local.sh 2          # + webcam /dev/video2 (switch with the Camera button)
# Needs the static site: (cd web && npm run build:static). Stops by itself after 1 hour; Ctrl+C to stop sooner.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/edge"
CAM=(); [ $# -ge 1 ] && CAM=(--camera "$1")
exec timeout 3600 taskset -c 0-3 "$ROOT/.venv/bin/python" coasteye_edge.py "${CAM[@]}" \
  --replay ../web/public/data/drone --interval 5 --device cpu --threads 4 --coast-every 3 --site ../web/out --port 8000
