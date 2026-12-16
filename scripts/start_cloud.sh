#!/usr/bin/env bash
set -euo pipefail

# OasisGuard AI v0.8.0 — Single-Container Linux Cloud Launcher
# Default (OASISGUARD_UI_MODE=pwa): FastAPI serves both the responsive bilingual PWA (/) and /api/v1/* on 0.0.0.0:$PORT.
# Legacy  (OASISGUARD_UI_MODE=streamlit): FastAPI binds privately to 127.0.0.1:$OASISGUARD_BACKEND_PORT; Streamlit serves $PORT.

export PYTHONPATH="/app/src:/app/backend"
export NO_PROXY="127.0.0.1,localhost,::1${NO_PROXY:+,$NO_PROXY}"
export no_proxy="$NO_PROXY"

UI_MODE="$(printf '%s' "${OASISGUARD_UI_MODE:-pwa}" | tr '[:upper:]' '[:lower:]')"
PUBLIC_PORT="${PORT:-8000}"
BACKEND_PORT="${OASISGUARD_BACKEND_PORT:-8000}"
export OASISGUARD_PUBLIC_DEMO_MODE="${OASISGUARD_PUBLIC_DEMO_MODE:-true}"
export OASISGUARD_DATABASE_PATH="${OASISGUARD_DATABASE_PATH:-/tmp/oasisguard_demo.db}"

# Auto-generate ephemeral per-container server-side secrets if not explicitly supplied.
if [ -z "${OASISGUARD_INTERNAL_API_TOKEN:-}" ]; then
  OASISGUARD_INTERNAL_API_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
  export OASISGUARD_INTERNAL_API_TOKEN
fi
if [ -z "${OASISGUARD_SESSION_SECRET:-}" ]; then
  OASISGUARD_SESSION_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
  export OASISGUARD_SESSION_SECRET
fi

if [ "$UI_MODE" = "pwa" ]; then
  echo "[oasisguard] Starting OasisGuard AI v0.8.0 Responsive PWA + FastAPI on 0.0.0.0:${PUBLIC_PORT}..."
  exec python -m uvicorn app.main:create_app \
    --factory \
    --app-dir /app/backend \
    --host 0.0.0.0 \
    --port "${PUBLIC_PORT}" \
    --proxy-headers \
    --forwarded-allow-ips "*" \
    --log-level info
fi

# Legacy dual-process Streamlit mode (retained for backward compatibility)
export OASISGUARD_API_URL="http://127.0.0.1:${BACKEND_PORT}"

cleanup() {
  if [ -n "${BACKEND_PID:-}" ] && kill -0 "$BACKEND_PID" 2>/dev/null; then
    kill "$BACKEND_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

echo "[oasisguard] Legacy Streamlit mode: starting private FastAPI backend on 127.0.0.1:${BACKEND_PORT}..."
python -m uvicorn app.main:create_app \
  --factory \
  --app-dir /app/backend \
  --host 127.0.0.1 \
  --port "${BACKEND_PORT}" \
  --log-level info &
BACKEND_PID=$!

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

echo "[oasisguard] FastAPI healthy. Launching legacy Streamlit UI on 0.0.0.0:${PUBLIC_PORT}..."
exec python -m streamlit run /app/app.py \
  --server.address 0.0.0.0 \
  --server.port "${PUBLIC_PORT}" \
  --server.headless true \
  --server.enableCORS false \
  --server.enableXsrfProtection true \
  --browser.gatherUsageStats false
