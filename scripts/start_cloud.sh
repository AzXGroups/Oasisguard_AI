#!/usr/bin/env bash
set -euo pipefail

# OasisGuard AI v0.7.1 — Single-Container Linux Cloud Launcher
# Runs FastAPI privately on 127.0.0.1 (never exposed publicly) and Streamlit on 0.0.0.0:$PORT.

export PYTHONPATH="/app/src:/app/backend"
export NO_PROXY="127.0.0.1,localhost,::1${NO_PROXY:+,$NO_PROXY}"
export no_proxy="$NO_PROXY"

BACKEND_PORT="${OASISGUARD_BACKEND_PORT:-8000}"
FRONTEND_PORT="${PORT:-8501}"
export OASISGUARD_API_URL="http://127.0.0.1:${BACKEND_PORT}"
export OASISGUARD_PUBLIC_DEMO_MODE="${OASISGUARD_PUBLIC_DEMO_MODE:-true}"
export OASISGUARD_DATABASE_PATH="${OASISGUARD_DATABASE_PATH:-/tmp/oasisguard_demo.db}"

# Auto-generate an ephemeral per-container server-to-server token if not explicitly supplied.
if [ -z "${OASISGUARD_INTERNAL_API_TOKEN:-}" ]; then
  OASISGUARD_INTERNAL_API_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
  export OASISGUARD_INTERNAL_API_TOKEN
fi

cleanup() {
  if [ -n "${BACKEND_PID:-}" ] && kill -0 "$BACKEND_PID" 2>/dev/null; then
    kill "$BACKEND_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

echo "[oasisguard] Starting private FastAPI backend on 127.0.0.1:${BACKEND_PORT}..."
python -m uvicorn app.main:create_app \
  --factory \
  --app-dir /app/backend \
  --host 127.0.0.1 \
  --port "${BACKEND_PORT}" \
  --log-level info &
BACKEND_PID=$!

# Wait for backend health check before exposing Streamlit
ready=0
for _ in $(seq 1 30); do
  if python -c "import requests; s=requests.Session(); s.trust_env=False; r=s.get('http://127.0.0.1:${BACKEND_PORT}/api/v1/health', timeout=2); exit(0 if r.status_code==200 else 1)" 2>/dev/null; then
    ready=1
    break
  fi
  sleep 1
done

if [ "$ready" -ne 1 ]; then
  echo "[oasisguard] ERROR: FastAPI backend failed health check on 127.0.0.1:${BACKEND_PORT}." >&2
  exit 1
fi

echo "[oasisguard] FastAPI healthy. Launching Streamlit on 0.0.0.0:${FRONTEND_PORT}..."
exec python -m streamlit run /app/app.py \
  --server.address 0.0.0.0 \
  --server.port "${FRONTEND_PORT}" \
  --server.headless true \
  --server.enableCORS false \
  --server.enableXsrfProtection true \
  --browser.gatherUsageStats false
