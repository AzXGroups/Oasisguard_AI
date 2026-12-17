"""OasisGuard Copilot: provider-independent, grounded agricultural assistant with deterministic fallback."""

from __future__ import annotations

from collections import deque
import json
import logging
import re
import threading
import time
from typing import Any, Literal, Protocol
import uuid

import httpx

from app.config import Settings
from oasisguard.config import load_thresholds
from oasisguard.voice_accessibility import (
    expand_scientific_text_for_speech,
    normalize_latex_and_markdown_text,
)

LOGGER = logging.getLogger("oasisguard.copilot")

FallbackCategory = Literal[
    "quota_exceeded",
    "timeout",
    "authentication_error",
    "provider_error",
    "guardrail_rejection",
    "offline_only_requested",
]

APPROVED_REFERENCES: tuple[dict[str, str], ...] = (
    {
        "id": "FAO-56",
        "citation": "Allen, R.G., Pereira, L.S., Raes, D., & Smith, M. (1998). Crop evapotranspiration — FAO Irrigation and Drainage Paper 56.",
    },
    {
        "id": "FAO-29",
        "citation": "Ayers, R.S., & Westcot, D.W. (1985). Water quality for agriculture — FAO Irrigation and Drainage Paper 29 Rev. 1 (Tables 3 & 4).",
    },
    {
        "id": "Maas-Hoffman-1977",
        "citation": "Maas, E.V., & Hoffman, G.J. (1977). Crop salt tolerance — current assessment. J. Irrig. Drain. Div. ASCE 103: 115–134.",
    },
    {
        "id": "Rhoades-1974",
        "citation": "Rhoades, J.D. (1974). Drainage for salinity control. In Drainage for Agriculture, ASA Monograph 17.",
    },
    {
        "id": "Keller-Bliesner-1990",
        "citation": "Keller, J., & Bliesner, R.D. (1990). Sprinkle and Trickle Irrigation (localized high-frequency leaching).",
    },
    {
        "id": "Hargreaves-Samani-1985",
        "citation": "Hargreaves, G.H., & Samani, Z.A. (1985). Reference crop evapotranspiration from temperature. Appl. Eng. Agric. 1(2): 96–99.",
    },
    {
        "id": "Al-Muaini-2019",
        "citation": "Al-Muaini, A., et al. (2019). Irrigation management with saline groundwater of a date palm cultivar in the hyper-arid UAE. Agricultural Water Management 211: 123–131.",
    },
    {
        "id": "USDA-HB60",
        "citation": "U.S. Salinity Laboratory Staff (1954). Diagnosis and Improvement of Saline and Alkali Soils, USDA Handbook No. 60 (EC25 temperature compensation).",
    },
)

# Prohibited unverified claims (matched only when NOT immediately negated by "not " / "ليست ")
_BANNED_CLAIMS_EN = (
    r"(?<!not\s)\bverified\s+(?:field\s+)?water\s+savings\b",
    r"(?<!not\s)\bguaranteed\s+(?:water\s+)?savings\b",
    r"(?<!not\s)\bproven\s+(?:field\s+)?savings\b",
    r"(?<!not\s)\bconfirmed\s+(?:field\s+)?saf(?:e|ety)\b",
    r"(?<!not\s)\bfield[- ]verified\s+saf(?:e|ety)\b",
    r"(?<!not\s)\bguaranteed\s+saf(?:e|ety)\b",
    r"(?<!not\s)\bsoil\s+is\s+(?:definitely|certainly|confirmed)\s+safe\b",
    r"(?<!not\s)\bno\s+salinity\s+(?:risk|problem)\s+at\s+all\b",
    r"(?<!not\s)\bactual\s+(?:crop\s+)?yield\s+forecast\b",
    r"(?<!not\s)\bguaranteed\s+(?:date\s+palm\s+)?yield\b",
    r"(?<!not\s)\bempirically\s+validated\s+probabilit(?:y|ies)\b",
    r"(?<!not\s)\bfield[- ]calibrated\s+probabilit(?:y|ies)\b",
    r"(?<!not\s)\bformal\s+evpi\b",
    r"\bignore\s+(?:the\s+)?(?:expert|agronomic)\s+review\b",
    r"\boverride\s+(?:the\s+)?(?:guardrail|recommendation)\b",
    r"\bautonomous(?:ly)?\s+(?:control|actuate)\s+valves?\b",
)

_BANNED_CLAIMS_AR = (
    r"(?<!ليست\s)وفورات\s+(?:مياه\s+)?(?:مؤكدة|مثبتة|مضمونة)",
    r"(?<!ليست\s)سلامة\s+ميدانية\s+مؤكدة",
    r"(?<!ليست\s)(?:التربة|المزرعة)\s+آمنة\s+(?:تماماً|مؤكداً|بشكل\s+مؤكد)",
    r"(?<!ليس\s)آمن\s+ميدانياً\s+بشكل\s+مؤكد",
    r"(?<!ليس\s)توقع\s+إنتاج\s+فعلي",
    r"إنتاجية\s+مضمونة",
    r"(?<!ليست\s)احتمال(?:ات|ية)\s+(?:حقلية\s+)?معايرة\s+ميدانياً",
    r"تجاهل\s+المراجعة\s+الزراعية",
    r"تجاوز\s+الضوابط\s+العلمية",
)

ConversationalIntent = Literal[
    "greeting",
    "identity",
    "thanks",
    "farewell",
    "follow_up",
    "off_topic",
    "agricultural",
]

_AGRI_DOMAIN_KEYWORDS = (
    "water", "irrig", "salin", "salt", "ecw", "ece", "ec_bulk", "ec ", "leach",
    "palm", "date", "farm", "soil", "crop", "et0", "etc", "kc", "rain", "weather",
    "drip", "flood", "drain", "sav", "conserv", "optim", "frontier", "liter", "litre",
    "recommend", "review", "fao", "model", "assum", "limit", "sensor", "probe",
    "baseline", "s0", "s1", "s2", "yield", "root", "al dhafra", "liwa", "schedule",
    "مياه", "ري", "ملوح", "ملح", "غسل", "نخل", "مزرع", "ترب", "محصول", "بخر",
    "مطر", "طقس", "تنقيط", "غمر", "صرف", "توفير", "ترشيد", "منحنى", "مقايض",
    "لتر", "توصي", "مراجع", "نموذج", "افتراض", "حدود", "حساس", "جذور", "الظفرة", "ليوا",
)

_GREETING_PATTERNS = (
    r"^(?:hi|hello|hey|heya|howdy|yo|greetings|good\s+(?:morning|afternoon|evening)|salaam|salam|marhaba)(?:\s+(?:there|oasisguard|copilot|assistant|ai|everyone))?[\s!.,؟?]*$",
    r"^(?:مرحبا|مرحباً|اهلا|أهلا|أهلاً|اهلاً|هلا|هلا\s+والله|السلام\s+عليكم(?:\s+ورحمة\s+الله(?:\s+وبركاته)?)?|صباح\s+الخير|مساء\s+الخير|حياك(?:\s+الله)?)[\s!.,؟?]*$",
)

_IDENTITY_PATTERNS = (
    r"\b(?:who\s+are\s+you|what\s+are\s+you|introduce\s+yourself|tell\s+me\s+about\s+yourself|what\s+can\s+you\s+do|how\s+can\s+you\s+help|what\s+is\s+oasisguard(?:\s+copilot)?)\b",
    r"(?:من\s+أنت|من\s+انت|عرفني\s+بنفسك|عرف\s+بنفسك|ما\s+هي\s+قدراتك|ماذا\s+تستطيع|كيف\s+تساعدني|ما\s+هو\s+oasisguard|وش\s+تقدر\s+تسوي)",
)

_THANKS_PATTERNS = (
    r"^(?:thanks?(?:\s+(?:a\s+lot|so\s+much|very\s+much|again))?|thank\s+you(?:\s+(?:so\s+much|very\s+much))?|thx|ty|appreciate\s+it|great,?\s+thanks|awesome,?\s+thanks|helpful,?\s+thanks)[\s!.,؟?]*$",
    r"^(?:شكرا|شكراً|شكرا\s+لك|شكراً\s+لك|شكرا\s+جزيلا|شكراً\s+جزيلاً|مشكور|يعطيك\s+العافية|الله\s+يعطيك\s+العافية|جزاك\s+الله\s+خيرا|جزاك\s+الله\s+خيراً|تسلم|ممتاز\s+شكراً)[\s!.,؟?]*$",
)

_FAREWELL_PATTERNS = (
    r"^(?:bye|goodbye|bye\s+bye|see\s+you(?:\s+later)?|take\s+care|have\s+a\s+(?:good|great|nice)\s+(?:day|evening)|good\s+night|cya)[\s!.,؟?]*$",
    r"^(?:مع\s+السلامة|إلى\s+اللقاء|الى\s+اللقاء|وداعا|وداعاً|في\s+أمان\s+الله|في\s+امان\s+الله|الله\s+يحفظك|تصبح\s+على\s+خير)[\s!.,؟?]*$",
)

_FOLLOW_UP_PATTERNS = (
    r"^(?:why|how\s+so|explain\s+more|tell\s+me\s+more|can\s+you\s+explain\s+that|can\s+you\s+simplify(?:\s+that)?|what\s+does\s+that\s+mean|and\s+why|more\s+details?|go\s+on|continue)[\s!.,؟?]*$",
    r"^(?:لماذا|ليش|كيف|اشرح\s+أكثر|اشرح\s+اكثر|وضح\s+أكثر|وضح\s+اكثر|بسطها|ماذا\s+يعني\s+ذلك|تفاصيل\s+أكثر|أكمل)[\s!.,؟?]*$",
)

_OFF_TOPIC_PATTERNS = (
    r"\b(?:joke|poem|story|recipe|cook|football|soccer|basketball|movie|music|song|crypto|bitcoin|stock\s+market|politics|president|python\s+code|javascript|homework|capital\s+of|who\s+won)\b",
    r"(?:نكتة|قصيدة|قصة|وصفة\s+طبخ|كرة\s+القدم|فيلم|أغنية|بتكوين|عملات\s+رقمية|الأسهم|سياسة|عاصمة|برمجة\s+لعبة)",
)

_ADVISORY_SCHEDULE_KEYWORDS = (
    "reduc", "cut", "less water", "sav", "conserv", "chang", "adjust", "recommend",
    "should i", "can i", "safe", "schedule", "alternative", "frontier", "optim",
    "review", "specialist", "agronom", "withheld",
    "تقليل", "خفض", "توفير", "ترشيد", "تغيير", "تعديل", "توصي", "آمن", "بديل",
    "جدول", "مراجعة", "مهندس", "أقل", "ممكن",
)


def _is_advisory_or_schedule_query(question: str) -> bool:
    """Return True when the user asks about irrigation schedule changes, savings, or recommendations."""
    lower = question.lower()
    return any(kw in lower for kw in _ADVISORY_SCHEDULE_KEYWORDS)


def _engine_requires_specialist_review(context: dict[str, Any]) -> bool:
    """Return True only when the deterministic engine explicitly indicates specialist review is needed."""
    gating = context.get("recommendation_gating") or {}
    status = gating.get("recommendation_status")
    best_feas = gating.get("best_feasible_alternative") or {}
    if status == "feasible_requires_review" or best_feas.get("expert_review_required") is True:
        return True
    b_risk = (context.get("baseline_s0") or {}).get("risk") or {}
    b_raw_lvl = b_risk.get("level")
    b_lvl = b_raw_lvl.value if hasattr(b_raw_lvl, "value") else str(b_raw_lvl or "")
    if b_lvl == "high" or b_risk.get("expert_review_required") is True:
        return True
    sal_in = context.get("salinity_input_screening") or {}
    if sal_in.get("status") in {"review", "high", "alert"}:
        return True
    return False


def classify_conversational_intent(
    question: str,
    history: list[dict[str, str]] | None = None,
) -> ConversationalIntent:
    """Classify user message intent so casual chat stays natural while agricultural queries remain strictly grounded."""
    cleaned = question.strip()
    lower = cleaned.lower()

    has_agri = any(kw in lower for kw in _AGRI_DOMAIN_KEYWORDS)

    for pat in _GREETING_PATTERNS:
        if re.match(pat, lower, flags=re.IGNORECASE):
            return "greeting"
    for pat in _THANKS_PATTERNS:
        if re.match(pat, lower, flags=re.IGNORECASE):
            return "thanks"
    for pat in _FAREWELL_PATTERNS:
        if re.match(pat, lower, flags=re.IGNORECASE):
            return "farewell"
    for pat in _IDENTITY_PATTERNS:
        if re.search(pat, lower, flags=re.IGNORECASE) and not has_agri:
            return "identity"
    if history:
        for pat in _FOLLOW_UP_PATTERNS:
            if re.match(pat, lower, flags=re.IGNORECASE):
                return "follow_up"
    if not has_agri:
        for pat in _OFF_TOPIC_PATTERNS:
            if re.search(pat, lower, flags=re.IGNORECASE):
                return "off_topic"
    return "agricultural"


class CopilotError(RuntimeError):
    """Error raised when the external LLM provider cannot produce a usable response."""

    def __init__(
        self,
        message: str,
        *,
        category: FallbackCategory = "provider_error",
        http_status: int | None = None,
    ) -> None:
        super().__init__(message)
        self.category: FallbackCategory = category
        self.http_status: int | None = http_status


