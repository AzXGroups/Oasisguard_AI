#!/usr/bin/env bash
set -euo pipefail

# OasisGuard AI v0.7.1 — Standalone Linux Streamlit Frontend Launcher (for split-service deployments)

export PYTHONPATH="${PYTHONPATH:-/app/src:/app/backend}"
PORT_NUM="${PORT:-8501}"

if [ -z "${OASISGUARD_API_URL:-}" ]; then
  echo "[oasisguard] WARNING: OASISGUARD_API_URL not set; defaulting to http://127.0.0.1:8000" >&2
  export OASISGUARD_API_URL="http://127.0.0.1:8000"
fi

exec python -m streamlit run /app/app.py \
  --server.address 0.0.0.0 \
  --server.port "${PORT_NUM}" \
  --server.headless true \
  --server.enableCORS false \
  --server.enableXsrfProtection true \
  --browser.gatherUsageStats false
