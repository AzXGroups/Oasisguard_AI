"""OasisGuard HTTP API."""

from collections import deque
from functools import partial
import hashlib
import hmac
import os
import re
import secrets
import time
from typing import Literal
from urllib.parse import urlparse
import anyio
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from app.config import Settings, get_settings
from app.copilot import RateLimitExceeded, run_copilot_chat
from app.db import DEMO_FARM_ID, FarmRepository, SqliteFarmRepository
from app.demos import find_scenario, list_scenarios
from app.feedback import (
    SqliteFeedbackRepository,
    build_anonymized_feedback_summary,
    fetch_feedback_from_supabase,
    forward_feedback_to_webhook,
    insert_feedback_to_supabase_detailed,
    render_feedback_export,
)
from app.domain.forecasting import forecast_status
from app.domain.iot import sensor_contract
from app.domain.irrigation import IrrigationError
from app.domain.salinity import MeasurementKind, SalinityError
from app.domain.virtual_station import (
    BULK_EC_GUARDRAIL_NOTE,
    HARDWARE_HONESTY_NOTE,
    VirtualStationSessionStore,
    validate_telemetry_frame,
)
from app.schemas import (
    AnalysisRequest,
    AnonymousFeedbackCreate,
    CopilotChatRequest,
    FarmCreate,
    FarmMeasurementCreate,
    FarmUpdate,
    HistoricalSimulationRequest,
    Origin,
    ReportExportRequest,
    SalinityInput,
    TtsPreviewRequest,
    TtsSynthesizeRequest,
    VirtualStationAnalyzeRequest,
    VirtualStationControlRequest,
)
from app.services import run_analysis
from app.tts import TtsRateLimitExceeded, synthesize_tts_audio, synthesize_tts_preview, tts_status_payload
from app.weather import WeatherError, fetch_open_meteo_et0, resolve_weather_et0
from oasisguard._version import __version__ as APP_VERSION
from oasisguard.decision.historical_simulation import (
    HistoricalSimulationConfig,
    load_historical_weather_archive,
    run_historical_simulation,
)
from oasisguard.decision.report import build_report, render_farmer_summary_report, render_report
from oasisguard.ui_helpers import build_farmer_summary
from oasisguard.virtual_farm import build_virtual_farm_state, load_verified_historical_weather

DEMO_SESSION_COOKIE = "oasisguard_demo_session"
_MAX_RATE_LIMIT_KEYS = 2048

OPENAPI_TAGS = [
    {"name": "health", "description": "Process status. Does not report agronomic performance."},
    {"name": "farms", "description": "Farm records and configurable salinity alerts."},
    {"name": "analysis", "description": "FAO-56 water demand and salinity screening for one set of inputs."},
    {"name": "weather", "description": "Open-Meteo weather-model ET0 and Hargreaves fallback. Not on-farm measurements."},
    {"name": "historical", "description": "Phase D verified historical Al Dhafra weather archive and multi-policy seasonal/annual comparison."},
    {"name": "copilot", "description": "Grounded OasisGuard Copilot assistant with deterministic fallback."},
    {"name": "forecast", "description": "Machine-learning forecast boundary. No model is served."},
    {"name": "iot", "description": "Future ESP32/MQTT contract. No live readings."},
    {"name": "feedback", "description": "Anonymous Milestone 3 usability feedback with durable webhook forwarding and admin-protected export."},
]