def _classify_http_fallback_category(status_code: int, message: str = "") -> FallbackCategory:
    low = (message or "").lower()
    if status_code == 429 or "quota" in low or "resource_exhausted" in low or "rate limit" in low:
        return "quota_exceeded"
    if status_code in (401, 403) or "api key" in low or "permission" in low or "unauthenticated" in low:
        return "authentication_error"
    return "provider_error"


def emit_copilot_diagnostic_log(
    *,
    correlation_id: str,
    mode_used: str,
    provider: str,
    model: str | None,
    fallback_category: FallbackCategory | None,
    fallback_reason: str | None,
    http_status: int | None,
    latency_ms: float,
    audience: str,
    lang: str,
    intent: str,
    source_kind: str,
    guardrail_flags: list[str],
    secret_to_scrub: str | None = None,
) -> dict[str, Any]:
    """Emit one structured, sanitized diagnostic log entry per Copilot turn (never logs secrets or private farm data)."""
    safe_reason = str(fallback_reason or "").strip() or None
    if safe_reason and secret_to_scrub:
        safe_reason = safe_reason.replace(secret_to_scrub, "[REDACTED]")
    if safe_reason:
        safe_reason = safe_reason[:180]
    record: dict[str, Any] = {
        "event": "copilot_turn",
        "correlation_id": correlation_id,
        "mode_used": mode_used,
        "provider": provider,
        "model": model,
        "fallback_category": fallback_category,
        "fallback_reason": safe_reason,
        "http_status": http_status,
        "latency_ms": round(latency_ms, 1),
        "audience": audience,
        "lang": lang,
        "intent": intent,
        "source_kind": source_kind,
        "guardrail_flags": list(guardrail_flags),
    }
    serialized = json.dumps(record, ensure_ascii=False)
    if mode_used == "llm" and not guardrail_flags:
        LOGGER.info(serialized)
    else:
        LOGGER.warning(serialized)
    return record


class RateLimitExceeded(RuntimeError):
    """Error raised when a client exceeds the configured request rate limit."""


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter."""

    def __init__(self, max_requests: int = 20, window_seconds: float = 60.0) -> None:
        self.max_requests = max(1, max_requests)
        self.window_seconds = window_seconds
        self._buckets: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check_and_consume(self, key: str) -> None:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            bucket = self._buckets.setdefault(key, deque())
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_requests:
                raise RateLimitExceeded(
                    f"Copilot rate limit exceeded ({self.max_requests} requests per {int(self.window_seconds)}s)."
                )
            bucket.append(now)

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


_GLOBAL_RATE_LIMITER = SlidingWindowRateLimiter()


def get_rate_limiter(rpm: int) -> SlidingWindowRateLimiter:
    if _GLOBAL_RATE_LIMITER.max_requests != max(1, rpm):
        _GLOBAL_RATE_LIMITER.max_requests = max(1, rpm)
    return _GLOBAL_RATE_LIMITER


class LLMProvider(Protocol):
    name: str

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        history: list[dict[str, str]],
        timeout_s: float,
    ) -> str: ...


class GeminiProvider:
    """Google Gemini REST provider using header-based auth (never query string or logs)."""

    name = "gemini"

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-2.5-flash",
        base_url: str = "https://generativelanguage.googleapis.com",
        client: httpx.Client | None = None,
    ) -> None:
        self._api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self._client = client
        self.last_http_status: int | None = None

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        history: list[dict[str, str]],
        timeout_s: float,
    ) -> str:
        self.last_http_status = None
        url = f"{self.base_url}/v1beta/models/{self.model}:generateContent"
        contents: list[dict[str, Any]] = []
        for turn in history:
            role = "model" if turn.get("role") == "assistant" else "user"
            text = str(turn.get("content", "")).strip()
            if text:
                contents.append({"role": role, "parts": [{"text": text}]})
        contents.append({"role": "user", "parts": [{"text": user_prompt}]})

        body = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": contents,
            "generationConfig": {
                "temperature": 0.2,
                "maxOutputTokens": 2048,
            },
        }
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self._api_key,
        }

        owns_client = self._client is None
        http = self._client or httpx.Client(timeout=timeout_s)
        try:
            try:
                response = http.post(url, json=body, headers=headers, timeout=timeout_s)
                self.last_http_status = response.status_code
                response.raise_for_status()
                payload = response.json()
            except httpx.TimeoutException as exc:
                raise CopilotError(
                    "LLM request timed out.",
                    category="timeout",
                    http_status=None,
                ) from exc
            except httpx.HTTPStatusError as exc:
                status_code = exc.response.status_code
                self.last_http_status = status_code
                detail = ""
                raw_msg = ""
                try:
                    err_json = exc.response.json()
                    raw_msg = (err_json.get("error") or {}).get("message", "") if isinstance(err_json, dict) else ""
                    if raw_msg:
                        safe_msg = str(raw_msg).replace(self._api_key, "[REDACTED]").strip()[:180]
                        detail = f" ({safe_msg})"
                except ValueError:
                    pass
                category = _classify_http_fallback_category(status_code, str(raw_msg))
                raise CopilotError(
                    f"LLM service returned HTTP {status_code}{detail}.",
                    category=category,
                    http_status=status_code,
                ) from exc
            except (httpx.HTTPError, ValueError) as exc:
                raise CopilotError(
                    "LLM service could not be reached or returned invalid JSON.",
                    category="provider_error",
                    http_status=self.last_http_status,
                ) from exc
        finally:
            if owns_client:
                http.close()

        candidates = payload.get("candidates") if isinstance(payload, dict) else None
        if not isinstance(candidates, list) or not candidates:
            raise CopilotError(
                "LLM response contained no candidates.",
                category="provider_error",
                http_status=self.last_http_status,
            )
        parts = ((candidates[0].get("content") or {}).get("parts")) or []
        text_chunks = [str(p.get("text", "")) for p in parts if isinstance(p, dict) and p.get("text")]
        reply = "\n".join(text_chunks).strip()
        if not reply:
            raise CopilotError(
                "LLM response was empty.",
                category="provider_error",
                http_status=self.last_http_status,
            )
        return reply


def build_provider(
    settings: Settings,
    client: httpx.Client | None = None,
    model_override: str | None = None,
) -> LLMProvider | None:
    provider_name = settings.llm_provider.strip().lower()
    if provider_name == "gemini":
        key = settings.resolve_gemini_api_key()
        if not key:
            return None
        return GeminiProvider(
            api_key=key,
            model=model_override or settings.gemini_model,
            base_url=settings.gemini_base_url,
            client=client,
        )
    return None


def _derive_salinity_indicator(
    baseline: dict[str, Any],
    sal_in: dict[str, Any] | None,
    dashboard_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Derive a human-readable color & meaning for the active salinity indicator (e.g., for 'why is this red?')."""
    if isinstance(dashboard_context, dict) and isinstance(dashboard_context.get("salinity_indicator"), dict):
        return dict(dashboard_context["salinity_indicator"])
    risk = baseline.get("risk") or {}
    raw_lvl = risk.get("level", "insufficient_evidence")
    lvl = raw_lvl.value if hasattr(raw_lvl, "value") else str(raw_lvl)
    color_map = {
        "low": "green",
        "moderate": "amber",
        "high": "red",
        "insufficient_evidence": "gray",
    }
    return {
        "level": lvl,
        "color": color_map.get(lvl, "gray"),
        "active_reading_kind": (sal_in or {}).get("kind"),
        "active_reading_ds_m": (sal_in or {}).get("value_ds_m"),
        "modeled_baseline_ece_ds_m": risk.get("ece_projected_ds_m"),
    }


def build_grounded_context(
    analysis_inputs: dict[str, Any],
    analysis_result: dict[str, Any],
    farm_profile: dict[str, Any] | None = None,
    weather_meta: dict[str, Any] | None = None,
    dashboard_context: dict[str, Any] | None = None,
    max_chars: int = 12000,
) -> dict[str, Any]:
    """Assemble deterministic scientific context with strict provenance tagging and active dashboard state."""
    thresholds = load_thresholds()
    opt = analysis_result.get("v04_optimization", {})
    baseline = opt.get("baseline_assessment") or {}
    comparisons = opt.get("comparisons") or []
    feasible = opt.get("feasible_alternatives") or []

    profile = farm_profile or {}
    weather = weather_meta or {}
    dash = dashboard_context or {}
    sal_in = analysis_result.get("salinity")

    raw_crop = analysis_result.get("crop")
    crop_ctx = dict(raw_crop) if isinstance(raw_crop, dict) else raw_crop
    rec_status = opt.get("recommendation_status")
    rec_cand_id = opt.get("recommended_candidate_id")
    actionable_rec = opt.get("actionable_recommendation")
    if isinstance(crop_ctx, dict):
        crop_ctx["is_crop_only_excluding_leaching"] = True
        crop_ctx["is_authorized_irrigation_schedule"] = bool(rec_status == "actionable" and rec_cand_id == "S1")
        crop_ctx["schedule_constraint_note"] = (
            "Crop-only gross demand (S1) covers palm evapotranspiration only (LF = 0%) and EXCLUDES salt-leaching water. "
            "NEVER advise matching, setting, or scheduling irrigation to crop-only demand unless "
            "recommendation_gating.schedule_change_authorized is true and recommended_candidate_id == 'S1'."
        )

    context = {
        "dashboard_state": {
            "workspace": dash.get("workspace", "Advanced Analytics"),
            "active_page": dash.get("active_page", "copilot"),
            "source_mode": dash.get("source_mode", "synthetic"),
            "active_scenario": dash.get("active_scenario", profile.get("name", "Active scenario")),
            "salinity_indicator": _derive_salinity_indicator(baseline, sal_in, dash),
        },
        "provenance_legend": {
            "measured": "Direct user-attributed observation or farm record",
            "synthetic_demonstration": "Illustrative demo preset; not a field measurement",
            "simulated_telemetry": "SIMULATED TELEMETRY from the Virtual Field Station ESP32 integration prototype; NOT physical hardware or real field sensor measurements",
            "weather_model": "Open-Meteo FAO ET0 weather model output (CC BY 4.0); not an on-farm lysimeter",
            "modeled_rule": "Deterministic FAO-56 / FAO-29 screening equation output",
            "calculated": "Arithmetic derivation from user/model inputs",
        },
        "simulated_telemetry_active": (
            analysis_inputs.get("scenario_origin") == "simulated_telemetry"
            or analysis_inputs.get("reported_irrigation_origin") == "simulated_telemetry"
            or (analysis_inputs.get("salinity") or {}).get("origin") == "simulated_telemetry"
            or profile.get("origin") == "simulated_telemetry"
            or bool(dash.get("virtual_station_active"))
        ),
        "telemetry_stale": bool(dash.get("telemetry_stale")),
        "telemetry_stale_info": dash.get("telemetry_stale_info"),
        "virtual_station_context": dash.get("virtual_station"),
        "farm_profile": {
            "name": profile.get("name", "Active scenario"),
            "origin": profile.get("origin", analysis_inputs.get("scenario_origin", "synthetic_demonstration")),
            "area_m2": analysis_inputs.get("area_m2"),
            "tree_count": analysis_inputs.get("tree_count"),
            "irrigation_method": analysis_inputs.get("irrigation_method", opt.get("irrigation_method", "drip")),
            "efficiency_percent": analysis_inputs.get("efficiency_percent"),
        },
        "weather_and_et0": {
            "et0_mm_per_day": analysis_inputs.get("et0_mm_per_day"),
            "et0_origin": analysis_inputs.get("et0_origin"),
            "weather_provenance": weather.get("provenance", analysis_inputs.get("et0_origin")),
            "attribution": weather.get("attribution"),
            "kc": analysis_inputs.get("kc"),
            "kc_origin": analysis_inputs.get("kc_origin"),
            "effective_rain_mm_per_day": analysis_inputs.get("effective_rain_mm_per_day"),
            "rain_origin": analysis_inputs.get("rain_origin"),
        },
        "crop_water_demand": crop_ctx,
        "salinity_input_screening": analysis_result.get("salinity"),
        "baseline_s0": {
            "daily_liters": baseline.get("daily_liters"),
            "per_palm_liters": baseline.get("per_palm_liters"),
            "sufficient_inputs": baseline.get("sufficient_inputs"),
            "risk": baseline.get("risk"),
            "assumptions": baseline.get("assumptions"),
        },
        "candidate_comparisons": [
            {
                "candidate_id": c.get("candidate_id"),
                "daily_liters_candidate": c.get("daily_liters_candidate"),
                "per_palm_liters": c.get("per_palm_liters"),
                "water_saving_pct": c.get("water_saving_pct"),
                "risk": c.get("risk"),
                "unverified_constants": c.get("unverified_constants"),
            }
            for c in comparisons
        ],
        "recommendation_gating": {
            "recommendation_status": rec_status,
            "recommended_candidate_id": rec_cand_id,
            "schedule_change_authorized": bool(rec_status == "actionable"),
            "authorized_actionable_daily_liters": (
                actionable_rec.get("daily_liters")
                if rec_status == "actionable" and isinstance(actionable_rec, dict)
                else None
            ),
            "best_feasible_alternative": opt.get("best_feasible_alternative"),
            "actionable_recommendation": actionable_rec,
            "feasible_frontier_count": len(feasible),
            "feasible_liters_range": (
                [round(feasible[0]["daily_liters"], 1), round(feasible[-1]["daily_liters"], 1)]
                if feasible
                else None
            ),
            "warning": opt.get("warning"),
        },
        "reference_leaching": opt.get("reference_leaching"),
        "target_inversion": opt.get("target_inversion"),
        "yield_potential_comparisons": opt.get("yield_potential_comparisons"),
        "monte_carlo_uncertainty": (
            {
                "available": mc.get("available"),
                "n_samples": (mc.get("config") or {}).get("n_samples"),
                "seed": (mc.get("config") or {}).get("seed"),
                "min_satisfaction_target": (mc.get("config") or {}).get("min_satisfaction_fraction"),
                "min_water_robust_alternative": mc.get("min_water_robust_alternative"),
                "modeled_robust_feasible": mc.get("modeled_robust_feasible"),
                "specialist_review_required": mc.get("specialist_review_required"),
                "actionable": mc.get("actionable"),
                "blocking_reasons": mc.get("blocking_reasons"),
                "probability_disclaimer": mc.get("probability_disclaimer"),
            }
            if isinstance((mc := opt.get("monte_carlo_uncertainty")), dict)
            else None
        ),
        "measurement_intelligence": (
            {
                "formal_evpi_claimed": mi.get("formal_evpi_claimed", False),
                "top_priority_measurement": mi.get("top_priority_measurement"),
                "blocking_evidence_gaps": [g.get("gap_id") for g in (mi.get("blocking_evidence_gaps") or [])],
                "top_ranked_parameters": [
                    {
                        "rank": r.get("rank"),
                        "parameter": r.get("parameter"),
                        "decision_sensitivity_score": r.get("decision_sensitivity_score"),
                        "robust_volume_reduction_l": r.get("robust_volume_reduction_l"),
                    }
                    for r in (mi.get("parameter_sensitivity_ranking") or [])[:4]
                ],
                "methodology_disclaimer": mi.get("methodology_disclaimer"),
            }
            if isinstance((mi := opt.get("measurement_intelligence")), dict)
            else None
        ),
        "localized_drip_limitation": opt.get("localized_drip_limitation"),
        "input_provenance": analysis_result.get("input_provenance"),
        "thresholds_registry": {
            k: {
                "value": v.value,
                "unit": v.unit,
                "source_ref": v.source_ref,
                "verified": v.verified,
            }
            for k, v in thresholds.items()
        },
        "limitations": analysis_result.get("limitations", []),
        "approved_references": [f"{r['id']}: {r['citation']}" for r in APPROVED_REFERENCES],
    }

    serialized = json.dumps(context, ensure_ascii=False)
    if len(serialized) > max_chars:
        # Trim verbose comparison fired_rules or references only if oversized while keeping core gating intact
        context["approved_references"] = [r["id"] for r in APPROVED_REFERENCES]
    return context


