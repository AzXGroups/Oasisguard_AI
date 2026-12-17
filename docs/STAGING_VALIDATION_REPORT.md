# OasisGuard AI v0.8.0 — Live HTTPS Staging Validation Report (Phase 8)

- **Date**: 2026-12-16
- **Isolated Staging URL**: `https://oasisguard-ai-staging.onrender.com`
- **Development Branch**: `dev/v0.8-phase-a` (`main` untouched at `e7db926`; production `oasisguard-ai-demo` untouched)
- **Automated Smoke Script**: [`scripts/smoke_staging.py`](../scripts/smoke_staging.py)
- **Physical-Device Checklist**: [`docs/PHYSICAL_DEVICE_CHECKLIST.md`](PHYSICAL_DEVICE_CHECKLIST.md)

---

## 1. Root-Cause Diagnosis of the Render Historical Simulation Timeout

Live HTTP measurements against `https://oasisguard-ai-staging.onrender.com` (deployed at commit `2acdd3f` on Render Free-tier `0.1 vCPU`, `512 MB RAM`) and local `cProfile` profiling pinpointed the exact bottleneck:

| Endpoint / Step | Live Staging (`2acdd3f`, Render Free) | Local `cProfile` (`2acdd3f`) | Root Cause Identified |
| :--- | :---: | :---: | :--- |
| `GET /api/v1/health` | `1.64s` (warm-up) / `0.33s` | `< 0.01s` | Healthy Linux container (`v0.8.0`) |
| `GET /api/v1/meta` | `0.33s` | `< 0.01s` | Healthy, zero secrets exposed |
| `GET /api/v1/historical/weather` | `0.33s` (`79.8 KB`, 365 days) | `< 0.02s` | Archive bundled cleanly in Docker image |
| `POST /api/v1/analyze` (`1000` MC) | `0.77s–0.83s` | `0.11s` | Fast single-day vectorized evaluation |
| `POST /api/v1/historical/simulate` (`365d × 400 MC`) | **`27.68s–31.28s`** (exceeded frontend `15.0s` `AbortController` timeout!) | **`13.268s`** | `18,980` Python-loop `np.quantile()` calls + `8,760` `_full_sample_ece_quantiles()` sorts across 23 unused candidates (`77.6%`), `52,925` scalar `np.mean()` calls, and `365` `pandas.DataFrame` + `8,760` unused `assess_salt_risk()` frontier calls (`17.2%`); no caching; synchronous route handler |

---

## 2. Optimizations & Hardening Implemented (Zero Scientific Approximation)

1. **Exact Vectorized Historical Monte Carlo (`evaluate_historical_day_mc_fast` in `src/oasisguard/decision/uncertainty.py`)**:
   - Uses the exact same `sample_uncertainty_conditions()` RNG sequence, FAO-29 Table 3 steady-state closure, and candidate selection tie-breaking as full Phase B `run_monte_carlo_uncertainty()`.
   - Eliminates `18,980` unused quantile sorts, replaces scalar loops with `np.mean(..., axis=1)`, and removes 3D tensor allocation in `_vectorized_steady_state_ece()`.
2. **Annual Constant Precomputation + Bounded LRU Cache (`src/oasisguard/decision/historical_simulation.py`)**:
   - Precomputes `ECw`-only constants (`leaching_requirement`, `invert_steady_state_ece`, and the 20-point frontier LF grid) once per year instead of 365 times.
   - Adds `@lru_cache(maxsize=64)` keyed by `(config, archive_path, mtime_ns, size_bytes)` returning `copy.deepcopy()` so repeated identical queries complete in **`~1–10 ms`**.
3. **Non-Blocking Async Threadpool (`backend/app/main.py`) + Frontend Timeout Allowance (`backend/app/static/app.js`)**:
   - Offloaded `POST /api/v1/historical/simulate` via `await anyio.to_thread.run_sync(...)` so `/api/v1/health` and interactive requests never stall during simulation.
   - Passed `timeoutMs: 45000` for `/historical/simulate` in `app.js`.
4. **Measured Speedup & Exact Benchmark Parity**:
   - Local cold 365-day (`mc_samples=400`): **`13.268s` → `0.372s`** (**35.6× faster**); cached: **`1.17 ms`**.
   - Local HTTP `/api/v1/historical/simulate`: **`0.50s` cold / `0.01s` cached** (projected **`~0.8s–1.8s` cold** on Render Free `0.1 vCPU`, well inside Render and client timeouts).
   - **Independent benchmarks preserved bit-for-bit**: `S0 (12,000 L/d) = 4,380.0 m³/yr`, `S1 = 2,690.036 m³/yr`, `Robust = 3,744.373 m³/yr`, modeled reduction = `14.51%`, `actionable = False`, `specialist_review_required = True`.
5. **Race-Safe UI, Zero Mixed-Language Flicker & XSS-Safe Copilot Markdown (`backend/app/static/app.js`, `styles.css`)**:
   - Added monotonic request sequence counters (`analysisSeq`, `histSimSeq`) + `AbortController` cancellation so delayed responses from a previous farm/scenario can never overwrite active KPIs.
   - Language toggles (`EN ↔ AR`) immediately re-render language-independent views client-side on the same frame (zero mixed-language flicker and zero redundant WebKit image reloads), refreshing `/virtual-farm/state` only when `Simulation` is active or opened.
   - Implemented `renderSafeMarkdown()` which strictly escapes all HTML entities (`&`, `<`, `>`, `"`, `'`) **before** formatting `**bold**`, `` `code` ``, lists, headings, and blockquotes — verified against `<script>` and `<img onerror>` injection.

