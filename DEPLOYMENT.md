# OasisGuard AI v0.8.0 — Cloud Demonstration Deployment Guide

This guide describes how to deploy **OasisGuard AI v0.8.0** as a secure, low-cost (or free-tier) Linux cloud demonstration serving the responsive bilingual FastAPI PWA (with an optional legacy Streamlit fallback), while preserving all scientific guardrails, offline fallbacks, and repository security hygiene.

> **Public Demonstration Policy**: Use **synthetic demonstration data only** on any public cloud URL. Do not enter confidential or real grower records.

---

## 1. Recommended Free / Low-Cost Architecture

### Option A (Recommended — Free Tier): Single Linux Container (Responsive FastAPI PWA)
**Best for**: Render Free Web Service (`render.yaml`), Hugging Face Spaces (Docker), Railway, or Fly.io.

- **How it works**: [Dockerfile](Dockerfile) copies `data/historical` and `data/cache` and runs [scripts/start_cloud.sh](scripts/start_cloud.sh) under a non-root Linux user (`oasisguard`):
  1. Default mode (`OASISGUARD_UI_MODE=pwa`): Serves both the responsive bilingual PWA (`/`, `/static/*`, `/manifest.json`, `/sw.js`) and FastAPI (`/api/v1/*`) on `0.0.0.0:${PORT:-8000}` with health check `GET /api/v1/health`.
  2. Enables `OASISGUARD_PUBLIC_DEMO_MODE=true` with server-side `OASISGUARD_SESSION_SECRET` (HMAC-signed `HttpOnly; SameSite=Lax` public-demo session cookies + bound `X-OasisGuard-CSRF-Token` + per-session write rate limiting) while keeping `OASISGUARD_INTERNAL_API_TOKEN` strictly server-side for admin/S2S callers.
  3. Legacy fallback option: Set `OASISGUARD_UI_MODE=streamlit` to launch private `127.0.0.1:8000` FastAPI + public Streamlit on `$PORT`.
- **Why it is preferred**: Single low-memory process on Render Free (\$0/month), full mobile/tablet/desktop PWA + Arabic RTL support, verified 2025 Al Dhafra historical archive bundled in the container, and zero secret exposure to browsers.

### Option B (Split Services — Private Network or Token Auth)
**Best for**: Linux VPS with Docker Compose ([docker-compose.yml](docker-compose.yml)), or Streamlit Community Cloud + Render backend.

- **Docker Compose**: [Dockerfile.backend](Dockerfile.backend) + [Dockerfile.frontend](Dockerfile.frontend) communicate over a private Docker bridge (`oasisguard_internal`). The backend has **no `ports:` mapping** and is unreachable from the host/public internet.
- **Streamlit Community Cloud + Render**: If Streamlit and FastAPI must be hosted on separate platforms over HTTPS, set a strong shared secret in `OASISGUARD_INTERNAL_API_TOKEN` on **both** FastAPI (Render env var) and Streamlit (Streamlit Cloud `Secrets`, server-side only). FastAPI rejects any unauthenticated request to `POST/PATCH/DELETE /api/v1/farms` or `POST /api/v1/copilot/chat` with `401 Unauthorized`.

---

## 2. Security Controls Implemented in v0.8.0