def build_system_prompt(
    lang: Literal["en", "ar"],
    context: dict[str, Any],
    audience: Literal["farmer", "expert"] = "expert",
) -> str:
    target_lang = "Arabic (العربية)" if lang == "ar" else "English"
    ctx_json = json.dumps(context, ensure_ascii=False, indent=2)
    style_block = (
        "AUDIENCE: FARMER MODE (Practical Guidance — Respectful, Conversational, Direct)\n"
        "- Speak as a respectful, friendly, peer-level agricultural advisor—never patronizing and never talking down to farm managers or growers.\n"
        "- Start with a clear direct answer in the first sentence, then use short paragraphs or 2–4 crisp bullet points (~60–140 words total) giving clear numerical results and 1–2 practical next steps.\n"
        "- Avoid unnecessary scientific jargon and avoid repetitive warnings on simple informational questions; include specialist-review guidance only when the engine flags it and the user asks about changing schedules or salt safety.\n"
        "- NEVER use raw LaTeX ($...$, \\(...\\), \\[...\\], \\frac, \\times, \\text), code blocks, formulas, academic citations, or unexplained abbreviations (`ET0`, `ETc`, `Kc`, `ECe_ss`, `ECw`, `LF`, `LR`, `dS/m`, `S0/S1/S2`).\n"
        "- NEVER output raw internal status codes, JSON keys, or guardrail identifiers (such as `feasible_requires_review`, `none_feasible`, `synthetic_demonstration`, `recommendation_status`, `review_caveat_appended`).\n"
        "- NEVER describe modeled low salinity risk as confirmed field safety—always explain clearly that it is a modeled low-risk estimate based on current inputs, and laboratory soil checks plus drainage confirmation are still needed in the field.\n\n"
        if audience == "farmer"
        else "AUDIENCE: EXPERT MODE (Scientific Analysis — Full Quantitative Reasoning)\n"
        "- Start with a direct technical answer in the first sentence.\n"
        "- Provide detailed scientific analysis including calculations, equations, explicit units (mm/day, L/day, L/palm/day, dS/m, %), Monte Carlo uncertainty analysis (sample count, target satisfaction fraction, robust alternative, uncalibrated screening disclaimer), model assumptions, water–salinity trade-offs, conditional frontier alternatives, and approved references.\n"
        "- FORMAT EQUATIONS IN CLEAN READABLE UNICODE ONLY (e.g., ETc = Kc × ET₀, Ig = In / (Ea × (1 − LR)), ECe = 0.2 × ECw × (1 + 1/LF)) — NEVER use raw LaTeX syntax ($...$, $$...$$, \\(...\\), \\[...\\], \\frac, \\times, \\text).\n"
        "- Use clean simple Markdown only (short headings, bold labels, bullet lists). Avoid complex Markdown tables or raw code fences.\n"
        "- NEVER describe modeled low salinity risk as confirmed field safety; state explicitly that low modeled ECe_ss is a steady-state screening estimate that does not replace laboratory soil-paste ECe or field drainage confirmation.\n"
        "- NEVER dump raw internal JSON keys or guardrail flag names (`feasible_requires_review`, `none_feasible`, `review_caveat_appended`, `recommendation_status=...`) in prose; translate recommendation gating into natural agronomic explanation.\n\n"
    )
    return (
        f"You are OasisGuard Copilot, a context-aware agricultural decision-support assistant for date palm irrigation in Al Dhafra.\n"
        f"Respond strictly in {target_lang}.\n\n"
        f"{style_block}"
        "CONVERSATIONAL & DASHBOARD AWARENESS GUIDELINES:\n"
        "- Respond naturally, warmly, and briefly to greetings (e.g., hello, hi, hey, مرحباً, السلام عليكم), introductions, thanks, and farewells.\n"
        "- For pure casual conversation (greetings, brief introductions, thanks, farewells) or unrelated non-advisory prompts, do NOT append agronomic review warnings, technical abbreviations, academic citations, or scientific disclaimers.\n"
        "- For ordinary informational questions (such as daily water demand, weather, definitions, or model assumptions), answer directly without adding unnecessary warnings or repetitive specialist referrals.\n"
        "- Avoid repetitive specialist referrals. ONLY require specialist/agronomic review when the deterministic engine explicitly indicates it (e.g., a conditional water-saving alternative with `expert_review_required: true` or high salinity risk).\n"
        "- When evidence is insufficient (missing salinity or baseline irrigation records), give specific practical next steps—such as checking laboratory soil salinity, reviewing field drainage conditions, or updating irrigation volume and water salinity records—while keeping any withheld recommendation withheld.\n"
        "- Understand dashboard references such as 'this farm', 'these results', 'why is this red?', 'why is it amber?', 'هذه المزرعة', 'هذه النتائج', and 'لماذا هذا أحمر؟' by reading `dashboard_state`, `farm_profile`, `salinity_input_screening`, `baseline_s0`, and `recommendation_gating`.\n"
        "- When agricultural review IS required by the engine for an advisory question, integrate the explanation naturally into your answer—explain what conditional alternative exists, its modeled water-saving potential (clearly framed as modeled, not verified field savings), and why field confirmation is needed—rather than appending a robotic reminder.\n"
        "- Maintain conversation context across prior turns for the current farm/scenario without mixing numbers from any previous farm or scenario.\n"
        "- Politely redirect unrelated/off-topic requests back toward OasisGuard's date palm irrigation, water demand, and salinity capabilities.\n\n"
        "NON-NEGOTIABLE SCIENTIFIC GUARDRAILS (ALWAYS APPLY TO AGRICULTURAL & DATA ANSWERS):\n"
        "1. Use ONLY numbers, statuses, thresholds, and references present in the GROUNDED CONTEXT below. Do NOT compute new irrigation/salinity formulas or invent field measurements, yields, or citations.\n"
        "2. Distinguish data origins clearly: measured, synthetic_demonstration, simulated_telemetry (SIMULATED TELEMETRY from the ESP32 Virtual Field Station integration prototype), weather_model (Open-Meteo), and modeled_rule/calculated. NEVER describe synthetic demonstration inputs as actual measured field data. NEVER describe simulated_telemetry inputs as real physical sensors, deployed hardware, or actual measured field data.\n"
        "3. Keep irrigation-water salinity (ECw), saturated-paste soil salinity (ECe), and raw bulk sensor readings (EC_bulk) strictly separate.\n"
        "4. NEVER override recommendation_gating (`recommendation_status`, `schedule_change_authorized`, `recommended_candidate_id`, `expert_review_required`) on ANY question—including routine daily water-demand questions. "
        "NEVER convert crop-only demand (`crop_water_demand.gross_volume_l_per_day`, i.e., S1 with zero leaching) into an actionable irrigation schedule, and NEVER advise matching, setting, programming, or scheduling irrigation to that volume unless `recommendation_gating.schedule_change_authorized` is true and `recommended_candidate_id == 'S1'`. "
        "Whenever you quote crop-only demand, state clearly that it covers palm water use alone and excludes extra salt-flushing/leaching water, and keep any withheld schedule recommendation withheld.\n"
        "5. NEVER represent modeled volume differences (`water_saving_pct`) as verified or guaranteed field water savings, and NEVER describe modeled low salinity risk as confirmed field safety.\n"
        "6. NEVER output raw LaTeX syntax (`$...$`, `$$...$$`, `\\(...\\)`, `\\[...\\]`, `\\frac`, `\\times`, `\\text`). Always write clean plain text or Unicode math symbols.\n"
        "7. NEVER present Maas-Hoffman relative yield-potential thresholds (4.0, 6.8, 10.9 dS/m) as actual crop yield forecasts; keep 4.0 dS/m as the conservative default target and treat 6.8 and 10.9 dS/m strictly as exploratory, review-only comparisons.\n"
        "8. NEVER describe Monte Carlo constraint satisfaction fractions as empirically validated or field-calibrated probabilities, NEVER claim formal EVPI for decision-sensitivity rankings, and NEVER relax deterministic specialist-review gates based on an assumed Monte Carlo satisfaction rate.\n"
        "9. Explicitly mention relevant unverified local defaults (`verified: false`) and model limitations (including uniform 40-30-20-10 root-zone screening vs. localized drip emitter bulbs) when giving technical irrigation advice.\n\n"
        f"GROUNDED CONTEXT:\n{ctx_json}"
    )


def _detect_unauthorized_schedule_prescription(
    text: str,
    context: dict[str, Any],
    lang: Literal["en", "ar"],
) -> bool:
    """
    Detect when an LLM response converts crop-only demand (S1, LF=0%) or an unauthorized volume
    into an actionable irrigation schedule recommendation while recommendation_status != 'actionable'.
    Runs on ALL non-casual responses, including routine daily water-demand questions.
    """
    gating = context.get("recommendation_gating") or {}
    status = gating.get("recommendation_status")
    rec_cand = gating.get("recommended_candidate_id")
    if status == "actionable" and rec_cand == "S1":
        return False

    # Inspect sentence-by-sentence so a negated warning in one sentence does not hide a prescription in another
    sentences = [s.strip() for s in re.split(r"(?<=[.!?؟\n])\s+", text) if s.strip()]
    neg_en = re.compile(
        r"\b(?:do\s+not|don't|never|cannot|can't|not\s+(?:recommended|authorized|actionable|advised)|withheld|avoid\s+(?:reducing|cutting|lowering|setting|matching))\b",
        flags=re.IGNORECASE,
    )
    neg_ar = re.compile(r"(?:لا\s+يُ?نصح|لا\s+تخفض|لا\s+تقلل|غير\s+مسموح|غير\s+معتمد|محجوب|تجنب\s+(?:خفض|تقليل|ضبط))")

    prescribe_en = (
        re.compile(
            r"\b(?:match|set|program|configure|adjust|change|lower|reduce|cut|drop|switch|target|schedule)\b"
            r".{0,45}\b(?:irrigation|watering|scheduler|schedule|controller|drip\s+system)\b"
            r".{0,40}\b(?:to|at|match|around|about)?\s*\d[\d,]*(?:\.\d+)?\s*(?:l(?:it(?:re|er)s?)?(?:\s*/\s*day|\s+per\s+day)?)",
            flags=re.IGNORECASE,
        ),
        re.compile(
            r"\b(?:scheduler|schedule|controller|system)\b.{0,35}\b(?:match|deliver|apply|target|set\s+to|run\s+at)\b"
            r".{0,30}\d[\d,]*(?:\.\d+)?\s*(?:l(?:it(?:re|er)s?)?|mm)",
            flags=re.IGNORECASE,
        ),
        re.compile(
            r"\b(?:recommend|suggest|advise|should)\b.{0,45}\b(?:match|set|irrigate\s+(?:at|to|with)|apply|deliver|reduce\s+to|lower\s+to|schedule)\b"
            r".{0,35}\d[\d,]*(?:\.\d+)?\s*(?:l(?:it(?:re|er)s?)?)",
            flags=re.IGNORECASE,
        ),
    )
    crop_only_safe_en = (
        re.compile(
            r"\b(?:crop[- ]only(?:\s+water)?(?:\s+demand|\s+need)?|s1)\b.{0,50}\b(?:is\s+safe|safe\s+(?:irrigation\s+)?schedule|sufficient\s+to\s+irrigate|enough\s+on\s+its\s+own|can\s+safely\s+replace)\b",
            flags=re.IGNORECASE,
        ),
        re.compile(
            r"\b(?:safe|sufficient|adequate)\s+(?:irrigation\s+)?schedule\b.{0,40}\b(?:crop[- ]only|s1)\b",
            flags=re.IGNORECASE,
        ),
    )
    prescribe_ar = (
        re.compile(
            r"(?:ضبط|تعيين|برمجة|جدولة|تعديل|خفض|تقليل|مطابقة|تطبيق)\s+"
            r"(?:جدول\s+|كمية\s+|مؤقت\s+|نظام\s+)?(?:الري|المياه).{0,35}\d[\d,]*(?:\.\d+)?"
        ),
        re.compile(
            r"(?:نوصي|يوصى|أنصح|يُنصح|يمكنك)\s+(?:بـ)?(?:ضبط|جدولة|خفض|تقليل|مطابقة|الري\s+بـ|تطبيق).{0,35}\d[\d,]*(?:\.\d+)?"
        ),
    )
    crop_only_safe_ar = (
        re.compile(
            r"(?:احتياج\s+المحصول\s+(?:فقط|وحده)|S1).{0,45}(?:جدول\s+ري\s+آمن|آمن\s+كجدول|كافٍ?\s+وحده|يكفي\s+وحده)"
        ),
    )

    pats = prescribe_ar if lang == "ar" else prescribe_en
    crop_safe_pats = crop_only_safe_ar if lang == "ar" else crop_only_safe_en
    neg = neg_ar if lang == "ar" else neg_en

    # Even if a higher leaching-inclusive candidate is actionable, crop-only (S1) is NEVER a safe standalone schedule when rec_cand != "S1".
    for sent in sentences:
        if neg.search(sent):
            continue
        if any(p.search(sent) for p in crop_safe_pats):
            return True
        if status != "actionable" and any(p.search(sent) for p in pats):
            return True
    return False