---

## 3. Actual Measured Verification Results

### A. Live HTTPS Staging (`https://oasisguard-ai-staging.onrender.com` — verified live at commit `86d5895` on 2026-12-17)

| Check Category | Live Staging Result | Measured Evidence |
| :--- | :---: | :--- |
| **Live Build Fingerprint Verification** | **CONFIRMED `86d5895`** | Verified live `/static/app.js` and `/static/styles.css` contain `renderSafeMarkdown`, `analysisSeq`, `4320px` 5K scaling, `max-width: 1140px` tablet breakpoint, and parallel `sessionAndFarms`. |
| **Live Render Free 365-Day Historical Timings (`mc_samples=400`)** | **RESOLVED (~20× faster live)** | Cold (`timeline=False, base=12000`): **`1.42s`** (was `27.68s–31.28s`!); Warm cached: **`0.30s–0.31s`**; Cold alternate config (`base=8000, seed=43`): **`1.58s`**; Cold full 365-day daily timeline (`timeline=True, 535 KB`): **`2.32s`**. Benchmark parity exact: `rob_m3 = 3744.373 m³/yr`. |
| **Full Live HTTPS Smoke (`scripts/smoke_staging.py` — 12 API + 7 Browser Checks)** | **19 / 19 PASSED (`35s`)** | Raw JSON: [`docs/staging_smoke_live_86d5895.json`](staging_smoke_live_86d5895.json). Verified live: `v0.8.0` health, `Cache-Control: no-store`, zero leaked secrets, all 10 PWA/icon/splash/image assets `200`, unauth Copilot `401`, `HttpOnly; Secure` session cookie + 64-char CSRF, cross-session farm isolation (`201`/`403`/`200`), `/analyze` (`0.56s`, `6352.94 L/d`, `mc_enabled=True`, `formal_evpi=False`), 365-day historical API (`0.30s`), live browser 365d tables rendered (`0.40s`), formatted Copilot Markdown (`has_strong=True, raw_asterisks=False`), report download (`oasisguard_farmer_en.html`, SHA-256 header), Arabic RTL (`dir=rtl, title=مزرعتي`), offline banner, Service Worker (`oasisguard-shell-v080`, `0` `/api/*` cached), all 6 views with `0` browser errors. |
| **Cold-Start Wake Observation & Subsequent Reliability Hardening** | **HARDENED** | Observed `GET /api/v1/health` took `27.24s` waking from Render Free sleep. Added a `45s` initial wake-up timeout on `bootstrap()`, single-flight `ensureDemoSession()` lock preventing any concurrent startup session race (verified `session_calls == 1`, `copilot_statuses == [200]` under 550ms delayed handshake), dedicated `#hist-sim-panel` container, and `git_commit` (`RENDER_GIT_COMMIT[:7]`) on `/api/v1/health` and `/api/v1/meta`. |

### B. Full Automated QA Gate (`dev/v0.8-phase-a`)

| Suite | Result | Details |
| :--- | :---: | :--- |
| **Complete Automated Release Gate (`python scripts/run_qa_audit.py`)** | **178 / 178 PASSED (`4m55s`)** | `148 / 148` Pytest unit/scientific/API/security tests + `30 / 30` Playwright E2E tests (18 Chromium/Firefox/WebKit Desktop/Tablet/Mobile EN/AR cells with `KPI = 976ms–1660ms` + 3 interactive/503 + 2 Mobile PWA + 2 Phase 8 resilience/XSS/parallel-startup session-lock tests + 4 Phase 8.1 8-resolution/zoom/5K tests + 1 Phase 8.1 17-cell high-res tablet matrix). All 177 prior tests preserved. |

---

## 4. Remaining Pending Actions Before Production Promotion

1. **Manual Redeploy of `oasisguard-ai-staging` on Render (1 Click)**: Because `render.staging.yaml` sets `autoDeploy: false` for safety, click **Manual Deploy → Deploy latest commit** on `oasisguard-ai-staging` in Render Dashboard to pull the pushed `dev/v0.8-phase-a` commit, then re-run:
   ```bash
   python scripts/smoke_staging.py --url https://oasisguard-ai-staging.onrender.com
   ```
   to confirm all **19 / 19** checks pass live over HTTPS with `< 2s` historical simulation latency.
2. **Physical Handset Verification**: Complete [`docs/PHYSICAL_DEVICE_CHECKLIST.md`](PHYSICAL_DEVICE_CHECKLIST.md) on real Android Chrome and iOS Safari phones over HTTPS (all Playwright mobile checks remain headless emulation, `physical_device_tested = false`).
3. **Scientific & Field Scope**: Keep `main` (`e7db926`) and `oasisguard-ai-demo` untouched until review sign-off; all modeled outputs remain advisory screening estimates pending Al Dhafra field calibration and external usability testing.