| Control | Mechanism | Scope |
| :--- | :--- | :--- |
| **HttpOnly Public-Demo Sessions & CSRF** | `POST /api/v1/session/demo` issues an HMAC-SHA256 signed `HttpOnly; SameSite=Lax` cookie (`oasisguard_demo_session`, automatically `Secure` under HTTPS / `X-Forwarded-Proto: https`) + bound `X-OasisGuard-CSRF-Token` + per-session sliding-window write rate limiter (`OASISGUARD_PUBLIC_DEMO_WRITE_RATE_LIMIT_RPM`) + per-IP session-minting rate limiter (`OASISGUARD_PUBLIC_DEMO_SESSION_MINT_RPM`) + `Cache-Control: no-store` on all `/api/*` responses | Authorizes browser PWA testers for scoped demo farm CRUD, Copilot, and feedback submission (`401` without valid cookie + CSRF; `429` on bursts) without exposing any internal server secret or allowing SW caching of API payloads |
| **Server-to-Server & Admin Auth** | `OASISGUARD_INTERNAL_API_TOKEN` + `OASISGUARD_FEEDBACK_ADMIN_TOKEN` validated via constant-time `hmac.compare_digest` | Strictly protects admin feedback summary/export (`/api/v1/feedback/summary`, `/api/v1/feedback/export`) and private deployments (`OASISGUARD_PUBLIC_DEMO_MODE=false`) |
| **Cross-Tester Isolation** | `OASISGUARD_PUBLIC_DEMO_MODE=true` + per-browser-session `X-OasisGuard-Session-Id` (`owner_session_id` in SQLite) | Testers only see the shared Demo Farm + their own session farms; modifying/deleting another tester's farm or the Demo Farm returns `403 Forbidden` |
| **Optional Read-Only Mode** | `OASISGUARD_DEMO_READ_ONLY_FARMS=true` | Disables all farm writes (`403`) if strictly read-only public access is desired |
| **Zero Credential Exposure** | `OASISGUARD_GEMINI_API_KEY` and `OASISGUARD_INTERNAL_API_TOKEN` are read strictly server-side from environment variables / Streamlit secrets | Never rendered in HTML/JS, never returned by `/api/v1/meta` or `/api/v1/copilot/status`, never committed to git |
| **Copilot Cost & Abuse Guard** | Sliding-window rate limiting (`OASISGUARD_LLM_RATE_LIMIT_RPM`), question length cap (`1500` chars), request timeout (`15s`) | Prevents runaway Gemini API usage |

---

## 3. Environment Variables Reference

Never commit real credentials to Git. Use your hosting platform's secret manager (or local gitignored `.env`). See [.env.example](.env.example).

| Variable | Required? | Recommended Cloud Demo Value | Secret? | Purpose |
| :--- | :---: | :--- | :---: | :--- |
| `PORT` | Platform-set | `8000` (Render sets automatically) | No | Public HTTP port for FastAPI PWA (or Streamlit in legacy mode) |
| `OASISGUARD_UI_MODE` | Optional | `pwa` (`streamlit` for legacy fallback) | No | Selects responsive FastAPI PWA vs. legacy Streamlit UI |
| `OASISGUARD_API_URL` | Split only | `http://127.0.0.1:8000` (auto in single container) | No | Internal FastAPI base URL |
| `OASISGUARD_INTERNAL_API_TOKEN` | Recommended | Random 32+ byte secret (`generateValue: true`) | **Yes** | Protects admin/S2S farm mutations & Copilot endpoints |
| `OASISGUARD_SESSION_SECRET` | Yes (cloud PWA) | Random 32+ byte secret (`generateValue: true`) | **Yes** | Signs `HttpOnly` public-demo session cookies & bound CSRF tokens |
| `OASISGUARD_PUBLIC_DEMO_SESSION_MINT_RPM` | Optional | `20` | No | Per-IP rate limit on minting new cookie-less demo sessions (`429`) |
| `OASISGUARD_PUBLIC_DEMO_MODE` | Yes (cloud) | `true` | No | Enforces session-scoped farm isolation & demo disclosure |
| `OASISGUARD_DEMO_READ_ONLY_FARMS` | Optional | `false` (`true` to disable all farm writes) | No | Optional strict read-only SQLite lock |
| `OASISGUARD_DATABASE_PATH` | Yes (cloud) | `/tmp/oasisguard_demo.db` | No | Writable ephemeral SQLite path in Linux containers |
| `OASISGUARD_GEMINI_API_KEY` | Optional | *(leave blank for deterministic offline Copilot)* | **Yes** | Server-side Gemini API key; never exposed to browser |
| `OASISGUARD_GEMINI_MODEL` | Optional | `gemini-2.5-flash` | No | Gemini model name |
| `OASISGUARD_LLM_RATE_LIMIT_RPM` | Optional | `15` | No | Per-client Copilot requests per minute |
| `OASISGUARD_LLM_TIMEOUT_SECONDS` | Optional | `15.0` | No | Upstream LLM request timeout |
| `OASISGUARD_OPEN_METEO_BASE_URL` | Optional | `https://api.open-meteo.com` | No | Open-Meteo API endpoint (CC BY 4.0) |
| `OASISGUARD_FEEDBACK_WEBHOOK_URL` | Recommended (cloud) | *(Formspree / Google Apps Script URL)* | **Yes** | Durable external sink so anonymous feedback survives Render Free SQLite restarts |
| `OASISGUARD_FEEDBACK_FORM_URL` | Optional | *(Google Forms / Tally URL)* | No | Optional external form button shown inside the Feedback panel |
| `OASISGUARD_FEEDBACK_ADMIN_TOKEN` | Recommended (cloud) | Random 32+ byte secret (`generateValue: true`) | **Yes** | Protects `/api/v1/feedback/summary` and `/api/v1/feedback/export` from public access |
| `OASISGUARD_FEEDBACK_SUPABASE_URL` | Recommended (cloud) | `https://<project>.supabase.co` | No | Private Supabase PostgreSQL URL for durable feedback writes AND in-app team exports (`scripts/supabase_feedback_table.sql`) |
| `OASISGUARD_FEEDBACK_SUPABASE_KEY` | Recommended (cloud) | Supabase `service_role` key | **Yes** | Server-side key for private RLS-protected `feedback_submissions` table (never exposed to browser) |