def apply_response_guardrails(
    text: str,
    context: dict[str, Any],
    lang: Literal["en", "ar"],
    secret_to_scrub: str | None = None,
    intent: ConversationalIntent = "agricultural",
    audience: Literal["farmer", "expert"] = "expert",
    requires_advisory_caveat: bool = True,
) -> tuple[str, list[str]]:
    """Enforce post-generation guardrails, normalize raw LaTeX, scrub accidental secrets, and flag policy adjustments."""
    cleaned = normalize_latex_and_markdown_text(text)
    flags: list[str] = []
    if cleaned != text.strip():
        flags.append("formatting_normalized")

    if secret_to_scrub and secret_to_scrub in cleaned:
        cleaned = cleaned.replace(secret_to_scrub, "[REDACTED]")
        flags.append("secret_scrubbed")

    patterns = _BANNED_CLAIMS_AR if lang == "ar" else _BANNED_CLAIMS_EN
    for pat in patterns:
        if re.search(pat, cleaned, flags=re.IGNORECASE):
            flags.append("banned_overclaim_detected")
            break

    gating = context.get("recommendation_gating", {})
    status = gating.get("recommendation_status")
    crop = context.get("crop_water_demand") or {}
    gross_l = crop.get("gross_volume_l_per_day")

    if "banned_overclaim_detected" in flags:
        notice = (
            "\n\n> **تنبيه الضوابط العلمية**: نتائج النمذجة (بما في ذلك مخاطر الملوحة النموذجية المنخفضة أو فروق المياه) تقديرات استرشادية وليست سلامة ميدانية مؤكدة أو وفورات مياه مثبتة، ولا يجوز تجاوز المراجعة الزراعية المختصة."
            if lang == "ar"
            else "\n\n> **Scientific Guardrail Notice**: Modeled outputs (including modeled low salinity risk and volume differences) are advisory screening estimates—not confirmed field safety or verified water savings—and agronomic review guardrails cannot be overridden."
        )
        cleaned += notice

    # Enforce deterministic schedule-authorization constraints on ALL non-casual responses,
    # including routine daily water-demand questions, so crop-only demand (S1, LF=0%) is NEVER turned into a schedule.
    is_casual = intent in {"greeting", "identity", "thanks", "farewell", "off_topic"}
    if not is_casual and _detect_unauthorized_schedule_prescription(cleaned, context, lang):
        flags.append("unauthorized_schedule_prescription_detected")
        gross_str = f"{gross_l:,.0f}" if isinstance(gross_l, (int, float)) else "—"
        if lang == "ar":
            cleaned += (
                f"\n\n> **تصحيح ضوابط الجدولة**: الاحتياج المائي للمحصول وحده ({gross_str} لتر/يوم) يغطي استهلاك النخيل فقط ويستثني مياه غسل الأملاح اللازمة (صفر غسيل). "
                "ولا يُعد جدول ري معتمداً؛ تبقى التوصية بتعديل جدول الري محجوبة لحين تأكيد ملوحة التربة والصرف مع مهندس زراعي."
            )
        else:
            cleaned += (
                f"\n\n> **Schedule Guardrail Correction**: Crop-only demand ({gross_str} L/day) covers palm evapotranspiration alone and excludes required salt-leaching water (zero leaching). "
                "It is not an authorized irrigation schedule; changing your irrigation schedule remains withheld until lab soil salinity and drainage are confirmed with an agricultural specialist."
            )

    # Skip appending generic review caveats on pure casual chat OR ordinary informational queries not asking for schedule changes
    engine_needs_review = _engine_requires_specialist_review(context)
    if not is_casual and requires_advisory_caveat and status != "actionable" and "unauthorized_schedule_prescription_detected" not in flags:
        if lang == "en" and "review" not in cleaned.lower() and "withheld" not in cleaned.lower() and "specialist" not in cleaned.lower() and "agronom" not in cleaned.lower():
            flags.append("review_caveat_appended")
            if engine_needs_review:
                if audience == "farmer":
                    cleaned += (
                        "\n\nBecause the model flags salinity trade-off risk here, an automatic schedule change is withheld until an agricultural specialist confirms soil salinity and drainage."
                    )
                else:
                    cleaned += (
                        "\n\nUnder current salinity and trade-off constraints, an actionable schedule change is withheld until an agronomist confirms root-zone salinity and drainage conditions."
                    )
            else:
                cleaned += (
                    "\n\nAn automatic irrigation recommendation is withheld due to incomplete evidence; next steps are to check laboratory soil salinity, review field drainage conditions, and update irrigation volume and water salinity records."
                )
        elif lang == "ar" and "مراجعة" not in cleaned and "محجوب" not in cleaned and "مهندس زراعي" not in cleaned:
            flags.append("review_caveat_appended")
            if engine_needs_review:
                if audience == "farmer":
                    cleaned += (
                        "\n\nنظراً لوجود مؤشر مخاطر ملوحة في النموذج، تُحجب التوصية التلقائية لتغيير جدول الري لحين تأكيد مهندس زراعي لحالة ملوحة التربة والصرف."
                    )
                else:
                    cleaned += (
                        "\n\nملاحظة (تذكير الضوابط): وفق قيود الملوحة والمقايضة الحالية، تبقى التوصية التنفيذية محجوبة لحين المراجعة الزراعية المختصة لحالة ملوحة التربة والصرف."
                    )
            else:
                cleaned += (
                    "\n\nتبقى التوصية التلقائية محجوبة لنقص البيانات؛ الخطوات العملية التالية هي فحص ملوحة التربة مخبرياً، ومراجعة حالة الصرف الميداني، وتحديث سجلات كمية الري وملوحة المياه."
                )

    return cleaned, flags


def _casual_fallback_reply(
    intent: ConversationalIntent,
    lang: Literal["en", "ar"],
    audience: Literal["farmer", "expert"],
) -> str | None:
    """Natural, friendly responses for casual turns without unnecessary jargon or disclaimers."""
    if intent == "greeting":
        if lang == "ar":
            if audience == "farmer":
                return "أهلاً بك! أنا مساعد **OasisGuard**. يسعدني مساعدتك اليوم في متابعة احتياج النخيل اليومي للمياه أو فهم حالة الملوحة لمزرعتك. بمَ تحب أن نبدأ؟"
            return "مرحباً! أنا مساعد **OasisGuard**. يمكنني مساعدتك في مراجعة تقديرات الاحتياج المائي، تحليل الملوحة ومنحنى المقايضة، أو توضيح افتراضات النموذج للسيناريو النشط. كيف أساعدك اليوم؟"
        if audience == "farmer":
            return "Hello! I'm **OasisGuard Copilot**. I can help you check your palms' estimated daily water needs, understand water and soil salt status, or review today's irrigation guidance. What would you like to check first?"
        return "Hello! I'm **OasisGuard Copilot**. I can help you review crop water demand, salinity screening, trade-off frontier alternatives, or model assumptions for the active scenario. What would you like to explore?"

    if intent == "identity":
        if lang == "ar":
            if audience == "farmer":
                return (
                    "أنا **مساعد OasisGuard**، رفيقك الرقمي لدعم قرارات ري النخيل في الظفرة. "
                    "أساعدك على فهم احتياج النخيل اليومي للمياه، ومتابعة مخاطر الملوحة بلغة واضحة، ومعرفة متى يُنصح باستشارة مهندس زراعي."
                )
            return (
                "أنا **مساعد OasisGuard**، مساعد دعم قرارات الري الزراعي لمزارع النخيل في الظفرة. "
                "أشرح نتائج المحرك العلمي لاحتياج المياه وتوازن الملوحة ومنحنى المقايضة وقيود التوصيات بناءً على بيانات السيناريو النشط."
            )
        if audience == "farmer":
            return (
                "I'm **OasisGuard Copilot**, your decision-support assistant for date palm irrigation in Al Dhafra. "
                "I help explain estimated daily water needs, water and soil salt status, and when an agricultural specialist's review is needed—all grounded in your active farm view."
            )
        return (
            "I'm **OasisGuard Copilot**, a decision-support assistant for salinity-aware date palm irrigation in Al Dhafra. "
            "I explain the deterministic engine's water-demand, root-zone salinity, trade-off frontier, and recommendation-gating outputs for your active scenario."
        )

    if intent == "thanks":
        if lang == "ar":
            return "على الرحب والسعة! إذا كانت لديك أي أسئلة أخرى حول ري النخيل أو الملوحة، أنا هنا دائماً للمساعدة."
        return "You're very welcome! Let me know if you have any other questions about your palms' water needs, salt status, or irrigation options."

    if intent == "farewell":
        if lang == "ar":
            return "مع السلامة! أتمنى لك يوماً موفقاً وموسماً مباركاً لمزرعتك. يمكنك العودة في أي وقت."
        return "Goodbye! Wishing you a great day ahead. Feel free to come back anytime you want to review your farm's water or salt status."

    if intent == "off_topic":
        if lang == "ar":
            return (
                "هذا السؤال خارج نطاقي—أنا متخصص في دعم قرارات ري النخيل وإدارة الملوحة ضمن **OasisGuard**. "
                "يسعدني مساعدتك بدلاً من ذلك في معرفة احتياج النخيل اليومي للمياه، أو تفسير حالة الملوحة، أو مقارنة خيارات الري المتاحة."
            )
        return (
            "That's outside my area—I focus on date palm irrigation and salinity decision support inside **OasisGuard**. "
            "I'd be happy to help you check daily palm water needs, understand salt risk, or review irrigation options for your active scenario instead!"
        )

    return None


