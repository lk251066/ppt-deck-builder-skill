#!/usr/bin/env bash
set -euo pipefail

if [[ "${1:-}" == "--help" ]] || [[ "${1:-}" == "-h" ]]; then
  echo "Usage: package_image_deck.sh <images_dir> <output.pptx> [plan.json]"
  echo "If plan.json is provided, the script validates that all expected slide images exist first."
  exit 0
fi

if [[ $# -lt 2 ]]; then
  echo "Usage: package_image_deck.sh <images_dir> <output.pptx> [plan.json]"
  exit 1
fi

INDIR="$1"
OUTFILE="$2"
PLAN="${3:-}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PACKAGER="$SCRIPT_DIR/build_pptx_from_images.py"
ARGS=(--indir "$INDIR" --out "$OUTFILE")
if [[ -n "$PLAN" ]]; then
  ARGS+=(--plan "$PLAN")
fi
python3 "$PACKAGER" "${ARGS[@]}"
