#!/usr/bin/env bash
# Run the authors' code unchanged (third_party/detect-pretrain-code) as the reproduction reference.
#   bash scripts/run_official.sh [TARGET] [REF] [LENGTH...]
# Output: results/official/<target>_<ref>/input/auc.txt (+ auc.png)
set -euo pipefail
cd "$(dirname "$0")/.."
TARGET=${1:-EleutherAI/pythia-2.8b}
REF=${2:-EleutherAI/pythia-70m}
shift $(( $# > 2 ? 2 : $# )) || true
LENGTHS=${*:-32 64 128 256}
PY="$PWD/.venv/bin/python"

for L in $LENGTHS; do
  OUT="$PWD/results/official/wikimia$L"
  echo "[official] $TARGET vs $REF, WikiMIA-$L -> $OUT"
  (cd third_party/detect-pretrain-code && "$PY" src/run.py \
      --target_model "$TARGET" --ref_model "$REF" \
      --data swj0419/WikiMIA --length "$L" --output_dir "$OUT")
done