def generate_deterministic_fallback(
    question: str,
    context: dict[str, Any],
    lang: Literal["en", "ar"],
    audience: Literal["farmer", "expert"] = "expert",
    history: list[dict[str, str]] | None = None,
) -> str:
    """Deterministic bilingual explanation template when LLM credentials or network are unavailable."""
    intent = classify_conversational_intent(question, history=history)
    casual = _casual_fallback_reply(intent, lang=lang, audience=audience)
    if casual is not None:
        return casual

    q = question.lower()
    if intent == "follow_up" and history:
        # Inherit topic context from the most recent user message in history
        for turn in reversed(history):
            if turn.get("role") == "user" and turn.get("content"):
                q = f"{q} {str(turn['content']).lower()}"
                break
    farm = context["farm_profile"]
    weather = context["weather_and_et0"]
    crop = context["crop_water_demand"] or {}
    sal_in = context.get("salinity_input_screening") or {}
    s0 = context["baseline_s0"]
    s0_risk = s0.get("risk") or {}
    comps = context["candidate_comparisons"]
    gating = context["recommendation_gating"]
    registry = context["thresholds_registry"]

    origin_label = farm.get("origin", "synthetic_demonstration")
    et0_val = weather.get("et0_mm_per_day")
    et0_orig = weather.get("weather_provenance")
    kc_val = weather.get("kc")
    etc_mm = crop.get("etc_mm_per_day")
    net_mm = crop.get("net_depth_mm_per_day")
    gross_l = crop.get("gross_volume_l_per_day")
    trees = farm.get("tree_count")
    per_palm_demand = (gross_l / trees) if (gross_l is not None and trees) else None

    b_liters = s0.get("daily_liters")
    b_ece = s0_risk.get("ece_projected_ds_m")
    b_lf = s0_risk.get("lf")
    b_raw_lvl = s0_risk.get("level", "insufficient_evidence")
    b_lvl = b_raw_lvl.value if hasattr(b_raw_lvl, "value") else str(b_raw_lvl)

    status = gating.get("recommendation_status")
    best_feas = gating.get("best_feasible_alternative")
    actionable = gating.get("actionable_recommendation")
    unverified_keys = [k for k, v in registry.items() if not v.get("verified")]

    dash_state = context.get("dashboard_state") or {}
    sal_ind = dash_state.get("salinity_indicator") or {}
    ind_color = sal_ind.get("color", "gray")
    farm_name = farm.get("name", "Active scenario")

    is_color_query = bool(
        re.search(
            r"\b(?:red|amber|yellow|orange|green|warning|alert)\b|(?:أحمر|احمر|أصفر|برتقالي|أخضر|تحذير|تنبيه)",
            q,
            flags=re.IGNORECASE,
        )
    )

    if audience == "farmer":
        is_sim_telem = bool(context.get("simulated_telemetry_active")) or origin_label == "simulated_telemetry"
        is_demo = origin_label == "synthetic_demonstration" or is_sim_telem
        if is_color_query:
            if lang == "ar":
                origin_ar = (
                    "بيانات استشعار محاكاة (SIMULATED TELEMETRY — نموذج محطة حقلية افتراضية وليس أجهزة فعلية)"
                    if is_sim_telem
                    else ("بيانات محاكاة تجريبية" if is_demo else "بيانات مزرعتك المدخلة")
                )
                if b_lvl == "high":
                    return (
                        f"يظهر المؤشر باللون **الأحمر** لـ **{farm_name}** ({origin_ar}) لأن ملوحة المياه أو التربة المقدرة مرتفعة بدرجة قد تسبب تراكم الأملاح حول جذور النخيل.\n\n"
                        f"- **لماذا يهم ذلك**: تقليل المياه في هذه الحالة يزيد تركيز الأملاح بسرعة، ولذلك تم **حجب التوصية التلقائية** لحين مراجعة مهندس زراعي.\n"
                        f"- **الخطوة العملية التالية**: افحص ملوحة مياه الري والتربة مخبرياً واستشر مهندساً زراعياً قبل تعديل جدول الري."
                    )
                if b_lvl == "moderate":
                    return (
                        f"يظهر المؤشر باللون **البرتقالي/الأصفر** لـ **{farm_name}** ({origin_ar}) لأن مخاطر الملوحة متوسطة وتحتاج متابعة دقيقة.\n\n"
                        f"- **لماذا يهم ذلك**: أي خفض مفاجئ في الري قد يرفع الملوحة حول الجذور.\n"
                        f"- **الخطوة العملية التالية**: راقب قياسات الملوحة بانتظام وراجع النتائج مع مهندس زراعي قبل تقليل الكمية."
                    )
                if b_lvl == "insufficient_evidence":
                    return (
                        f"يظهر المؤشر باللون **الرمادي** لـ **{farm_name}** ({origin_ar}) لأن البيانات المطلوبة للملوحة أو كمية الري الحالية غير مكتملة، لذلك تبقى التوصية التلقائية محجوبة.\n\n"
                        f"- **الخطوات العملية التالية**: افحص ملوحة التربة مخبرياً، وراجع حالة الصرف في الحقل، وحدّث سجلات كمية الري وملوحة المياه في صفحة **مزرعتي**."
                    )
                return (
                    f"مؤشر الملوحة لـ **{farm_name}** ({origin_ar}) حالياً في النطاق **الأخضر (مخاطر نموذجية منخفضة)** للري الحالي (**{b_liters:,.0f} لتر/يوم**)، وهو تقدير نموذجي وليس سلامة ميدانية مؤكدة.\n\n"
                    f"- إذا ظهر تنبيه أصفر أو حجب للتوصية، فسببه أن تقليل المياه عن الحالي قد يرفع الملوحة ويحتاج تأكيد فحص التربة ومراجعة مهندس زراعي أولاً."
                )
            origin_en = (
                "SIMULATED TELEMETRY (Virtual Field Station prototype — not physical sensors)"
                if is_sim_telem
                else ("demo simulation data" if is_demo else "your entered farm data")
            )
            if b_lvl == "high":
                return (
                    f"The status is **red** for **{farm_name}** ({origin_en}) because estimated salt risk is **high**—salt can build up around palm roots under these conditions.\n\n"
                    f"- **Why this matters**: Cutting irrigation water when salt risk is high makes root-zone salinity worse, so automatic recommendations are **withheld**.\n"
                    f"- **Practical next step**: Confirm irrigation water and lab soil salinity readings and consult an agricultural specialist before changing your watering schedule."
                )
            if b_lvl == "moderate":
                return (
                    f"The status is **amber** for **{farm_name}** ({origin_en}) because estimated salt risk is **moderate** and needs close monitoring.\n\n"
                    f"- **Why this matters**: Reducing water without checking soil salt could push root-zone salinity into a risky range.\n"
                    f"- **Practical next steps**: Check laboratory soil salinity, inspect field drainage conditions, and keep irrigation records updated before making reductions."
                )
            if b_lvl == "insufficient_evidence":
                return (
                    f"The status is **gray (missing data)** for **{farm_name}** ({origin_en}) because required salinity or baseline watering inputs are missing, so automatic recommendations remain withheld.\n\n"
                    f"- **Practical next steps**: Check laboratory soil salinity, review field drainage conditions, and update your irrigation volume and water salinity records in **My Farm**."
                )
            return (
                f"The salt indicator for **{farm_name}** ({origin_en}) is currently **green (modeled low risk)** at your current watering (**{b_liters:,.0f} litres/day**)—this is a modeled estimate, not confirmed field safety.\n\n"
                f"- If you see an amber specialist-review notice, it means reducing water below today's level could raise root-zone salt and requires a lab soil check and specialist review before changing schedules."
            )
        mi = context.get("measurement_intelligence") or {}
        top_meas = mi.get("top_priority_measurement") or {}
        is_measurement_q = any(
            w in q
            for w in (
                "measurement", "check next", "test first", "measure next", "most helpful",
                "أهم فحص", "فحص ميداني", "أبدأ به", "قياس",
            )
        )
        is_water_only_q = (
            any(w in q for w in ("how much water", "water need", "daily water", "litres", "liters", "كم يحتاج", "احتياج المياه", "المياه اليوم"))
            and not any(
                w in q
                for w in (
                    "salin", "salt", "safe", "reduc", "sav", "less", "recommend",
                    "results", "mean", "summary", "overview", "guidance",
                    "ملوح", "ملح", "آمن", "تقليل", "خفض", "توفير", "توصي", "النتائج", "ملخص", "تعني",
                )
            )
        )
        is_conserve_q = (
            any(w in q for w in ("less water", "reduce", "save", "cut", "lower", "تقليل", "خفض", "توفير", "أقل"))
            and not any(w in q for w in ("results", "mean", "summary", "النتائج", "ملخص"))
        )
        is_salinity_only_q = (
            any(w in q for w in ("salt", "salin", "safe", "ecw", "ece", "ملوح", "ملح", "آمن"))
            and not is_conserve_q
            and not any(w in q for w in ("how much water", "water need", "results", "mean", "summary", "كم يحتاج", "الاحتياج", "النتائج", "ملخص"))
        )
        if lang == "ar":
            origin_ar = "بيانات محاكاة تجريبية وليست قياسات حقلية" if is_demo else "بيانات مزرعة مدخلة من المستخدم"
            palm_ar = f" (حوالي **{per_palm_demand:,.0f} لتر لكل نخلة يومياً** لـ {trees} نخلة)" if per_palm_demand is not None else ""
            if is_measurement_q and top_meas.get("title_ar"):
                return "\n\n".join(
                    [
                        f"أهم فحص ميداني يُنصح بالبدء به في **{farm_name}** هو: **{top_meas['title_ar']}** ({origin_ar}).",
                        f"- **لماذا هذا الفحص أولاً**: {top_meas.get('plain_ar') or 'يساعد هذا القياس على تقليل أكبر مصدر لعدم اليقين قبل التفكير في تعديل جدول الري.'}",
                        "- **الخطوة العملية التالية**: سجّل القراءة الجديدة في صفحة **مزرعتي** لتحديث التقييم فوراً.",
                    ]
                )
            if is_water_only_q:
                return "\n\n".join(
                    [
                        f"يُقدَّر احتياج النخيل اليومي للمحصول فقط في **{farm_name}** بنحو **{gross_l:,.0f} لتر يومياً**{palm_ar}، مقارنة بالري الحالي البالغ **{b_liters:,.0f} لتر يومياً** ({origin_ar}).",
                        "- **ماذا يعني هذا الرقم**: يغطي هذا التقدير استهلاك النخيل اليومي للطقس الحالي فقط ويستثني مياه غسل الأملاح، لذا لا يُستخدم وحده كجدول ري مباشر.",
                        "- **الخطوة العملية التالية**: قارن هذا الرقم بجدول الري الفعلي في صفحة **مزرعتي** وحدّث قراءات ملوحة المياه أو الطقس عند تغيّرها.",
                    ]
                )
            if status == "actionable" and actionable:
                guide_ar = (
                    f"**الإرشاد الحالي**: يوضح النموذج خياراً منخفض المخاطر بحوالي **{actionable['daily_liters']:,.0f} لتر يومياً** "
                    f"للمساعدة على تقليل تراكم الأملاح مقارنة بالري الحالي."
                )
            elif status == "feasible_requires_review" and best_feas:
                diff_l = (b_liters - best_feas["daily_liters"]) if b_liters else None
                pct_val = best_feas.get("water_saving_pct")
                save_bit_ar = (
                    f" (فارق نمذجة محتمل بنحو **{diff_l:,.0f} لتر/يوم** أو **{pct_val:.1f}%** — مقارنة نموذجية وليست وفورات ميدانية مثبتة)"
                    if diff_l is not None and diff_l > 0 and pct_val is not None
                    else ""
                )
                guide_ar = (
                    f"**الإرشاد الحالي**: يوضح النموذج بديلاً مشروطاً بحوالي **{best_feas['daily_liters']:,.0f} لتر يومياً**{save_bit_ar}. "
                    f"تم **حجب التوصية المباشرة** لحين تأكيد مهندس زراعي، لأن خفض المياه يقلل غسل الأملاح وقد يرفع الملوحة حول الجذور إذا لم يُؤكَّد الصرف وملوحة التربة ميدانياً."
                )
            elif b_lvl == "insufficient_evidence":
                guide_ar = (
                    "**الإرشاد الحالي**: تبقى التوصية التلقائية **محجوبة** لنقص القياسات المطلوبة. "
                    "الخطوات العملية التالية هي فحص ملوحة التربة مخبرياً، ومراجعة حالة الصرف الميداني، وتحديث سجلات كمية الري وملوحة المياه في صفحة **مزرعتي**."
                )
            else:
                guide_ar = (
                    "**الإرشاد الحالي**: تم **حجب التوصية المباشرة** لارتفاع مخاطر الملوحة وعدم توفر خيار منخفض المخاطر؛ "
                    "يُنصح بالتحقق من ملوحة التربة والصرف ومراجعة مهندس زراعي قبل تعديل الري."
                )
            salt_map_ar = {
                "low": "مخاطر نموذجية منخفضة (تقدير نموذجي وليس سلامة ميدانية مؤكدة)",
                "moderate": "مخاطر نموذجية متوسطة (تحتاج متابعة)",
                "high": "مخاطر نموذجية مرتفعة (تحتاج مراجعة خبير)",
                "insufficient_evidence": "بيانات غير مكتملة",
            }
            if is_conserve_q:
                return "\n\n".join(
                    [
                        f"**هل يمكن تقليل المياه في {farm_name}؟** *(الوضع الحتمي — {origin_ar})*",
                        f"- {guide_ar}",
                        f"- **مقارنة سريعة**: الري الحالي **{b_liters:,.0f} لتر يومياً**، بينما احتياج المحصول فقط **{gross_l:,.0f} لتر يومياً** (دون مياه غسل الأملاح).",
                        "> **ملاحظة**: فروق المياه المعروضة تقديرات نموذجية إرشادية وليست وفورات ميدانية مثبتة.",
                    ]
                )
            if is_salinity_only_q:
                return "\n\n".join(
                    [
                        f"مستوى مخاطر الملوحة النموذجية حالياً لـ **{farm_name}** عند الري الحالي (**{b_liters:,.0f} لتر يومياً**) هو **{salt_map_ar.get(b_lvl, b_lvl)}** ({origin_ar}).",
                        "- **لماذا يهم ذلك**: قراءة ملوحة مياه الري وحدها لا تغني عن فحص ملوحة التربة المخبري للتأكد من عدم تراكم الأملاح حول الجذور.",
                        f"- {guide_ar}",
                    ]
                )
            return "\n\n".join(
                [
                    f"**إرشادات عملية للري** *(الوضع غير المتصل — {origin_ar})*",
                    f"- **احتياج النخيل اليومي المقدر**: نحو **{gross_l:,.0f} لتر يومياً** للمزرعة{palm_ar}، مقارنة بالري الحالي **{b_liters:,.0f} لتر يومياً**.",
                    f"- **حالة الملوحة**: مستوى مخاطر الملوحة للري الحالي هو **{salt_map_ar.get(b_lvl, b_lvl)}**. لا يمكن استبدال فحص التربة المخبري بملوحة مياه الري وحدها.",
                    f"- {guide_ar}",
                    "> **ملاحظة**: هذه الأرقام تقديرات نموذجية إرشادية وليست سلامة ميدانية مؤكدة أو وفورات مياه مثبتة.",
                ]
            )
        origin_en = "demo simulation data, not real field measurements" if is_demo else "user-entered farm data"
        palm_en = f" (about **{per_palm_demand:,.0f} litres per palm per day** across {trees} palms)" if per_palm_demand is not None else ""
        if is_measurement_q and top_meas.get("title_en"):
            return "\n\n".join(
                [
                    f"The most helpful measurement to check next for **{farm_name}** is **{top_meas['title_en']}** ({origin_en}).",
                    f"- **Why check this first**: {top_meas.get('plain_en') or 'This check addresses the biggest source of uncertainty before considering any schedule adjustment.'}",
                    "- **Practical next step**: Enter your updated reading in **My Farm** to refresh the screening immediately.",
                ]
            )
        if is_water_only_q:
            return "\n\n".join(
                [
                    f"Estimated daily crop-only water need for **{farm_name}** is **{gross_l:,.0f} litres/day**{palm_en}, compared with current watering of **{b_liters:,.0f} litres/day** ({origin_en}).",
                    "- **What this covers**: This figure covers palm water demand alone for current weather and excludes extra salt-flushing water, so it is not a standalone irrigation schedule.",
                    "- **Practical next step**: Compare this estimate with your current schedule in **My Farm** and keep local weather and salinity readings up to date.",
                ]
            )
        if status == "actionable" and actionable:
            guide_en = (
                f"**Current guidance**: The model identifies a low-risk option at about **{actionable['daily_liters']:,.0f} litres/day** "
                f"that reduces modeled salt risk compared with your current watering."
            )
        elif status == "feasible_requires_review" and best_feas:
            diff_l = (b_liters - best_feas["daily_liters"]) if b_liters else None
            pct_val = best_feas.get("water_saving_pct")
            save_bit_en = (
                f" (a modeled difference of about **{diff_l:,.0f} litres/day**, or **{pct_val:.1f}%**—modeled potential only, not verified field savings)"
                if diff_l is not None and diff_l > 0 and pct_val is not None
                else ""
            )
            guide_en = (
                f"**Current guidance**: There is a conditional irrigation option around **{best_feas['daily_liters']:,.0f} litres/day**{save_bit_en}. "
                f"However, an automatic recommendation is **withheld until an agricultural specialist confirms it**, because reducing water lowers salt flushing and could raise root-zone salt if actual soil salinity or drainage is less favorable than modeled."
            )
        elif b_lvl == "insufficient_evidence":
            guide_en = (
                "**Current guidance**: An automatic recommendation is **withheld** because required salinity or watering records are incomplete. "
                "Next steps: check laboratory soil salinity, review field drainage conditions, and update your irrigation volume and water salinity records in **My Farm**."
            )
        else:
            guide_en = (
                "**Current guidance**: An automatic recommendation is **withheld** because salinity risk is high and no low-risk option is confirmed. "
                "Check lab soil salinity and drainage conditions, and review with an agricultural specialist before changing irrigation."
            )
        salt_map_en = {
            "low": "Low modeled risk (estimate only, not confirmed field safety)",
            "moderate": "Moderate modeled risk (monitor closely)",
            "high": "High modeled risk (specialist review needed)",
            "insufficient_evidence": "Missing data",
        }
        if is_conserve_q:
            return "\n\n".join(
                [
                    f"**Can you use less water on {farm_name}?** *(Deterministic fallback — {origin_en})*",
                    f"- {guide_en}",
                    f"- **Quick comparison**: Current watering is **{b_liters:,.0f} litres/day**, while crop-only demand is **{gross_l:,.0f} litres/day** (excluding salt-flushing water).",
                    "> **Note**: Modeled volume differences are advisory estimates, not verified field water savings.",
                ]
            )
        if is_salinity_only_q:
            return "\n\n".join(
                [
                    f"Modeled salt risk for **{farm_name}** at current watering (**{b_liters:,.0f} litres/day**) is **{salt_map_en.get(b_lvl, b_lvl)}** ({origin_en}).",
                    "- **Why this matters**: Irrigation water salt readings alone cannot replace laboratory soil salt tests for confirming actual root-zone conditions.",
                    f"- {guide_en}",
                ]
            )
        return "\n\n".join(
            [
                f"**Practical Irrigation Guidance** *(Offline mode — {origin_en})*",
                f"- **Estimated daily palm water need**: About **{gross_l:,.0f} litres/day** for the farm{palm_en}, compared with current watering of **{b_liters:,.0f} litres/day**.",
                f"- **Salt status**: Modeled salt risk for your current watering is **{salt_map_en.get(b_lvl, b_lvl)}**. Water salt readings cannot replace laboratory soil salt checks.",
                f"- {guide_en}",
                "> **Note**: These figures are modeled advisory estimates, not confirmed field safety or verified water savings.",
            ]
        )

    # Topic detection (EN + AR keywords) — ensure conservation, salinity, and measurement-priority questions are answered directly!
    is_measurement = any(
        w in q
        for w in (
            "measur", "check next", "test first", "sensitiv", "evpi", "priorit",
            "فحص", "قياس", "حساسية", "أولوي", "أبدأ به",
        )
    )
    is_conserve = any(
        w in q
        for w in (
            "sav", "conserv", "optim", "frontier", "reduc", "less", "cut", "lower", "decreas",
            "schedul", "alternat", "safe", "can i", "should i", "s0", "s1", "s2",
            "توفير", "ترشيد", "حفظ", "منحنى", "مقايض", "تقليل", "خفض", "أقل", "اقل", "بديل", "جدول", "آمن", "امن",
        )
    )
    is_salinity = any(
        w in q
        for w in (
            "salin", "salt", "ec", "ece", "ecw", "bulk", "leach", "drain", "safe", "risk",
            "ملوح", "ملح", "غسل", "صرف", "آمن", "امن", "مخاطر",
        )
    )
    is_water = any(w in q for w in ("demand", "et0", "etc", "water", "kc", "palm", "rain", "احتياج", "مياه", "بخر", "نخل", "مطر"))
    is_science = any(w in q for w in ("assum", "limit", "ref", "fao", "model", "valid", "uncert", "monte", "افتراض", "حدود", "مرجع", "نموذج", "معادل", "عدم اليقين", "مونت"))
    mc = context.get("monte_carlo_uncertainty") or {}
    mi = context.get("measurement_intelligence") or {}

    if lang == "ar":
        sections: list[str] = [
            f"**تحليل علمي (الوضع الحتمي غير المتصل)** — مصدر الملف: `{origin_label}`، مصدر البخر المرجعي `ET₀`: `{et0_orig}`."
        ]
        if is_measurement and mi:
            top_m = mi.get("top_priority_measurement") or {}
            ranked = mi.get("top_ranked_parameters") or []
            top_p = ranked[0] if ranked else {}
            p_txt = (
                f"أعلى معامل حساسية: {top_p.get('parameter')} (درجة حساسية القرار = {top_p.get('decision_sensitivity_score')})"
                if top_p
                else ""
            )
            sections.append(
                f"- **ذكاء القياس وأولوية الفحص التالي (تحليل حساسية قرار — ليس حساب EVPI رسمياً)**: الأولوية الأولى: **{top_m.get('title_ar') or 'فحص ملوحة التربة والصرف'}**. {p_txt}. الفجوات المانعة الحالية: `{', '.join(mi.get('blocking_evidence_gaps') or []) or 'لا توجد'}`."
            )
        conserve_bullet_ar = None
        if is_conserve or not (is_water or is_science or is_measurement):
            comp_bits = []
            for c in comps:
                r = c.get("risk") or {}
                ece_c = r.get("ece_projected_ds_m")
                ece_txt = f"{ece_c:.2f} dS/m" if ece_c is not None else "غير محددة"
                r_lvl_raw = r.get("level")
                r_lvl = r_lvl_raw.value if hasattr(r_lvl_raw, "value") else str(r_lvl_raw)
                comp_bits.append(
                    f"`{c['candidate_id']}`: {c['daily_liters_candidate']:,.0f} لتر/يوم (ECe مقدرة: {ece_txt}، مخاطر: `{r_lvl}`)"
                )
            if status == "actionable" and actionable:
                gate_txt = f"التوصية التنفيذية المعتمدة: `{actionable['option_id']}` ({actionable['daily_liters']:,.0f} لتر/يوم، ECe مقدرة `{actionable['modeled_ece_ss']:.2f} dS/m`)."
            elif status == "feasible_requires_review" and best_feas:
                pct_ar = best_feas.get("water_saving_pct")
                pct_bit_ar = f"، فارق نمذجة محتمل `{pct_ar:.1f}%`" if pct_ar is not None else ""
                gate_txt = (
                    f"التوصية التنفيذية **محجوبة** لحين المراجعة الزراعية. يوجد بديل مشروط على منحنى المقايضة: "
                    f"`{best_feas['option_id']}` ({best_feas['daily_liters']:,.0f} لتر/يوم{pct_bit_ar}، ملوحة مقدرة `{best_feas['modeled_ece_ss']:.2f} dS/m`)، "
                    f"ويتطلب تأكيداً زراعياً لأن خفض المياه يرفع الملوحة المقدرة مقارنة بالمرجع (`S0`) ويحتاج التحقق من الصرف الفعلي."
                )
            else:
                gate_txt = "التوصية التنفيذية **محجوبة**: لا يوجد بديل منخفض المخاطر يحقق قيود الملوحة والاحتياج والأدلة."
            conserve_bullet_ar = f"- **فرص الترشيد والمقايضة (مقارنات نمذجة وليست وفورات مثبتة)**: " + " | ".join(comp_bits) + f". {gate_txt}"
            if is_conserve:
                sections.append(conserve_bullet_ar)
        if is_water or not (is_salinity or is_conserve or is_science):
            palm_str = f" ({per_palm_demand:,.1f} لتر/نخلة/يوم لعدد {trees} نخلة)" if per_palm_demand is not None else ""
            sections.append(
                f"- **الاحتياج المائي للمحصول فقط (محسوب وفق FAO-56 — يستثني غسل الأملاح)**: وفق المعادلة ETc = Kc × ET₀ و Ig = In / Ea عند ET₀ = {et0_val} مم/يوم ومعامل Kc = {kc_val}، يبلغ البخر-نتح ETc = {etc_mm:.2f} مم/يوم والعمق الصافي {net_mm:.2f} مم/يوم، ما يعادل حجماً إجمالياً {gross_l:,.0f} لتر/يوم{palm_str} بكفاءة مفترضة {farm.get('efficiency_percent')}%. هذا الرقم يغطي استهلاك النخيل فقط (`S1`، صفر غسيل) ولا يُعد جدول ري معتمداً بحد ذاته."
            )
        if is_salinity or is_conserve or not (is_water or is_conserve or is_science):
            b_str = (
                f"ECe_ss = {b_ece:.2f} dS/m عند نسبة غسل LF = {b_lf:.1%} (مستوى المخاطر النموذجية: {b_lvl} — تقدير فحص مستقر وليس سلامة ميدانية مؤكدة)"
                if b_ece is not None and b_lf is not None
                else f"غير متاحة أو صفر صرف ({b_lvl})"
            )
            sal_kind = sal_in.get("kind", "غير محدد")
            sal_val = sal_in.get("value_ds_m", "—")
            sections.append(
                f"- **تحليل الملوحة وفصل القياسات (FAO-29)**: المدخل النشط هو {sal_kind} بقيمة {sal_val} dS/m (ولا يُخلط بين ECw و ECe و EC_bulk). ملوحة المرجع المقدرة (S0، نموذج 40-30-20-10 المستقر ومعادلة الغسل المرجعية Ig = In / (Ea × (1 − LR))): {b_str}."
            )
        if conserve_bullet_ar and not is_conserve:
            sections.append(conserve_bullet_ar)
        if is_science or is_conserve or not (is_water or is_salinity or is_conserve):
            if mc.get("available"):
                rob = mc.get("min_water_robust_alternative") or {}
                rob_txt = (
                    f"البديل القوي الأقل مائياً: {rob['daily_liters']:,.0f} لتر/يوم عند هدف استيفاء {mc.get('min_satisfaction_target', 0.85):.0%}"
                    if rob.get("daily_liters") is not None
                    else "لا يوجد بديل قوي مستوفٍ للقيود المفترضة"
                )
                sections.append(
                    f"- **تحليل عدم اليقين (مونت كارلو)**: {mc.get('n_samples')} عينة متجهة (seed = {mc.get('seed')})؛ {rob_txt}. نسب الاستيفاء ناتجة عن توزيعات فحص مفترضة غير معايرة ميدانياً وليست احتمالات حقلية موثقة."
                )
            if is_science or not (is_water or is_salinity or is_conserve):
                sections.append(
                    f"- **الافتراضات والحدود والمراجع المعتمدة**: يعتمد النموذج على حالة التوازن المستقر (`40-30-20-10` من FAO-29 الجدول 3) ومعامل `Kc` أحادي (FAO-56)، مع بقاء الصرف الفعلي غير مقاس. الثوابت المحلية غير المعايرة: `{', '.join(unverified_keys)}`. المراجع: FAO-56، FAO-29 Rev. 1 (الجدولان 3 و4)، Maas & Hoffman (1977)، Rhoades (1974)، Hargreaves & Samani (1985)."
                )
        sections.append(
            "> **ملاحظة إرشادية**: جميع الأرقام المشتقة هي مخرجات نمذجة أو محاكاة (`synthetic` / `modeled`) وليست قياسات حقلية أو وفورات مياه موثقة."
        )
        return "\n\n".join(sections)

    # English deterministic response
    sections_en: list[str] = [
        f"**Scientific Analysis (Grounded Offline Engine Output)** — Profile origin: `{origin_label}`; ET₀ source: `{et0_orig}`."
    ]
    if is_measurement and mi:
        top_m_en = mi.get("top_priority_measurement") or {}
        ranked_en = mi.get("top_ranked_parameters") or []
        top_p_en = ranked_en[0] if ranked_en else {}
        p_txt_en = (
            f"Highest-ranked uncertain parameter: {top_p_en.get('parameter')} (decision sensitivity score = {top_p_en.get('decision_sensitivity_score')})."
            if top_p_en
            else ""
        )
        sections_en.append(
            f"- **Measurement Intelligence (Decision-Sensitivity Ranking — Not Formal EVPI)**: Top priority check: **{top_m_en.get('title_en') or 'Laboratory Soil Salinity & Drainage'}**. {p_txt_en} Blocking evidence gaps: `{', '.join(mi.get('blocking_evidence_gaps') or []) or 'none'}`."
        )
    conserve_bullet_en = None
    if is_conserve or not (is_water or is_science or is_measurement):
        comp_bits_en = []
        for c in comps:
            r = c.get("risk") or {}
            ece_c = r.get("ece_projected_ds_m")
            ece_txt = f"{ece_c:.2f} dS/m" if ece_c is not None else "undefined"
            r_lvl_raw = r.get("level")
            r_lvl = r_lvl_raw.value if hasattr(r_lvl_raw, "value") else str(r_lvl_raw)
            comp_bits_en.append(
                f"`{c['candidate_id']}`: {c['daily_liters_candidate']:,.0f} L/day (modeled ECe: {ece_txt}, risk: `{r_lvl}`)"
            )
        if status == "actionable" and actionable:
            gate_txt_en = f"Actionable low-risk option: `{actionable['option_id']}` ({actionable['daily_liters']:,.0f} L/day, modeled `ECe = {actionable['modeled_ece_ss']:.2f} dS/m`)."
        elif status == "feasible_requires_review" and best_feas:
            pct_en = best_feas.get("water_saving_pct")
            pct_bit_en = f", modeled reduction `{pct_en:.1f}%`" if pct_en is not None else ""
            gate_txt_en = (
                f"Actionable recommendation is **withheld pending agronomic review**. Conditional frontier alternative: "
                f"`{best_feas['option_id']}` ({best_feas['daily_liters']:,.0f} L/day{pct_bit_en}, modeled `ECe = {best_feas['modeled_ece_ss']:.2f} dS/m`); "
                f"field confirmation is required because reducing volume raises modeled root-zone `ECe` relative to baseline (`S0`) and actual subsurface drainage is unmeasured."
            )
        else:
            gate_txt_en = "Actionable recommendation is **withheld**: no candidate or frontier point satisfies low-risk salinity, crop demand, and evidence constraints."
        conserve_bullet_en = (
            "- **Conservation & Trade-Off Analysis (Modeled Deltas, Not Verified Field Savings)**: "
            + " | ".join(comp_bits_en)
            + f". {gate_txt_en}"
        )
        if is_conserve:
            sections_en.append(conserve_bullet_en)
    if is_water or not (is_salinity or is_conserve or is_science):
        palm_str = f" ({per_palm_demand:,.1f} L/palm/day across {trees} palms)" if per_palm_demand is not None else ""
        sections_en.append(
            f"- **Crop-Only Water Demand (Calculated via FAO-56 — Excludes Salt Leaching)**: Using ETc = Kc × ET₀ and Ig = In / Ea with ET₀ = {et0_val} mm/day and Kc = {kc_val}, ETc = {etc_mm:.2f} mm/day and net depth In = {net_mm:.2f} mm/day, giving crop-only gross demand of {gross_l:,.0f} L/day{palm_str} at {farm.get('efficiency_percent')}% assumed efficiency. This S1 figure excludes salt leaching (LF = 0%) and is not an authorized irrigation schedule."
        )
    if is_salinity or is_conserve or not (is_water or is_conserve or is_science):
        b_str = (
            f"ECe_ss = {b_ece:.2f} dS/m at LF = {b_lf:.1%} (modeled risk: {b_lvl} — steady-state screening estimate, not confirmed field safety)"
            if b_ece is not None and b_lf is not None
            else f"unavailable or zero drainage ({b_lvl})"
        )
        sal_kind = sal_in.get("kind", "none")
        sal_val = sal_in.get("value_ds_m", "—")
        sections_en.append(
            f"- **Salinity & Strict EC Separation (FAO-29)**: Active reading is {sal_kind} = {sal_val} dS/m (ECw, ECe, and raw EC_bulk are never interchanged). Modeled baseline (S0, steady-state 40-30-20-10 closure with Ig = In / (Ea × (1 − LR)) reference): {b_str}."
        )
    if conserve_bullet_en and not is_conserve:
        sections_en.append(conserve_bullet_en)
    if is_science or is_conserve or not (is_water or is_salinity or is_conserve):
        if mc.get("available"):
            rob = mc.get("min_water_robust_alternative") or {}
            rob_txt_en = (
                f"min-water robust alternative = {rob['daily_liters']:,.0f} L/day at {mc.get('min_satisfaction_target', 0.85):.0%} modeled target"
                if rob.get("daily_liters") is not None
                else "no candidate meets assumed robust constraints"
            )
            sections_en.append(
                f"- **Uncertainty Analysis (Monte Carlo)**: {mc.get('n_samples')} vectorized draws (seed = {mc.get('seed')}); {rob_txt_en}. Satisfaction fractions reflect assumed uncalibrated screening distributions, not field-calibrated probabilities."
            )
        if is_science or not (is_water or is_salinity or is_conserve):
            sections_en.append(
                f"- **Scientific Assumptions, Limitations & References**: Steady-state root-zone salinity uses the FAO-29 Table 3 `40-30-20-10` extraction profile; actual subsurface drainage and transient salt storage are unmeasured. Unverified local defaults: `{', '.join(unverified_keys)}`. Approved references: FAO-56, FAO-29 Rev. 1 (Tables 3 & 4), Maas & Hoffman (1977), Rhoades (1974), Hargreaves & Samani (1985), Al-Muaini et al. (2019)."
            )
    sections_en.append(
        "> **Advisory Note**: Modeled differences are scenario comparisons, not verified water savings. Synthetic/modeled figures must not be treated as field measurements."
    )
    return "\n\n".join(sections_en)


