#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  if command -v uv >/dev/null; then
    uv venv --python 3.11 .venv && uv pip install -r requirements.txt
  else
    python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt
  fi
fi
[ -d node_modules ] || npm ci --no-fund --no-audit
npm run build
exec .venv/bin/python -m uvicorn studio.api:create_app --factory --host 127.0.0.1 --port "${PORT:-8765}" --no-access-log