def create_app() -> FastAPI:
    settings = get_settings()
    if settings.supabase_url:
        raise RuntimeError(
            "OASISGUARD_SUPABASE_URL is set, but the Supabase repository is not implemented. "
            "Unset it to use SQLite. The API will not pretend Supabase is active."
        )

    app = FastAPI(
        title="OasisGuard AI",
        version=APP_VERSION,
        summary="Water demand and salinity screening for date-palm irrigation decisions.",
        description=(
            "Planning calculations for the Tatweer Environment Track. "
            "ETc = Kc × ET0 (FAO-56, single crop coefficient). "
            "Results are scenario calculations. They are not verified water savings, "
            "not a trained forecast, and not an irrigation prescription. "
            "ECw, saturated-paste ECe, and raw bulk sensor EC are separate measurement kinds."
        ),
        openapi_tags=OPENAPI_TAGS,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def static_asset_cache_headers(request: Request, call_next):
        response = await call_next(request)
        path = request.url.path
        if path.startswith("/api/"):
            # Never allow browsers, reverse proxies, or Service Workers to cache API or session responses
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            response.headers["Pragma"] = "no-cache"
        elif path in (
            "/",
            "/app",
            "/app/",
            "/sw.js",
            "/static/app.js",
            "/static/styles.css",
            "/static/landing/style.css",
            "/static/landing/app.js",
            "/static/landing/water.js",
        ) and response.status_code == 200:
            # Always revalidate HTML shells, service worker, and frontend JS/CSS across CDN/browser caches
            # (without no-store so offline PWA shell caching in sw.js remains intact).
            response.headers["Cache-Control"] = "no-cache, must-revalidate"
        elif (path.startswith("/static/assets/") or path.startswith("/static/landing/assets/")) and response.status_code == 200:
            response.headers.setdefault("Cache-Control", "public, max-age=86400")
        return response

    repository = SqliteFarmRepository(settings.database_path)
    repository.migrate()
    repository.seed_demo_if_empty()
    feedback_repo = SqliteFeedbackRepository(settings.database_path, connection=repository._connection)
    feedback_repo.migrate()
    app.state.settings = settings
    app.state.repository = repository
    app.state.feedback_repository = feedback_repo
    app.state.virtual_stations = VirtualStationSessionStore()
    app.state.session_signing_key = settings.session_secret or secrets.token_urlsafe(32)
    app.state.demo_write_windows: dict[str, deque[float]] = {}
    app.state.demo_mint_windows: dict[str, deque[float]] = {}

    def _sign_demo_session(session_id: str) -> str:
        sig = hmac.new(
            app.state.session_signing_key.encode("utf-8"),
            f"sess:{session_id}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return f"{session_id}.{sig}"

    def _derive_csrf_token(session_id: str) -> str:
        return hmac.new(
            app.state.session_signing_key.encode("utf-8"),
            f"csrf:{session_id}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def _verify_demo_cookie(request: Request) -> str:
        raw = (request.cookies.get(DEMO_SESSION_COOKIE) or "").strip()
        if not raw or "." not in raw:
            return ""
        sid, sig = raw.split(".", 1)
        if not sid or len(sid) > 96 or not re.fullmatch(r"[A-Za-z0-9_-]+", sid):
            return ""
        expected = _sign_demo_session(sid).split(".", 1)[1]
        if not hmac.compare_digest(sig, expected):
            return ""
        return sid

    def _has_valid_internal_token(request: Request, active: Settings) -> bool:
        expected = active.internal_api_token
        if not expected:
            return True
        provided = (request.headers.get("X-OasisGuard-Internal-Token") or "").strip()
        if not provided:
            auth_header = (request.headers.get("Authorization") or "").strip()
            if auth_header.lower().startswith("bearer "):
                provided = auth_header[7:].strip()
        return bool(provided and hmac.compare_digest(provided, expected))

    def _prune_rate_windows(windows: dict[str, deque], now: float) -> None:
        if len(windows) < _MAX_RATE_LIMIT_KEYS:
            return
        stale_keys = [k for k, q in windows.items() if not q or (now - q[-1]) >= 60.0]
        for k in stale_keys:
            windows.pop(k, None)
        while len(windows) >= _MAX_RATE_LIMIT_KEYS:
            oldest_key = next(iter(windows))
            windows.pop(oldest_key, None)

    def _enforce_demo_write_rate_limit(session_id: str, active: Settings) -> None:
        limit = max(1, int(active.public_demo_write_rate_limit_rpm))
        now = time.monotonic()
        if session_id not in app.state.demo_write_windows:
            _prune_rate_windows(app.state.demo_write_windows, now)
        win = app.state.demo_write_windows.setdefault(session_id, deque())
        while win and (now - win[0]) >= 60.0:
            win.popleft()
        if len(win) >= limit:
            raise HTTPException(
                status_code=429,
                detail=f"Public demo rate limit exceeded ({limit} write requests per minute). Please wait briefly and try again.",
            )
        win.append(now)

    @app.exception_handler(IrrigationError)
    @app.exception_handler(SalinityError)
    async def domain_error(_: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(status_code=422, content={"error": str(exc)})

    def repo(request: Request) -> FarmRepository:
        return request.app.state.repository

    def fb_repo(request: Request) -> SqliteFeedbackRepository:
        return request.app.state.feedback_repository

    def current_settings(request: Request) -> Settings:
        return request.app.state.settings

    def require_feedback_admin(
        request: Request,
        active: Settings = Depends(current_settings),
    ) -> None:
        """Protect collected feedback responses from public access."""
        expected = active.feedback_admin_token
        if not expected:
            if active.public_demo_mode:
                raise HTTPException(
                    status_code=403,
                    detail="Feedback export is disabled in public demo mode unless OASISGUARD_FEEDBACK_ADMIN_TOKEN is configured.",
                )
            return
        provided = (request.headers.get("X-OasisGuard-Admin-Token") or "").strip()
        if not provided or not hmac.compare_digest(provided, expected):
            raise HTTPException(
                status_code=401,
                detail="Unauthorized: valid feedback admin token required.",
            )

    def require_internal_auth(
        request: Request,
        active: Settings = Depends(current_settings),
    ) -> None:
        """Protect server-to-server & admin endpoints strictly with OASISGUARD_INTERNAL_API_TOKEN."""
        if not _has_valid_internal_token(request, active):
            raise HTTPException(
                status_code=401,
                detail="Unauthorized: valid server-to-server API token required.",
            )

    def require_write_or_demo_session_auth(
        request: Request,
        active: Settings = Depends(current_settings),
    ) -> None:
        """Authorize server-to-server token OR verified public-demo HttpOnly cookie + CSRF + rate limit."""
        if _has_valid_internal_token(request, active):
            return
        if active.public_demo_mode:
            sid = _verify_demo_cookie(request)
            csrf = (request.headers.get("X-OasisGuard-CSRF-Token") or "").strip()
            if sid and csrf and hmac.compare_digest(csrf, _derive_csrf_token(sid)):
                _enforce_demo_write_rate_limit(sid, active)
                return
        raise HTTPException(
            status_code=401,
            detail="Unauthorized: valid API token or verified public-demo session required.",
        )

    def resolve_session_id(request: Request) -> str:
        # Prefer server-verified HttpOnly demo cookie so browser clients cannot spoof another session
        cookie_sid = _verify_demo_cookie(request)
        if cookie_sid:
            return cookie_sid
        # Allow X-OasisGuard-Session-Id header only for authenticated server-to-server / local dev requests
        if _has_valid_internal_token(request, app.state.settings):
            raw = (request.headers.get("X-OasisGuard-Session-Id") or "").strip()
            if raw and len(raw) <= 128 and re.fullmatch(r"[A-Za-z0-9_-]+", raw):
                return raw
        return ""

    def _enforce_demo_mint_rate_limit(client_key: str, active: Settings) -> None:
        limit = max(1, int(active.public_demo_session_mint_rpm))
        now = time.monotonic()
        if client_key not in app.state.demo_mint_windows:
            _prune_rate_windows(app.state.demo_mint_windows, now)
        win = app.state.demo_mint_windows.setdefault(client_key, deque())
        while win and (now - win[0]) >= 60.0:
            win.popleft()
        if len(win) >= limit:
            raise HTTPException(
                status_code=429,
                detail=f"Public demo session rate limit exceeded ({limit} sessions/min). Please wait briefly.",
            )
        win.append(now)

    @app.post("/api/v1/session/demo", tags=["health"])
    def create_demo_session(
        request: Request,
        active: Settings = Depends(current_settings),
    ) -> JSONResponse:
        """Issue an HttpOnly HMAC-signed public-demo session cookie and bound CSRF token (no secrets exposed)."""
        if not active.public_demo_mode:
            raise HTTPException(
                status_code=403,
                detail="Public demo sessions are disabled when OASISGUARD_PUBLIC_DEMO_MODE is false.",
            )
        origin = (request.headers.get("Origin") or "").strip()
        host = (request.headers.get("Host") or "").strip().lower()
        if origin and host:
            parsed = urlparse(origin)
            origin_host = (parsed.netloc or "").lower()
            if origin_host and origin_host != host:
                raise HTTPException(status_code=403, detail="Cross-origin demo session initialization rejected.")

        existing_sid = _verify_demo_cookie(request)
        if not existing_sid:
            client_ip = (
                (request.headers.get("X-Forwarded-For") or "").split(",")[0].strip()
                or (request.client.host if request.client else "local")
            )
            _enforce_demo_mint_rate_limit(client_ip, active)
        sid = existing_sid or f"demo_{secrets.token_hex(12)}"
        csrf = _derive_csrf_token(sid)
        resp = JSONResponse(
            content={
                "session_active": True,
                "public_demo_mode": True,
                "csrf_token": csrf,
                "rate_limit_rpm": active.public_demo_write_rate_limit_rpm,
            }
        )
        is_https = (
            request.url.scheme == "https"
            or (request.headers.get("X-Forwarded-Proto") or "").lower() == "https"
        )
        resp.set_cookie(
            key=DEMO_SESSION_COOKIE,
            value=_sign_demo_session(sid),
            httponly=True,
            samesite="lax",
            secure=is_https,
            path="/",
            max_age=86400,
        )
        return resp

    @app.get("/api/v1/health", tags=["health"])
    def health() -> dict:
        raw_sha = (os.getenv("RENDER_GIT_COMMIT") or os.getenv("OASISGUARD_GIT_COMMIT") or "").strip()
        return {
            "status": "ok",
            "service": "oasisguard",
            "version": APP_VERSION,
            "git_commit": raw_sha[:7] if raw_sha else None,
        }

    @app.get("/api/v1/meta", tags=["health"])
    def meta(active: Settings = Depends(current_settings)) -> dict:
        raw_sha = (os.getenv("RENDER_GIT_COMMIT") or os.getenv("OASISGUARD_GIT_COMMIT") or "").strip()
        return {
            "version": APP_VERSION,
            "git_commit": raw_sha[:7] if raw_sha else None,
            "database": "sqlite",
            "supabase_configured": False,
            "supabase_migration": (
                "FarmRepository is the storage boundary. A Supabase implementation can replace "
                "SqliteFarmRepository. Setting OASISGUARD_SUPABASE_URL currently stops startup "
                "so SQLite is not mistaken for Supabase."
            ),
            "open_meteo_base_url": active.open_meteo_base_url,
            "copilot_provider": active.llm_provider,
            "copilot_model": active.gemini_model,
            "copilot_configured": bool(active.resolve_gemini_api_key()),
            "public_demo_mode": active.public_demo_mode,
            "internal_auth_enabled": bool(active.internal_api_token),
            "demo_read_only_farms": active.demo_read_only_farms,
            "feedback_external_webhook_configured": bool(active.feedback_webhook_url),
            "feedback_supabase_configured": bool(active.feedback_supabase_url and active.feedback_supabase_key),
            "feedback_durable_storage_configured": bool(
                (active.feedback_supabase_url and active.feedback_supabase_key)
                or active.feedback_webhook_url
            ),
            "feedback_external_form_url": active.feedback_form_url,
            "feedback_admin_protected": bool(active.feedback_admin_token) or active.public_demo_mode,
            "storage_limitation": (
                "SQLite file storage is single-instance and ephemeral on free cloud tiers; "
                "not intended for multi-user production persistence."
            ),
            "ml_model_loaded": False,
            "iot_connected": False,
            "origins": [
                {"id": "measured", "description": "A value the user attributes to a direct observation or farm record."},
                {"id": "weather_model", "description": "A value from a meteorological model, including Open-Meteo ET0."},
                {"id": "synthetic_demonstration", "description": "An illustrative input shipped with the software. Not a field dataset."},
                {"id": "simulated_telemetry", "description": "Deterministic ESP32 Virtual Field Station telemetry prototype. Not a physical hardware sensor reading."},
                {"id": "predicted", "description": "Reserved for a future evaluated model. This API does not create predicted values."},
                {"id": "calculated", "description": "Derived in this service from the other inputs, for example ETc and gross volume."},
            ],
        }

    @app.get("/api/v1/farms", tags=["farms"])
    def farms(
        request: Request,
        store: FarmRepository = Depends(repo),
        active: Settings = Depends(current_settings),
    ) -> dict:
        if active.public_demo_mode:
            session_id = resolve_session_id(request)
            return {"farms": store.list_farms(owner_session_id=session_id)}
        return {"farms": store.list_farms()}

    @app.post(
        "/api/v1/farms",
        tags=["farms"],
        status_code=201,
        dependencies=[Depends(require_write_or_demo_session_auth)],
    )
    def create_farm(
        payload: FarmCreate,
        request: Request,
        store: FarmRepository = Depends(repo),
        active: Settings = Depends(current_settings),
    ) -> dict:
        owner_session_id = ""
        if active.public_demo_mode:
            if active.demo_read_only_farms:
                raise HTTPException(
                    status_code=403,
                    detail="Public demonstration mode is read-only for farm persistence.",
                )
            owner_session_id = resolve_session_id(request)
            if not owner_session_id:
                raise HTTPException(
                    status_code=403,
                    detail="Public demo farm creation requires a valid tester session header.",
                )
        return store.create_farm(payload, owner_session_id=owner_session_id)

    @app.patch(
        "/api/v1/farms/{farm_id}",
        tags=["farms"],
        dependencies=[Depends(require_write_or_demo_session_auth)],
    )
    def update_farm(
        farm_id: str,
        payload: FarmUpdate,
        request: Request,
        store: FarmRepository = Depends(repo),
        active: Settings = Depends(current_settings),
    ) -> dict:
        if active.public_demo_mode:
            if active.demo_read_only_farms:
                raise HTTPException(
                    status_code=403,
                    detail="Public demonstration mode is read-only for farm persistence.",
                )
            if farm_id == DEMO_FARM_ID:
                raise HTTPException(
                    status_code=403,
                    detail="The shared synthetic demonstration farm cannot be modified in public demo mode.",
                )
            owner = store.get_farm_owner(farm_id)
            if owner is None:
                raise HTTPException(status_code=404, detail="Farm not found.")
            session_id = resolve_session_id(request)
            if not session_id or owner != session_id:
                raise HTTPException(
                    status_code=403,
                    detail="Forbidden: testers can only modify farm records created in their own session.",
                )
        try:
            updated = store.update_farm(farm_id, payload)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if updated is None:
            raise HTTPException(status_code=404, detail="Farm not found.")
        return updated

    @app.delete(
        "/api/v1/farms/{farm_id}",
        tags=["farms"],
        dependencies=[Depends(require_write_or_demo_session_auth)],
    )
    def delete_farm(
        farm_id: str,
        request: Request,
        store: FarmRepository = Depends(repo),
        active: Settings = Depends(current_settings),
    ) -> dict:
        if active.public_demo_mode:
            if active.demo_read_only_farms:
                raise HTTPException(
                    status_code=403,
                    detail="Public demonstration mode is read-only for farm persistence.",
                )
            if farm_id == DEMO_FARM_ID:
                raise HTTPException(
                    status_code=403,
                    detail="The shared synthetic demonstration farm cannot be deleted.",
                )
            owner = store.get_farm_owner(farm_id)
            if owner is None:
                raise HTTPException(status_code=404, detail="Farm not found.")
            session_id = resolve_session_id(request)
            if not session_id or owner != session_id:
                raise HTTPException(
                    status_code=403,
                    detail="Forbidden: testers can only delete farm records created in their own session.",
                )
        try:
            deleted = store.delete_farm(farm_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if not deleted:
            raise HTTPException(status_code=404, detail="Farm not found.")
        return {"deleted": True, "id": farm_id}

    @app.get("/api/v1/farms/{farm_id}/measurements", tags=["farms"])
    def list_farm_measurements(
        farm_id: str,
        request: Request,
        kind: MeasurementKind | None = Query(default=None),
        limit: int = Query(default=100, ge=1, le=500),
        store: FarmRepository = Depends(repo),
        active: Settings = Depends(current_settings),
    ) -> dict:
        """List longitudinal dated salinity measurements and laboratory ECe rising-trend screening for a farm."""
        farm = store.get_farm(farm_id)
        if farm is None:
            raise HTTPException(status_code=404, detail="Farm not found.")
        if active.public_demo_mode and farm_id != DEMO_FARM_ID:
            owner = store.get_farm_owner(farm_id)
            session_id = resolve_session_id(request)
            if not session_id or owner != session_id:
                raise HTTPException(
                    status_code=403,
                    detail="Forbidden: testers can only view measurements for farm records created in their own session.",
                )
        rows = store.list_measurements(farm_id, kind=kind, limit=limit)
        trend = store.compute_ece_trend_summary(farm_id)
        return {
            "farm_id": farm_id,
            "measurements": rows,
            "ece_trend_summary": trend,
        }

    @app.post(
        "/api/v1/farms/{farm_id}/measurements",
        tags=["farms"],
        status_code=201,
        dependencies=[Depends(require_write_or_demo_session_auth)],
    )
    def add_farm_measurement(
        farm_id: str,
        payload: FarmMeasurementCreate,
        request: Request,
        store: FarmRepository = Depends(repo),
        active: Settings = Depends(current_settings),
    ) -> dict:
        """Record a dated irrigation-water ECw, laboratory soil ECe, or quarantined bulk soil EC reading (with EC25 compensation)."""
        if active.public_demo_mode:
            if active.demo_read_only_farms:
                raise HTTPException(
                    status_code=403,
                    detail="Public demonstration mode is read-only for farm persistence.",
                )
            if farm_id == DEMO_FARM_ID:
                raise HTTPException(
                    status_code=403,
                    detail="The shared synthetic demonstration farm cannot store user measurement rows in public demo mode.",
                )
            owner = store.get_farm_owner(farm_id)
            if owner is None:
                raise HTTPException(status_code=404, detail="Farm not found.")
            session_id = resolve_session_id(request)
            if not session_id or owner != session_id:
                raise HTTPException(
                    status_code=403,
                    detail="Forbidden: testers can only add measurements to farm records created in their own session.",
                )
        try:
            created = store.add_measurement(farm_id, payload)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Farm not found.") from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {
            "measurement": created,
            "ece_trend_summary": store.compute_ece_trend_summary(farm_id),
        }

    @app.get("/api/v1/scenarios", tags=["analysis"])
    def scenarios() -> dict:
        return {
            "note": "Demonstration scenarios use synthetic inputs. They are not Al Dhafra measurements.",
            "scenarios": list_scenarios(),
        }

    @app.post("/api/v1/analyze", tags=["analysis"])
    def analyze(payload: AnalysisRequest) -> dict:
        """Calculate crop water demand and, when supplied, screen one salinity reading."""
        return run_analysis(payload)

    @app.post("/api/v1/reports/export", tags=["analysis"])
    def export_report(payload: ReportExportRequest) -> Response:
        """Generate a deterministic SHA-256 hash-stamped HTML, Markdown, JSON, or CSV report."""
        analysis_result = run_analysis(payload.analysis)
        inputs_dict = payload.analysis.model_dump(mode="json")
        profile = payload.farm_profile or {
            "name": "Active scenario",
            "origin": payload.analysis.scenario_origin.value,
        }
        bundle = build_report(
            profile,
            analysis_result,
            inputs_dict,
            weather_meta=payload.weather_meta,
            lang=payload.lang,
            telemetry_stale=payload.telemetry_stale,
            telemetry_stale_note=payload.telemetry_stale_note,
        )
        if payload.style == "farmer" and payload.fmt in ("html", "md"):
            farmer_sum = build_farmer_summary(
                analysis_result,
                inputs_dict,
                profile,
                weather_meta=payload.weather_meta,
                lang=payload.lang,
            )
            content = render_farmer_summary_report(bundle, farmer_sum, payload.fmt, lang=payload.lang)
            fname = f"oasisguard_farmer_summary_{payload.lang}.{payload.fmt}"
        else:
            content = render_report(bundle, payload.fmt, lang=payload.lang)
            fname = f"oasisguard_report_{payload.lang}.{payload.fmt}"
        mime_map = {
            "html": "text/html; charset=utf-8",
            "md": "text/markdown; charset=utf-8",
            "json": "application/json; charset=utf-8",
            "csv": "text/csv; charset=utf-8",
        }
        return Response(
            content=content,
            media_type=mime_map[payload.fmt],
            headers={
                "Content-Disposition": f'attachment; filename="{fname}"',
                "X-OasisGuard-Input-Hash": bundle.input_hash,
            },
        )

    @app.post("/api/v1/virtual-farm/state", tags=["analysis"])
    def virtual_farm_state_endpoint(
        payload: AnalysisRequest,
        alternative_mode: Literal["best_feasible", "robust_mc", "s2_reference"] = Query(default="robust_mc"),
        lang: Literal["en", "ar"] = Query(default="en"),
        farm_name: str = Query(default="Al Dhafra Date Palm Block"),
    ) -> dict:
        """Return grounded deterministic + Monte Carlo state for the interactive Virtual Farm Simulator."""
        analysis_result = run_analysis(payload)
        vf = build_virtual_farm_state(
            analysis_result,
            payload.model_dump(mode="json"),
            farm_name=farm_name,
            alternative_mode=alternative_mode,
            lang=lang,
        )
        vf["historical_weather"] = load_verified_historical_weather()
        vf["analysis"] = analysis_result
        return vf

    @app.post("/api/v1/scenarios/{scenario_id}/run", tags=["analysis"])
    def run_scenario(scenario_id: str) -> dict:
        scenario = find_scenario(scenario_id)
        if scenario is None:
            raise HTTPException(status_code=404, detail="Demonstration scenario not found.")
        request = AnalysisRequest(**scenario["request"])
        result = run_analysis(request)
        result["demonstration"] = {
            "id": scenario["id"],
            "title": scenario["title"],
            "summary": scenario["summary"],
            "provenance": scenario["provenance"],
        }
        return result

    @app.get("/api/v1/weather/et0", tags=["weather"])
    def weather_et0(
        latitude: float = Query(ge=-90, le=90),
        longitude: float = Query(ge=-180, le=180),
        forecast_days: int = Query(default=1, ge=1, le=3),
        active: Settings = Depends(current_settings),
    ) -> dict:
        """Fetch FAO ET0 from Open-Meteo. On failure, no fallback number is returned."""
        try:
            return fetch_open_meteo_et0(active, latitude, longitude, forecast_days)
        except WeatherError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    @app.get("/api/v1/weather/resolve", tags=["weather"])
    def weather_resolve(
        latitude: float = Query(ge=-90, le=90),
        longitude: float = Query(ge=-180, le=180),
        forecast_days: int = Query(default=3, ge=1, le=3),
        mode: Literal["auto", "cache_only", "hargreaves"] = Query(default="auto"),
        tmax_c: float | None = Query(default=None, ge=-20, le=65),
        tmin_c: float | None = Query(default=None, ge=-30, le=55),
        doy: int | None = Query(default=None, ge=1, le=366),
        active: Settings = Depends(current_settings),
    ) -> dict:
        """Resolve FAO ET0 from live Open-Meteo, disk cache, or Hargreaves-Samani fallback."""
        try:
            return resolve_weather_et0(
                active,
                latitude,
                longitude,
                forecast_days=forecast_days,
                mode=mode,
                tmax_c=tmax_c,
                tmin_c=tmin_c,
                doy=doy,
            )
        except WeatherError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    @app.get("/api/v1/copilot/status", tags=["copilot"])
    def copilot_status(active: Settings = Depends(current_settings)) -> dict:
        """Report Copilot provider configuration without exposing credentials."""
        configured = bool(active.resolve_gemini_api_key())
        return {
            "provider": active.llm_provider,
            "model": active.gemini_model,
            "fallback_model": active.gemini_fallback_model,
            "api_key_configured": configured,
            "offline_fallback_available": True,
            "timeout_seconds": active.llm_timeout_seconds,
            "rate_limit_rpm": active.llm_rate_limit_rpm,
            "max_question_chars": active.llm_max_question_chars,
        }

    @app.post(
        "/api/v1/copilot/chat",
        tags=["copilot"],
        dependencies=[Depends(require_write_or_demo_session_auth)],
    )
    def copilot_chat(
        payload: CopilotChatRequest,
        request: Request,
        response: Response,
        active: Settings = Depends(current_settings),
    ) -> dict:
        """Grounded conversational assistant backed by the deterministic scientific engine."""
        if len(payload.question.strip()) > active.llm_max_question_chars:
            raise HTTPException(
                status_code=422,
                detail=f"Question exceeds max length of {active.llm_max_question_chars} characters.",
            )
        analysis_result = run_analysis(payload.analysis)
        client_host = request.client.host if request.client else "local"
        try:
            out = run_copilot_chat(
                question=payload.question,
                lang=payload.lang,
                analysis_inputs=payload.analysis.model_dump(mode="json"),
                analysis_result=analysis_result,
                settings=active,
                history=[h.model_dump() for h in payload.history],
                farm_profile=payload.farm_profile,
                weather_meta=payload.weather_meta,
                dashboard_context=payload.dashboard_context,
                offline_only=payload.offline_only,
                client_key=client_host,
                audience=payload.audience,
            )
            if out.get("correlation_id"):
                response.headers["X-OasisGuard-Correlation-Id"] = str(out["correlation_id"])
            return out
        except RateLimitExceeded as exc:
            raise HTTPException(status_code=429, detail=str(exc)) from exc

    @app.get("/api/v1/tts/status", tags=["copilot"])
    def tts_status(active: Settings = Depends(current_settings)) -> dict:
        """Report optional Gemini TTS configuration without exposing credentials."""
        return tts_status_payload(active)

    @app.post(
        "/api/v1/tts/synthesize",
        tags=["copilot"],
        dependencies=[Depends(require_write_or_demo_session_auth)],
    )
    async def tts_synthesize(
        payload: TtsSynthesizeRequest,
        request: Request,
        response: Response,
        active: Settings = Depends(current_settings),
    ) -> dict:
        """On-demand Gemini TTS synthesis with privacy consent gate, demo caching, rate limiting, and browser fallback."""
        client_host = request.client.host if request.client else "local"
        session_id = resolve_session_id(request)
        limiter_key = f"tts:{session_id or client_host}"
        try:
            out = await anyio.to_thread.run_sync(
                partial(
                    synthesize_tts_audio,
                    text=payload.text,
                    lang=payload.lang,
                    settings=active,
                    voice_name=payload.voice_name,
                    source_kind=payload.source_kind,
                    content_kind=payload.content_kind,
                    external_tts_consent=payload.external_tts_consent,
                    client_key=limiter_key,
                )
            )
            if out.get("correlation_id"):
                response.headers["X-OasisGuard-Correlation-Id"] = str(out["correlation_id"])
            return out
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except TtsRateLimitExceeded as exc:
            raise HTTPException(status_code=429, detail=str(exc)) from exc

    @app.post(
        "/api/v1/tts/preview",
        tags=["copilot"],
        dependencies=[Depends(require_write_or_demo_session_auth)],
    )
    async def tts_preview(
        payload: TtsPreviewRequest,
        request: Request,
        response: Response,
        active: Settings = Depends(current_settings),
    ) -> dict:
        """Cached short voice preview clip for comparing prebuilt Gemini advisor voices (Charon, Aoede, Sulafat)."""
        client_host = request.client.host if request.client else "local"
        session_id = resolve_session_id(request)
        limiter_key = f"tts:{session_id or client_host}"
        try:
            out = await anyio.to_thread.run_sync(
                partial(
                    synthesize_tts_preview,
                    lang=payload.lang,
                    voice_name=payload.voice_name,
                    settings=active,
                    client_key=limiter_key,
                )
            )
            if out.get("correlation_id"):
                response.headers["X-OasisGuard-Correlation-Id"] = str(out["correlation_id"])
            return out
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except TtsRateLimitExceeded as exc:
            raise HTTPException(status_code=429, detail=str(exc)) from exc

    @app.get("/api/v1/forecast/status", tags=["forecast"])
    def forecast() -> dict:
        return forecast_status()

    @app.get("/api/v1/iot/contract", tags=["iot"])
    def iot() -> dict:
        return sensor_contract()

    def _virtual_station_session_key(request: Request) -> str:
        sid = resolve_session_id(request)
        if sid:
            return f"auth:{sid}"
        raw_hdr = (request.headers.get("X-OasisGuard-Station-Session") or "").strip()
        if raw_hdr and len(raw_hdr) <= 96 and re.fullmatch(r"[A-Za-z0-9_-]+", raw_hdr):
            return f"client:{raw_hdr}"
        client_host = request.client.host if request.client else "local"
        return f"host:{client_host}"

    @app.get("/api/v1/iot/virtual-station/state", tags=["iot"])
    def virtual_station_state(request: Request) -> dict:
        """Return session-isolated deterministic Virtual Field Station telemetry state (SIMULATED TELEMETRY)."""
        store: VirtualStationSessionStore = request.app.state.virtual_stations
        return store.get_state(_virtual_station_session_key(request))

    @app.post("/api/v1/iot/virtual-station/control", tags=["iot"])
    def virtual_station_control(
        payload: VirtualStationControlRequest,
        request: Request,
    ) -> dict:
        """Control the deterministic Virtual Field Station simulator (start, pause, reset, step, set_scenario)."""
        store: VirtualStationSessionStore = request.app.state.virtual_stations
        try:
            return store.apply_control(
                session_key=_virtual_station_session_key(request),
                action=payload.action,
                scenario=payload.scenario,
                seed=payload.seed,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.post("/api/v1/iot/virtual-station/analyze", tags=["iot"])
    def virtual_station_analyze(
        payload: VirtualStationAnalyzeRequest,
        request: Request,
    ) -> dict:
        """Validate simulated ESP32 telemetry and forward ONLY valid inputs to the existing scientific analysis pipeline."""
        store: VirtualStationSessionStore = request.app.state.virtual_stations
        station_state = store.get_state(_virtual_station_session_key(request))
        frame = payload.telemetry_override if payload.telemetry_override is not None else station_state["latest"]
        validation = validate_telemetry_frame(frame)

        if not validation["valid_for_pipeline"]:
            return {
                "pipeline_status": "blocked_invalid_telemetry",
                "origin": Origin.simulated_telemetry.value,
                "label": "SIMULATED TELEMETRY",
                "is_simulated": True,
                "physical_hardware_connected": False,
                "actuation_enabled": False,
                "hardware_note": HARDWARE_HONESTY_NOTE,
                "bulk_ec_guardrail": BULK_EC_GUARDRAIL_NOTE,
                "telemetry": frame,
                "validation": validation,
                "mapped_inputs": None,
                "analysis": None,
            }

        # Strictly map ONLY valid irrigation-water EC25 (kind='ecw') and delivered irrigation volume.
        # Bulk soil EC is NEVER mapped to saturated-paste ECe.
        analysis_req = AnalysisRequest(
            tree_count=payload.tree_count,
            area_m2=payload.area_m2,
            et0_mm_per_day=payload.et0_mm_per_day,
            et0_origin=payload.et0_origin,
            kc=payload.kc,
            kc_origin=payload.kc_origin,
            efficiency_percent=payload.efficiency_percent,
            effective_rain_mm_per_day=payload.effective_rain_mm_per_day,
            rain_origin=payload.rain_origin,
            reported_irrigation_l_per_day=float(frame["delivered_irrigation_volume_l"]),
            reported_irrigation_origin=Origin.simulated_telemetry,
            irrigation_method=payload.irrigation_method,
            salinity=SalinityInput(
                kind=MeasurementKind.ecw,
                value_ds_m=float(frame["irrigation_water_ec25_ds_m"]),
                origin=Origin.simulated_telemetry,
                measured_at=frame.get("timestamp"),
                ecw_alert_ds_m=payload.ecw_alert_ds_m,
            ),
            drainage_evidence_confirmed=payload.drainage_evidence_confirmed,
            uncertainty=payload.uncertainty,
            scenario_id=f"virtual_station:{frame.get('scenario', 'normal')}",
            scenario_origin=Origin.simulated_telemetry,
        )
        analysis_result = run_analysis(analysis_req)
        return {
            "pipeline_status": "analyzed_simulated_telemetry",
            "origin": Origin.simulated_telemetry.value,
            "label": "SIMULATED TELEMETRY",
            "is_simulated": True,
            "physical_hardware_connected": False,
            "actuation_enabled": False,
            "hardware_note": HARDWARE_HONESTY_NOTE,
            "bulk_ec_guardrail": BULK_EC_GUARDRAIL_NOTE,
            "telemetry": frame,
            "validation": validation,
            "mapped_inputs": {
                "reported_irrigation_l_per_day": analysis_req.reported_irrigation_l_per_day,
                "reported_irrigation_origin": Origin.simulated_telemetry.value,
                "salinity_kind": MeasurementKind.ecw.value,
                "salinity_value_ds_m": analysis_req.salinity.value_ds_m if analysis_req.salinity else None,
                "salinity_origin": Origin.simulated_telemetry.value,
                "bulk_soil_ec_ds_m_observed": frame.get("bulk_soil_ec25_ds_m"),
                "bulk_soil_ec_used_as_lab_ece": False,
            },
            "analysis_request": analysis_req.model_dump(mode="json"),
            "analysis": analysis_result,
        }

    @app.post(
        "/api/v1/feedback",
        tags=["feedback"],
        status_code=201,
        dependencies=[Depends(require_write_or_demo_session_auth)],
    )
    def submit_feedback(
        payload: AnonymousFeedbackCreate,
        store: SqliteFeedbackRepository = Depends(fb_repo),
        active: Settings = Depends(current_settings),
    ) -> dict:
        """Record strictly anonymous usability feedback; persists durably to Supabase/webhook when configured."""
        supa_configured = bool(active.feedback_supabase_url and active.feedback_supabase_key)
        supa_saved = False
        supa_error: str | None = None
        if supa_configured:
            supa_saved, supa_error = insert_feedback_to_supabase_detailed(
                active.feedback_supabase_url,
                active.feedback_supabase_key,
                payload,
                table=active.feedback_supabase_table,
                app_version=APP_VERSION,
            )
        webhook_saved = forward_feedback_to_webhook(
            active.feedback_webhook_url, payload, app_version=APP_VERSION
        )
        durable = supa_saved or webhook_saved
        record = store.create_submission(payload, app_version=APP_VERSION, forwarded_to_external=durable)

        # Never report durable success when Supabase is configured and failed without an external fallback
        if supa_configured and not durable:
            raise HTTPException(
                status_code=502,
                detail=(
                    f"Durable Supabase feedback persistence failed ({supa_error or 'unknown error'}). "
                    "A temporary local copy was saved on the server; please check Render logs and Supabase config."
                ),
            )

        return {
            "accepted": True,
            "submitted_at": record["submitted_at"],
            "durable_external_stored": durable,
            "storage_backend": (
                "supabase"
                if supa_saved
                else ("webhook" if webhook_saved else "sqlite_local")
            ),
            "local_ephemeral_fallback": active.public_demo_mode and not durable,
        }

    def _load_feedback_rows(
        store: SqliteFeedbackRepository,
        active: Settings,
    ) -> tuple[list[dict], str]:
        if active.feedback_supabase_url and active.feedback_supabase_key:
            remote_rows = fetch_feedback_from_supabase(
                active.feedback_supabase_url,
                active.feedback_supabase_key,
                table=active.feedback_supabase_table,
            )
            if remote_rows is not None:
                return remote_rows, "supabase"
        return store.list_submissions(), "sqlite_local"

    @app.get(
        "/api/v1/feedback/summary",
        tags=["feedback"],
        dependencies=[Depends(require_internal_auth), Depends(require_feedback_admin)],
    )
    def feedback_summary(
        store: SqliteFeedbackRepository = Depends(fb_repo),
        active: Settings = Depends(current_settings),
    ) -> dict:
        """Protected anonymized summary for the team (never publicly accessible in cloud demo)."""
        rows, source = _load_feedback_rows(store, active)
        summary = build_anonymized_feedback_summary(rows)
        summary["storage_source"] = source
        return summary

    @app.get(
        "/api/v1/feedback/export",
        tags=["feedback"],
        dependencies=[Depends(require_internal_auth), Depends(require_feedback_admin)],
    )
    def feedback_export(
        fmt: Literal["md", "csv", "json"] = Query(default="md"),
        store: SqliteFeedbackRepository = Depends(fb_repo),
        active: Settings = Depends(current_settings),
    ) -> Response:
        """Export anonymized usability feedback summary as Markdown, CSV, or JSON."""
        rows, source = _load_feedback_rows(store, active)
        summary = build_anonymized_feedback_summary(rows)
        summary["storage_source"] = source
        content, media_type = render_feedback_export(summary, fmt=fmt)
        return Response(
            content=content,
            media_type=media_type,
            headers={"Content-Disposition": f'attachment; filename="oasisguard_feedback_summary.{fmt}"'},
        )

    @app.get("/api/v1/historical/weather", tags=["historical"])
    def historical_weather(
        limit: int | None = Query(default=None, ge=1, le=366),
        offset: int = Query(default=0, ge=0),
    ) -> dict:
        """Return the cached verified Al Dhafra historical weather archive with full provenance."""
        try:
            archive = load_historical_weather_archive()
        except (FileNotFoundError, ValueError) as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        days = archive["days"]
        sliced = days[offset : (offset + limit)] if limit is not None else days[offset:]
        return {
            **{k: v for k, v in archive.items() if k != "days"},
            "returned_day_count": len(sliced),
            "days": sliced,
        }

    @app.post("/api/v1/historical/simulate", tags=["historical"])
    async def historical_simulate(payload: HistoricalSimulationRequest) -> dict:
        """Compare fixed baseline, crop-only, and uncertainty-aware policies across verified Al Dhafra historical weather."""
        cfg = HistoricalSimulationConfig(
            area_m2=payload.area_m2,
            tree_count=payload.tree_count,
            kc=payload.kc,
            effective_rain_mm_per_day=payload.effective_rain_mm_per_day,
            efficiency_percent=payload.efficiency_percent,
            baseline_daily_liters=payload.baseline_daily_liters,
            ecw_ds_m=payload.ecw_ds_m,
            irrigation_method=payload.irrigation_method,
            farm_parameters_origin=payload.farm_parameters_origin,
            drainage_evidence_confirmed=payload.drainage_evidence_confirmed,
            has_recent_lab_ece=payload.has_recent_lab_ece,
            mc_samples=payload.mc_samples,
            seed=payload.seed,
            min_satisfaction_fraction=payload.min_satisfaction_fraction,
            max_water_failure_fraction=payload.max_water_failure_fraction,
            include_daily_timeline=payload.include_daily_timeline,
            include_visual_farm_frames=payload.include_visual_farm_frames,
            include_transient_salt_balance=payload.include_transient_salt_balance,
            initial_root_zone_ece_ds_m=payload.initial_root_zone_ece_ds_m,
            root_zone_water_capacity_mm=payload.root_zone_water_capacity_mm,
        )
        try:
            return await anyio.to_thread.run_sync(partial(run_historical_simulation, config=cfg))
        except (FileNotFoundError, ValueError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    static_dir = Path(__file__).parent / "static"
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

    @app.get("/manifest.json", include_in_schema=False)
    def pwa_manifest():
        return FileResponse(
            static_dir / "manifest.json",
            media_type="application/manifest+json",
        )

    @app.get("/icon.svg", include_in_schema=False)
    def pwa_icon():
        return FileResponse(
            static_dir / "icon.svg",
            media_type="image/svg+xml",
        )

    @app.get("/sw.js", include_in_schema=False)
    def pwa_service_worker():
        return FileResponse(
            static_dir / "sw.js",
            media_type="application/javascript",
            headers={"Cache-Control": "no-cache, must-revalidate"},
        )

    @app.get("/app", include_in_schema=False)
    @app.get("/app/", include_in_schema=False)
    def dashboard():
        return FileResponse(
            static_dir / "index.html",
            headers={"Cache-Control": "no-cache, must-revalidate"},
        )

    @app.get("/", include_in_schema=False)
    def root(request: Request):
        # Preserve legacy PWA launches (/?source=pwa) and dashboard deep links (/?page=...).
        params = request.query_params
        if params.get("source") == "pwa" or "page" in params:
            return FileResponse(
                static_dir / "index.html",
                headers={"Cache-Control": "no-cache, must-revalidate"},
            )
        return FileResponse(
            static_dir / "landing" / "index.html",
            headers={"Cache-Control": "no-cache, must-revalidate"},
        )

    return app