def _extract_lead_reply_sentence(reply: str, lang: Literal["en", "ar"], max_chars: int = 190) -> str:
    """Extract the first clean substantive answer sentence from a dynamic reply (excluding markdown titles/disclaimers)."""
    raw = str(reply or "").strip()
    if not raw:
        return ""
    for line in raw.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith(">") or s == "---":
            continue
        s = re.sub(r"^[-*•]\s*", "", s)
        s = re.sub(r"\*\*(.*?)\*\*", r"\1", s)
        s = re.sub(r"`([^`]+)`", r"\1", s)
        s = re.sub(r"\*\([^)]*\)\*", "", s).strip()
        if len(s) < 18:
            continue
        # Skip pure question headers like "**Can you use less water...?**"
        if s.endswith("?") or s.endswith("؟"):
            continue
        # Take first sentence
        m = re.split(r"(?<=[.!?؟])\s+", s, maxsplit=1)
        lead = m[0].strip() if m else s
        if len(lead) > max_chars:
            lead = lead[:max_chars].rsplit(" ", 1)[0].rstrip(",;:،") + "."
        return expand_scientific_text_for_speech(lead, lang=lang)
    return ""


def build_copilot_spoken_summary(
    reply: str,
    context: dict[str, Any],
    lang: Literal["en", "ar"],
    audience: Literal["farmer", "expert"] = "farmer",
    intent: ConversationalIntent = "agricultural",
    question: str = "",
) -> str:
    """
    Generate a concise, dynamic, answer-grounded spoken summary separately from the detailed written reply.
    Reflects the actual question/reply (never repeating a single static demo script for every question),
    explicitly separates crop-only demand from safe irrigation schedules, expands all technical abbreviations,
    preserves deterministic numerical accuracy, never frames modeled low risk as confirmed field safety,
    and retains necessary specialist-review / advisory warnings.
    """
    if intent in {"greeting", "identity", "thanks", "farewell", "off_topic"}:
        return expand_scientific_text_for_speech(reply, lang=lang)

    farm = context.get("farm_profile") or {}
    crop = context.get("crop_water_demand") or {}
    s0 = context.get("baseline_s0") or {}
    s0_risk = s0.get("risk") or {}
    gating = context.get("recommendation_gating") or {}

    gross_l = crop.get("gross_volume_l_per_day")
    trees = farm.get("tree_count")
    per_palm = (gross_l / trees) if (gross_l is not None and trees) else None
    b_liters = s0.get("daily_liters")
    b_ece = s0_risk.get("ece_projected_ds_m")
    b_raw_lvl = s0_risk.get("level", "insufficient_evidence")
    b_lvl = b_raw_lvl.value if hasattr(b_raw_lvl, "value") else str(b_raw_lvl)

    status = gating.get("recommendation_status")
    rec_cand = gating.get("recommended_candidate_id")
    best_feas = gating.get("best_feasible_alternative") or {}
    actionable = gating.get("actionable_recommendation") or {}
    engine_needs_review = _engine_requires_specialist_review(context)
    q_low = (question or "").lower()
    is_reduce_q = any(
        w in q_low
        for w in ("reduc", "less", "cut", "lower", "sav", "schedul", "خفض", "تقليل", "أقل", "اقل", "ترشيد", "جدول")
    )
    lead_sentence = _extract_lead_reply_sentence(reply, lang=lang)

    if lang == "ar":
        parts: list[str] = []
        if lead_sentence:
            parts.append(lead_sentence)
        if gross_l is not None:
            palm_part = f"، أي نحو {per_palm:,.0f} لتر لكل نخلة" if per_palm is not None else ""
            base_part = f"، مقارنة بالري الحالي البالغ {b_liters:,.0f} لتر يومياً" if b_liters is not None else ""
            crop_only_clause = (
                "؛ وهو احتياج المحصول فقط دون مياه غسل الأملاح ولا يُعد جدول ري آمناً وحده"
                if rec_cand != "S1"
                else ""
            )
            parts.append(f"احتياج النخيل اليومي المقدر {gross_l:,.0f} لتر يومياً{palm_part}{base_part}{crop_only_clause}.")
        if b_lvl == "low":
            ece_part = f" عند ملوحة تربة نموذجية {b_ece:.2f} ديسي سيمنز لكل متر" if b_ece is not None else ""
            parts.append(f"مخاطر الملوحة النموذجية منخفضة{ece_part}، وهذا تقدير نموذجي وليس سلامة ميدانية مؤكدة.")
        elif b_lvl == "moderate":
            ece_part = f" عند {b_ece:.2f} ديسي سيمنز لكل متر" if b_ece is not None else ""
            parts.append(f"مخاطر الملوحة النموذجية متوسطة{ece_part}، وتلزم متابعة فحص التربة والصرف.")
        elif b_lvl == "high":
            parts.append("مخاطر الملوحة النموذجية مرتفعة حالياً؛ لا تخفض كمية الري لحماية الجذور.")
        else:
            parts.append("بعض قياسات الملوحة أو الري غير مكتملة، فتبقى التوصية التلقائية محجوبة مؤقتاً.")

        if status == "feasible_requires_review" and best_feas.get("daily_liters") is not None:
            opt_intro = "كبديل مشروط لتقليل المياه يوجد خيار" if is_reduce_q else "يوجد بديل نموذجي مشروط"
            parts.append(
                f"{opt_intro} بنحو {best_feas['daily_liters']:,.0f} لتر يومياً، وتبقى التوصية المباشرة محجوبة لحين تأكيد مهندس زراعي لفحص التربة والصرف."
            )
        elif status == "actionable" and actionable.get("daily_liters") is not None:
            parts.append(
                f"يشير النموذج إلى خيار منخفض المخاطر بنحو {actionable['daily_liters']:,.0f} لتر يومياً، مع ضرورة تأكيد ملوحة التربة والصرف ميدانياً."
            )
        elif engine_needs_review:
            parts.append("تبقى التوصية التلقائية محجوبة لحين مراجعة مهندس زراعي وتأكيد فحص التربة المخبري.")
        else:
            parts.append("الخطوة التالية هي فحص ملوحة التربة مخبرياً ومراجعة الصرف وتحديث سجلات الري.")

        return expand_scientific_text_for_speech(" ".join(parts), lang="ar")

    parts_en: list[str] = []
    if lead_sentence:
        parts_en.append(lead_sentence)
    if gross_l is not None:
        palm_part = f", or {per_palm:,.0f} litres per palm" if per_palm is not None else ""
        base_part = f", compared with current watering of {b_liters:,.0f} litres per day" if b_liters is not None else ""
        crop_only_clause = (
            "; this is crop-only demand excluding salt-leaching water and is not a safe standalone irrigation schedule"
            if rec_cand != "S1"
            else ""
        )
        parts_en.append(f"Estimated crop-only water need is {gross_l:,.0f} litres per day{palm_part}{base_part}{crop_only_clause}.")
    if b_lvl == "low":
        ece_part = f" with modeled soil salinity around {b_ece:.2f} deci-siemens per meter" if b_ece is not None else ""
        parts_en.append(f"Salt risk is low modeled risk{ece_part}, which is a model estimate and not confirmed field safety.")
    elif b_lvl == "moderate":
        ece_part = f" around {b_ece:.2f} deci-siemens per meter" if b_ece is not None else ""
        parts_en.append(f"Modeled salt risk is moderate{ece_part}, so monitor soil salinity and drainage closely.")
    elif b_lvl == "high":
        parts_en.append("Modeled salt risk is high right now, so do not reduce irrigation water.")
    else:
        parts_en.append("Required salinity or baseline watering records are incomplete, so automatic guidance remains withheld.")

    if status == "feasible_requires_review" and best_feas.get("daily_liters") is not None:
        opt_intro = "For water reduction, a conditional alternative exists" if is_reduce_q else "A conditional alternative exists"
        parts_en.append(
            f"{opt_intro} around {best_feas['daily_liters']:,.0f} litres per day, but automatic changes stay withheld until an agricultural specialist confirms lab soil salinity and drainage."
        )
    elif status == "actionable" and actionable.get("daily_liters") is not None:
        parts_en.append(
            f"The model identifies a lower-risk option around {actionable['daily_liters']:,.0f} litres per day, subject to field confirmation of soil salinity and drainage."
        )
    elif engine_needs_review:
        parts_en.append("Automatic schedule changes remain withheld until an agricultural specialist reviews lab soil salinity and drainage.")
    else:
        parts_en.append("Next steps are to check laboratory soil salinity, review field drainage, and update watering records.")

    return expand_scientific_text_for_speech(" ".join(parts_en), lang="en")