---

## 4. Exact Deployment Steps

### A. Isolated Staging Deployment (Recommended Before Production Merge)
To test the **real Linux Docker container** for `v0.8.0` on branch `dev/v0.8-phase-a` **without touching or replacing** the live Milestone 3 production service (`oasisguard-ai-demo` on `main`):

1. **Render Staging Blueprint (`render.staging.yaml`)**:
   - In the Render Dashboard, choose **New + -> Blueprint** and select [render.staging.yaml](render.staging.yaml).
   - Creates a separate **Free-tier** service named `oasisguard-ai-staging` pinned to `branch: dev/v0.8-phase-a` with `autoDeploy: false`, `OASISGUARD_UI_MODE=pwa`, `healthCheckPath: /api/v1/health`, and isolated generated secrets (`OASISGUARD_INTERNAL_API_TOKEN`, `OASISGUARD_SESSION_SECRET`, `OASISGUARD_FEEDBACK_ADMIN_TOKEN`).
   - Serves over HTTPS so browsers enforce `Secure` session cookies, Service Worker registration, and native Android Chrome / iOS Safari home-screen PWA installation (see [docs/MOBILE_INSTALL_GUIDE.md](docs/MOBILE_INSTALL_GUIDE.md)).
2. **Local / VPS Linux Docker Staging (`docker-compose.staging.yml`)**:
   ```bash
   docker compose -f docker-compose.staging.yml up --build
   # Opens http://127.0.0.1:8080/ with healthcheck on GET /api/v1/health
   ```
   > **Local Host Note**: Docker CLI is not installed on the Windows development machine used for Phase 7, so actual Linux container build/runtime verification is scheduled via `render.staging.yaml` or any Linux Docker host using `docker-compose.staging.yml`.

### B. Deploy Production on Render (Free Tier — After Review & Merge)
1. Push verified changes to GitHub/GitLab (verify `.env`, `*.db`, `*.sqlite*`, `secrets.toml`, and `data/private/` are **not** tracked).
2. In the Render Dashboard, choose **New + -> Blueprint** and select [render.yaml](render.yaml).
3. Render provisions `oasisguard-ai-demo` on the **Free** plan, generates `OASISGUARD_INTERNAL_API_TOKEN` and `OASISGUARD_SESSION_SECRET`, and sets `OASISGUARD_UI_MODE=pwa` + `OASISGUARD_PUBLIC_DEMO_MODE=true`.
4. Optional: set `OASISGUARD_GEMINI_API_KEY` in the Render Environment tab for live Gemini Copilot, or leave it empty to use deterministic offline Copilot.
5. Wait for the health check (`GET /api/v1/health`) to report **Live**.

