#!/usr/bin/env bash
# Copy everything the Pi needs (code, weights, DINOv2 cache, static site) from this laptop to the Pi.
#   edge/sync_to_pi.sh                 # default target berry@jmalpi.local
#   edge/sync_to_pi.sh berry@172.20.10.4
# Build the static site first:  (cd web && npm run build:static)   -> web/out
set -euo pipefail
PI="${1:-berry@jmalpi.local}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="coasteye"

echo "-> $PI:~/$DEST"
ssh "$PI" "mkdir -p ~/$DEST/models/weights ~/$DEST/edge/export ~/$DEST/web/public/data ~/.cache/torch/hub/checkpoints"

# code + weights (the Pi never trains, so no datasets)
rsync -az --info=progress2 "$ROOT/models/"*.py "$PI:~/$DEST/models/"
rsync -az --info=progress2 "$ROOT/models/weights/coast_head.pt" "$ROOT/models/weights/litter_yolo26s-seg.pt" \
      "$ROOT/models/weights/"*_metrics.json "$PI:~/$DEST/models/weights/"
rsync -az --info=progress2 --exclude captures --exclude export "$ROOT/edge/" "$PI:~/$DEST/edge/"
if [ -d "$ROOT/edge/export/litter_yolo26s-seg_ncnn_model" ]; then
  rsync -az --info=progress2 "$ROOT/edge/export/litter_yolo26s-seg_ncnn_model" "$PI:~/$DEST/edge/export/"
fi

# replay frames (the 30 test tiles) and the static site, if built
rsync -az --info=progress2 "$ROOT/web/public/data/drone" "$PI:~/$DEST/web/public/data/"
if [ -d "$ROOT/web/out" ]; then rsync -az --delete --info=progress2 "$ROOT/web/out/" "$PI:~/$DEST/web/out/"; fi

# DINOv2 code + weights, so the Pi never needs the internet for torch.hub
rsync -az --info=progress2 "$HOME/.cache/torch/hub/facebookresearch_dinov2_main" "$PI:~/.cache/torch/hub/"
rsync -az --info=progress2 "$HOME/.cache/torch/hub/checkpoints/dinov2_vits14_pretrain.pth" "$PI:~/.cache/torch/hub/checkpoints/"
[ -f "$HOME/.cache/torch/hub/trusted_list" ] && rsync -az "$HOME/.cache/torch/hub/trusted_list" "$PI:~/.cache/torch/hub/"

echo "done. On the Pi:  cd ~/$DEST/edge && ~/coasteye-venv/bin/python coasteye_edge.py --camera 0 --replay ../web/public/data/drone --pi --site ../web/out"