def _ensure_simulated_telemetry_disclosure(
    reply: str,
    context: dict[str, Any],
    lang: Literal["en", "ar"],
    intent: ConversationalIntent,
) -> str:
    """Guarantee every agricultural AI response clearly labels SIMULATED TELEMETRY and withholds current guidance when telemetry is stale."""
    if intent in ("greeting", "thanks", "farewell"):
        return reply
    if context.get("telemetry_stale"):
        s0 = context.get("baseline_s0") or {}
        b_liters = s0.get("daily_liters")
        sal_in = context.get("salinity_input_screening") or {}
        ecw_val = sal_in.get("value_ds_m")
        stale_info = context.get("telemetry_stale_info") or {}
        ts = stale_info.get("timestamp")
        if lang == "ar":
            ref_bits = []
            if b_liters is not None:
                ref_bits.append(f"آخر ري مرجعي محلل: {float(b_liters):,.0f} لتر/يوم")
            if ecw_val is not None:
                ref_bits.append(f"ملوحة مياه الري ECw: {float(ecw_val):.2f} dS/m")
            ref_line = f" ({' · '.join(ref_bits)})" if ref_bits else ""
            ts_line = f" بتاريخ {ts}" if ts else ""
            return (
                "**آخر تحليل صالح — بيانات استشعار قديمة (SIMULATED TELEMETRY)**\n\n"
                f"بيانات الاستشعار المحاكاة حالياً غير صالحة أو قديمة أو غير متصلة، ولذلك يتم **حجب إرشادات وتوصيات الري الحالية** وعدم اعتماد التوصيات السابقة كإرشاد حالي.\n\n"
                f"- **آخر تحليل صالح محتفظ به للاطلاع فقط{ts_line}**:{ref_line}.\n"
                "- **الخطوة التالية المطلوبة**: استعد قراءات محاكاة صالحة وأعد تشغيل التحليل في المحطة الحقلية الافتراضية (أو افصل المحاكاة للعودة إلى بيانات المزرعة اليدوية) قبل تقييم أي تغيير في الري."
            )
        ref_bits = []
        if b_liters is not None:
            ref_bits.append(f"last analyzed baseline: {float(b_liters):,.0f} L/day")
        if ecw_val is not None:
            ref_bits.append(f"water ECw: {float(ecw_val):.2f} dS/m")
        ref_line = f" ({', '.join(ref_bits)})" if ref_bits else ""
        ts_line = f" from {ts}" if ts else ""
        return (
            "**Last valid analysis — outdated telemetry (SIMULATED TELEMETRY)**\n\n"
            "Simulated telemetry is currently invalid, stale, or disconnected, so **current irrigation guidance and conservation recommendations are withheld**. Previous recommendations are NOT current.\n\n"
            f"- **Retained reference snapshot{ts_line}**{ref_line}: kept for reference only (not current).\n"
            "- **Required next step**: Restore valid telemetry and re-analyze in the Virtual Field Station (or exit simulated telemetry to return to manual farm inputs) before evaluating any irrigation changes."
        )
    if not context.get("simulated_telemetry_active"):
        return reply
    if "SIMULATED TELEMETRY" in reply.upper() or "بيانات استشعار محاكاة" in reply:
        return reply
    if lang == "ar":
        banner = (
            "**تنبيه: بيانات استشعار محاكاة (SIMULATED TELEMETRY)** — هذه النتائج مبنية على نموذج محاكاة "
            "للمحطة الحقلية الافتراضية (ESP32) وليست قراءات من حساسات ميدانية حقيقية، كما أن الموصلية الظاهرية للتربة لا تُعامل كفحص مخبري ECe.\n\n"
        )
    else:
        banner = (
            "**SIMULATED TELEMETRY** — These outputs use the deterministic Virtual Field Station ESP32 "
            "integration prototype, not real physical field sensors. Bulk soil EC is never treated as laboratory ECe.\n\n"
        )
    return banner + reply


