#!/usr/bin/env bash
set -euo pipefail

# OasisGuard AI v0.7.1 — Standalone Linux FastAPI Backend Launcher (for split-service deployments)

export PYTHONPATH="${PYTHONPATH:-/app/src:/app/backend}"
HOST="${OASISGUARD_BACKEND_HOST:-0.0.0.0}"
PORT_NUM="${PORT:-${OASISGUARD_BACKEND_PORT:-8000}}"
export OASISGUARD_PUBLIC_DEMO_MODE="${OASISGUARD_PUBLIC_DEMO_MODE:-true}"
export OASISGUARD_DATABASE_PATH="${OASISGUARD_DATABASE_PATH:-/tmp/oasisguard_demo.db}"

exec python -m uvicorn app.main:create_app \
  --factory \
  --app-dir /app/backend \
  --host "${HOST}" \
  --port "${PORT_NUM}" \
  --log-level info
