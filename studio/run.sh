#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
mkdir -p .work .data
if ! [ -x .venv/bin/python ]; then
  command -v uv >/dev/null || { echo 'Установите uv (https://docs.astral.sh/uv/)'; exit 1; }
  uv venv --python 3.11 .venv
fi
if ! cmp -s .work/deps.python requirements.txt || ! .venv/bin/python -c 'import fastapi, openai, uvicorn' 2>/dev/null; then
  uv pip install --python .venv/bin/python -r requirements.txt
  cp requirements.txt .work/deps.python
fi
if ! [ -x node_modules/.bin/vite ] || ! cmp -s .work/deps.node package-lock.json; then
  npm ci --no-fund --no-audit
  cp package-lock.json .work/deps.node
fi
if ! [ -f dist/index.html ] || [ -n "$(find src public index.html package-lock.json tsconfig.json -newer dist/index.html -print -quit)" ]; then
  npm run build
fi
export PYTHONUNBUFFERED=1
exec .venv/bin/python -m uvicorn server.main:app --no-access-log --no-proxy-headers --host 127.0.0.1 --port "${STUDIO_PORT:-8137}"
