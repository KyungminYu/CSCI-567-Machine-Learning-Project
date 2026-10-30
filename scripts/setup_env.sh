#!/usr/bin/env bash
# One-shot environment setup. Run from the repo root after cloning:
#   bash scripts/setup_env.sh
# Creates ./.venv (Python 3.11), installs deps + this package in editable mode,
# and pulls the official repo submodule. Re-running is safe.
set -euo pipefail
cd "$(dirname "$0")/.."

PY_VERSION=3.11
VENV=.venv

git submodule update --init --recursive

if [ -x "$VENV/bin/python" ]; then
  echo "[setup] reusing existing $VENV ($("$VENV/bin/python" --version))"
elif command -v uv >/dev/null 2>&1; then
  echo "[setup] creating $VENV with uv"
  uv venv --python "$PY_VERSION" "$VENV"
elif command -v conda >/dev/null 2>&1; then
  echo "[setup] creating $VENV with conda"
  conda create -y -p "$VENV" "python=$PY_VERSION" pip
elif command -v "python$PY_VERSION" >/dev/null 2>&1; then
  echo "[setup] creating $VENV with python$PY_VERSION -m venv"
  "python$PY_VERSION" -m venv "$VENV"
else
  echo "[setup] need one of: uv, conda, or python$PY_VERSION on PATH" >&2
  exit 1
fi

if command -v uv >/dev/null 2>&1; then
  uv pip install --python "$VENV/bin/python" -r requirements.txt -e .
else
  "$VENV/bin/python" -m pip install --upgrade pip
  "$VENV/bin/python" -m pip install -r requirements.txt -e .
fi

"$VENV/bin/python" - <<'EOF'
import torch
dev = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
print(f"[setup] torch {torch.__version__}, device={dev}")
EOF
echo "[setup] done. Activate with: source $VENV/bin/activate"