### C. Deploy with Docker (Single Container on Any Linux Host)
```bash
# Build image
docker build -t oasisguard-ai:0.8.0 .

# Run in offline-Copilot public demo PWA mode (no API key needed)
docker run -d --name oasisguard-demo -p 8000:8000 \
  -e OASISGUARD_UI_MODE=pwa \
  -e OASISGUARD_PUBLIC_DEMO_MODE=true \
  -e OASISGUARD_INTERNAL_API_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')" \
  -e OASISGUARD_SESSION_SECRET="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')" \
  oasisguard-ai:0.8.0
```

### D. Deploy Split Services with Docker Compose (Private Internal Network)
```bash
export OASISGUARD_INTERNAL_API_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
# Optional: export OASISGUARD_GEMINI_API_KEY="your-key-here"
docker compose up --build -d
```
Only port `8501` (Streamlit) is published; FastAPI runs on `http://backend:8000` inside `oasisguard_internal`.

---

## 5. Health Checks & Post-Deployment Verification

### Health Check Endpoints
- **FastAPI + PWA Service (primary)**: `GET /api/v1/health` -> `{"status": "ok", "service": "oasisguard", "version": "0.8.0"}`
- **Deployment Metadata**: `GET /api/v1/meta` -> confirms `version: "0.8.0"`, `public_demo_mode: true`, `internal_auth_enabled: true`, `ml_model_loaded: false`, `iot_connected: false`.
- **Legacy Streamlit Frontend (optional `OASISGUARD_UI_MODE=streamlit`)**: `GET /_stcore/health` -> `200 OK` (`ok`)

### Verification Checklist
1. Open the deployed URL in two separate incognito browser windows (**Tester A** and **Tester B**).
2. Confirm the sidebar displays **Public Cloud Demo: Synthetic data only...** and **Farm Dashboard** loads by default.
3. In **Tester A**, create a synthetic test farm in **My Farm** -> verify it appears for Tester A.
4. In **Tester B**, refresh -> verify Tester B **cannot** see, edit, or delete Tester A's farm record, and cannot delete or modify the shared synthetic Demo Farm.
5. Verify **Offline Fallbacks**:
   - **Weather**: If Open-Meteo is unreachable, `/api/v1/weather/resolve` automatically falls back to the bundled `data/cache/al_dhafra_snapshot.json` cache or Hargreaves–Samani (`mode=hargreaves`).
   - **Copilot**: When `OASISGUARD_GEMINI_API_KEY` is unset or Gemini is unreachable, **AI Assistant** seamlessly serves grounded bilingual (`en`/`ar`) deterministic explanations while respecting all `expert_review_required` guardrails.
6. (Split-service only) Confirm an unauthenticated `POST /api/v1/copilot/chat` or `POST /api/v1/farms` directly against the backend returns `401 Unauthorized`.

---

## 6. Known Cloud Demo Limitations (Explicit Disclosure)

1. **Ephemeral SQLite Storage**: On free cloud tiers (e.g., Render Free, Hugging Face Spaces), the container filesystem (`/tmp/oasisguard_demo.db`) resets on every redeploy, restart, or idle spin-down. Custom test farms are temporary.
2. **Single-Instance Concurrency**: SQLite is file-based and designed for single-instance demonstration workloads, not multi-replica horizontal scaling or multi-tenant production farm management. A future production deployment should replace `SqliteFarmRepository` via the existing `FarmRepository` interface (e.g., managed PostgreSQL/Supabase with user authentication).
3. **Cold Start Spin-Down**: Free cloud plans may sleep after ~15 minutes of inactivity and take 20–45 seconds to wake on the first request.
4. **Scientific Advisory Scope**: All cloud demo calculations remain advisory planning estimates using synthetic demonstration inputs unless locally calibrated; OasisGuard AI does not actuate irrigation hardware or claim verified field water savings.