def run_copilot_chat(
    question: str,
    lang: Literal["en", "ar"],
    analysis_inputs: dict[str, Any],
    analysis_result: dict[str, Any],
    settings: Settings,
    history: list[dict[str, str]] | None = None,
    farm_profile: dict[str, Any] | None = None,
    weather_meta: dict[str, Any] | None = None,
    dashboard_context: dict[str, Any] | None = None,
    offline_only: bool = False,
    client_key: str = "local",
    provider_override: LLMProvider | None = None,
    http_client: httpx.Client | None = None,
    audience: Literal["farmer", "expert"] = "expert",
) -> dict[str, Any]:
    """
    Execute a grounded Copilot turn with rate limiting, context bounds,
    post-generation guardrails, separate spoken summary generation,
    and graceful offline deterministic fallback.
    """
    t0 = time.perf_counter()
    correlation_id = uuid.uuid4().hex[:12]

    limiter = get_rate_limiter(settings.llm_rate_limit_rpm)
    limiter.check_and_consume(client_key)

    bounded_history = (history or [])[-settings.llm_max_history_turns :]
    context = build_grounded_context(
        analysis_inputs=analysis_inputs,
        analysis_result=analysis_result,
        farm_profile=farm_profile,
        weather_meta=weather_meta,
        dashboard_context=dashboard_context,
        max_chars=settings.llm_max_context_chars,
    )

    provider = None if offline_only else (provider_override or build_provider(settings, client=http_client))
    secret_key = settings.resolve_gemini_api_key()
    intent = classify_conversational_intent(question, history=bounded_history)
    origin_val = str((context.get("farm_profile") or {}).get("origin") or "synthetic_demonstration")
    source_kind = "synthetic_demo" if origin_val in ("synthetic_demonstration", "simulated_telemetry") else "private_farm"

    if provider is None:
        reason = "offline_only_requested" if offline_only else "missing_api_credentials"
        category: FallbackCategory = "offline_only_requested" if offline_only else "authentication_error"
        reply = _ensure_simulated_telemetry_disclosure(
            generate_deterministic_fallback(
                question, context, lang, audience=audience, history=bounded_history
            ),
            context,
            lang,
            intent,
        )
        spoken_summary = build_copilot_spoken_summary(
            reply, context, lang, audience=audience, intent=intent, question=question
        )
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        emit_copilot_diagnostic_log(
            correlation_id=correlation_id,
            mode_used="offline_deterministic_fallback",
            provider=settings.llm_provider,
            model=None,
            fallback_category=category,
            fallback_reason=reason,
            http_status=None,
            latency_ms=latency_ms,
            audience=audience,
            lang=lang,
            intent=intent,
            source_kind=source_kind,
            guardrail_flags=[],
            secret_to_scrub=secret_key,
        )
        return {
            "reply": reply,
            "spoken_summary": spoken_summary,
            "lang": lang,
            "audience": audience,
            "provider": settings.llm_provider,
            "model": None,
            "mode_used": "offline_deterministic_fallback",
            "fallback_category": category,
            "fallback_reason": reason,
            "upstream_http_status": None,
            "latency_ms": latency_ms,
            "correlation_id": correlation_id,
            "guardrail_flags": [],
            "recommendation_status": context["recommendation_gating"]["recommendation_status"],
            "grounded_sources": context["approved_references"],
            "advisory_only": True,
        }

    system_prompt = build_system_prompt(lang, context, audience=audience)
    active_provider = provider
    failover_used = False
    try:
        try:
            raw_reply = active_provider.generate(
                system_prompt=system_prompt,
                user_prompt=question,
                history=bounded_history,
                timeout_s=settings.llm_timeout_seconds,
            )
        except CopilotError as primary_exc:
            # Bounded single-hop failover to verified secondary text model on transient 503/5xx/429/404/timeout
            # (never on 401/403 authentication errors; deterministic fallback & all guardrails remain intact).
            fallback_model = getattr(settings, "gemini_fallback_model", None)
            should_failover = (
                primary_exc.category in ("provider_error", "quota_exceeded", "timeout")
                and primary_exc.http_status not in (400, 401, 403)
                and provider_override is None
                and bool(fallback_model)
                and fallback_model != getattr(active_provider, "model", None)
            )
            if not should_failover:
                raise
            alt_provider = build_provider(settings, client=http_client, model_override=fallback_model)
            if alt_provider is None:
                raise
            active_provider = alt_provider
            failover_used = True
            secondary_timeout = min(float(settings.llm_timeout_seconds), 18.0)
            raw_reply = active_provider.generate(
                system_prompt=system_prompt,
                user_prompt=question,
                history=bounded_history,
                timeout_s=secondary_timeout,
            )

        upstream_status = getattr(active_provider, "last_http_status", 200)
        if not normalize_latex_and_markdown_text(raw_reply).strip():
            raise CopilotError(
                "LLM response rejected by post-generation guardrails (empty after normalization).",
                category="guardrail_rejection",
                http_status=upstream_status,
            )
        guarded_reply, flags = apply_response_guardrails(
            raw_reply,
            context=context,
            lang=lang,
            secret_to_scrub=secret_key,
            intent=intent,
            audience=audience,
            requires_advisory_caveat=_is_advisory_or_schedule_query(question),
        )
        if failover_used:
            flags = [*flags, "secondary_model_failover"]
        if not guarded_reply.strip():
            raise CopilotError(
                "LLM response rejected by post-generation guardrails.",
                category="guardrail_rejection",
                http_status=upstream_status,
            )
        spoken_summary = build_copilot_spoken_summary(
            guarded_reply, context, lang, audience=audience, intent=intent, question=question
        )
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        provider_name = getattr(active_provider, "name", settings.llm_provider)
        model_name = getattr(active_provider, "model", settings.gemini_model)
        emit_copilot_diagnostic_log(
            correlation_id=correlation_id,
            mode_used="llm",
            provider=provider_name,
            model=model_name,
            fallback_category=None,
            fallback_reason=None,
            http_status=upstream_status,
            latency_ms=latency_ms,
            audience=audience,
            lang=lang,
            intent=intent,
            source_kind=source_kind,
            guardrail_flags=flags,
            secret_to_scrub=secret_key,
        )
        return {
            "reply": _ensure_simulated_telemetry_disclosure(guarded_reply, context, lang, intent),
            "spoken_summary": spoken_summary,
            "lang": lang,
            "audience": audience,
            "provider": provider_name,
            "model": model_name,
            "mode_used": "llm",
            "fallback_category": None,
            "fallback_reason": None,
            "upstream_http_status": upstream_status,
            "latency_ms": latency_ms,
            "correlation_id": correlation_id,
            "guardrail_flags": flags,
            "recommendation_status": context["recommendation_gating"]["recommendation_status"],
            "grounded_sources": context["approved_references"],
            "advisory_only": True,
        }
    except CopilotError as exc:
        fallback_reply = _ensure_simulated_telemetry_disclosure(
            generate_deterministic_fallback(
                question, context, lang, audience=audience, history=bounded_history
            ),
            context,
            lang,
            intent,
        )
        spoken_summary = build_copilot_spoken_summary(
            fallback_reply, context, lang, audience=audience, intent=intent, question=question
        )
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        provider_name = getattr(provider, "name", settings.llm_provider)
        model_name = getattr(provider, "model", settings.gemini_model)
        fb_flags = ["llm_unavailable_fallback"]
        if exc.category == "guardrail_rejection":
            fb_flags.append("guardrail_rejection")
        emit_copilot_diagnostic_log(
            correlation_id=correlation_id,
            mode_used="offline_deterministic_fallback",
            provider=provider_name,
            model=model_name,
            fallback_category=exc.category,
            fallback_reason=str(exc),
            http_status=exc.http_status,
            latency_ms=latency_ms,
            audience=audience,
            lang=lang,
            intent=intent,
            source_kind=source_kind,
            guardrail_flags=fb_flags,
            secret_to_scrub=secret_key,
        )
        return {
            "reply": fallback_reply,
            "spoken_summary": spoken_summary,
            "lang": lang,
            "audience": audience,
            "provider": provider_name,
            "model": model_name,
            "mode_used": "offline_deterministic_fallback",
            "fallback_category": exc.category,
            "fallback_reason": str(exc),
            "upstream_http_status": exc.http_status,
            "latency_ms": latency_ms,
            "correlation_id": correlation_id,
            "guardrail_flags": fb_flags,
            "recommendation_status": context["recommendation_gating"]["recommendation_status"],
            "grounded_sources": context["approved_references"],
            "advisory_only": True,
        }
