"""Optional Gemini 3.8 Flash-Lite Text-to-Speech service with caching, privacy consent, rate limiting, and browser fallback."""

from __future__ import annotations

import base64
from collections import OrderedDict
import hashlib
import io
import json
import logging
import re
import threading
import time
from typing import Any, Literal, Protocol
import uuid
import wave

import httpx

from app.config import Settings
from app.copilot import RateLimitExceeded, SlidingWindowRateLimiter
from oasisguard.voice_accessibility import expand_scientific_text_for_speech

LOGGER = logging.getLogger("oasisguard.tts")

# Bump whenever synthesis request format changes so stale/prompt-bleed audio is never served.
TTS_CACHE_SCHEMA_VERSION = "v2-clean-transcript"

SUPPORTED_TTS_VOICES: tuple[dict[str, str], ...] = (
    {
        "id": "Charon",
        "label_en": "Charon — Calm, informative advisor",
        "label_ar": "شارون — مستشار هادئ وواضح",
        "style": "informative_calm",
    },
    {
        "id": "Aoede",
        "label_en": "Aoede — Warm, expressive advisor",
        "label_ar": "آويدي — مستشارة دافئة ومعبّرة",
        "style": "warm_expressive",
    },
    {
        "id": "Sulafat",
        "label_en": "Sulafat — Warm, reassuring advisor",
        "label_ar": "سلافات — مستشارة دافئة ومطمئنة",
        "style": "warm_reassuring",
    },
)
ALLOWED_TTS_VOICE_IDS: frozenset[str] = frozenset(v["id"] for v in SUPPORTED_TTS_VOICES)

VOICE_PREVIEW_SCRIPTS: dict[str, str] = {
    "en": (
        "Hello from OasisGuard. Today's demo crop water need is 6,353 litres per day for 50 date palms—"
        "modeled advisory estimates that require specialist review before changing irrigation."
    ),
    "ar": (
        "مرحباً بك في أويسس جارد. احتياج النخيل اليومي في العرض التجريبي 6,353 لتر يومياً لخمسين نخلة، "
        "وهي تقديرات نموذجية إرشادية تتطلب مراجعة مختص قبل تعديل الري."
    ),
}

TtsAudioOrigin = Literal["live_cloud_tts", "cached_demo_audio", "device_browser_tts"]
TtsContentKind = Literal["voice_preview", "demo_summary", "dynamic_answer"]

TtsFallbackCategory = Literal[
    "tts_disabled",
    "private_farm_consent_required",
    "authentication_error",
    "billing_required",
    "quota_exceeded",
    "model_unavailable",
    "timeout",
    "provider_error",
]


class TtsError(RuntimeError):
    """Raised when the external Gemini TTS API fails, times out, or returns invalid audio."""

    def __init__(
        self,
        message: str,
        *,
        category: TtsFallbackCategory = "provider_error",
        http_status: int | None = None,
        retry_after_seconds: float | None = None,
    ) -> None:
        super().__init__(message)
        self.category: TtsFallbackCategory = category
        self.http_status: int | None = http_status
        self.retry_after_seconds: float | None = retry_after_seconds


def _parse_retry_after_seconds(headers: Any, message: str = "") -> float | None:
    """Extract bounded provider retry-after delay (in seconds) from HTTP headers or error text."""
    try:
        hdr = headers.get("retry-after") if headers is not None else None
        if hdr is not None and str(hdr).strip():
            val = float(str(hdr).strip())
            if 0 < val <= 3600:
                return round(val, 2)
    except (TypeError, ValueError):
        pass
    m = re.search(r"retry\s+in\s+(\d+(?:\.\d+)?)\s*s", message or "", flags=re.IGNORECASE)
    if m:
        try:
            val = float(m.group(1))
            if 0 < val <= 3600:
                return round(val, 2)
        except ValueError:
            pass
    return None


def _is_transient_tts_error(exc: TtsError, max_retry_wait_s: float) -> tuple[bool, float]:
    """Decide whether a Gemini TTS error is transient and safe to retry once without abusing provider quotas."""
    if exc.category in {"authentication_error", "billing_required", "model_unavailable", "tts_disabled", "private_farm_consent_required"}:
        return False, 0.0
    if exc.category == "timeout":
        return True, min(0.8, max(0.1, max_retry_wait_s))
    if exc.category == "provider_error" and (exc.http_status is None or exc.http_status in {500, 502, 503, 504}):
        return True, min(1.0, max(0.1, max_retry_wait_s))
    if exc.category == "quota_exceeded":
        # Strictly respect provider quotas: ONLY retry HTTP 429 when provider gives a short retry-after <= bound.
        if exc.retry_after_seconds is not None and 0 < exc.retry_after_seconds <= max_retry_wait_s:
            return True, exc.retry_after_seconds
        return False, 0.0
    return False, 0.0


def _classify_tts_http_error(status_code: int, message: str = "") -> TtsFallbackCategory:
    low = (message or "").lower()
    if status_code == 429 or "quota" in low or "resource_exhausted" in low or "rate limit" in low:
        return "quota_exceeded"
    if "billing" in low or "paid" in low or "payment" in low:
        return "billing_required"
    if status_code == 404 or "not found" in low or "not supported" in low:
        return "model_unavailable"
    if status_code in (401, 403) or "api key" in low or "permission" in low:
        return "authentication_error"
    return "provider_error"


def emit_tts_diagnostic_log(
    *,
    correlation_id: str,
    mode_used: str,
    audio_origin: TtsAudioOrigin,
    content_kind: TtsContentKind,
    provider: str,
    model: str,
    voice_name: str,
    lang: str,
    source_kind: str,
    cached: bool,
    attempts: int,
    fallback_category: TtsFallbackCategory | None,
    fallback_reason: str | None,
    http_status: int | None,
    retry_after_seconds: float | None,
    mime_type: str | None,
    audio_bytes_len: int,
    latency_ms: float,
    secret_to_scrub: str | None = None,
) -> dict[str, Any]:
    """Emit one sanitized JSON diagnostic log per TTS request (never logs API keys or private farm text)."""
    safe_reason = str(fallback_reason or "").strip() or None
    if safe_reason and secret_to_scrub:
        safe_reason = safe_reason.replace(secret_to_scrub, "[REDACTED]")
    if safe_reason:
        safe_reason = safe_reason[:180]
    record: dict[str, Any] = {
        "event": "tts_synthesize",
        "correlation_id": correlation_id,
        "mode_used": mode_used,
        "audio_origin": audio_origin,
        "content_kind": content_kind,
        "provider": provider,
        "model": model,
        "voice_name": voice_name,
        "lang": lang,
        "source_kind": source_kind,
        "cached": cached,
        "attempts": attempts,
        "fallback_category": fallback_category,
        "fallback_reason": safe_reason,
        "http_status": http_status,
        "retry_after_seconds": retry_after_seconds,
        "mime_type": mime_type,
        "audio_bytes": audio_bytes_len,
        "latency_ms": round(latency_ms, 1),
    }
    serialized = json.dumps(record, ensure_ascii=False)
    if mode_used == "gemini_tts":
        LOGGER.info(serialized)
    else:
        LOGGER.warning(serialized)
    return record


class TtsRateLimitExceeded(RateLimitExceeded):
    """Raised when a caller exceeds the configured TTS requests-per-minute quota."""


class TtsProvider(Protocol):
    name: str
    model: str

    def synthesize(
        self,
        prompt_text: str,
        voice_name: str,
        timeout_s: float,
    ) -> tuple[bytes, str]: ...


_TTS_RATE_LIMITER = SlidingWindowRateLimiter(max_requests=12, window_seconds=60.0)


def get_tts_rate_limiter(rpm: int) -> SlidingWindowRateLimiter:
    target = max(1, rpm)
    if _TTS_RATE_LIMITER.max_requests != target:
        _TTS_RATE_LIMITER.max_requests = target
    return _TTS_RATE_LIMITER


class _SyntheticDemoAudioCache:
    """Thread-safe bounded LRU cache strictly for synthetic demonstration summaries (never private farm data)."""

    def __init__(self, max_entries: int = 48) -> None:
        self._max_entries = max(1, max_entries)
        self._store: OrderedDict[str, dict[str, Any]] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, key: str) -> dict[str, Any] | None:
        with self._lock:
            val = self._store.get(key)
            if val is None:
                return None
            self._store.move_to_end(key)
            return dict(val)

    def put(self, key: str, value: dict[str, Any], max_entries: int | None = None) -> None:
        with self._lock:
            if max_entries is not None:
                self._max_entries = max(1, max_entries)
            self._store[key] = dict(value)
            self._store.move_to_end(key)
            while len(self._store) > self._max_entries:
                self._store.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()

    def size(self) -> int:
        with self._lock:
            return len(self._store)


_DEMO_AUDIO_CACHE = _SyntheticDemoAudioCache()


def get_demo_audio_cache() -> _SyntheticDemoAudioCache:
    return _DEMO_AUDIO_CACHE


def pcm_to_wav_bytes(
    pcm_bytes: bytes,
    sample_rate: int = 24000,
    channels: int = 1,
    sample_width_bytes: int = 2,
) -> bytes:
    """Wrap raw 16-bit signed little-endian linear PCM bytes into a standard browser-playable RIFF/WAVE container."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sample_width_bytes)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    return buf.getvalue()


def normalize_audio_to_wav(raw_bytes: bytes, mime_type: str) -> tuple[bytes, str]:
    """Ensure browser-playable audio output, wrapping raw Gemini L16/PCM payloads into standard WAV."""
    if not raw_bytes:
        raise TtsError("Gemini TTS returned empty audio payload.")
    mt = (mime_type or "").lower()
    if raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WAVE":
        return raw_bytes, "audio/wav"
    if "l16" in mt or "pcm" in mt or not mt:
        rate_match = re.search(r"rate=(\d+)", mt)
        sample_rate = int(rate_match.group(1)) if rate_match else 24000
        if sample_rate < 8000 or sample_rate > 96000:
            sample_rate = 24000
        return pcm_to_wav_bytes(raw_bytes, sample_rate=sample_rate), "audio/wav"
    if "mpeg" in mt or "mp3" in mt:
        return raw_bytes, "audio/mpeg"
    if "ogg" in mt:
        return raw_bytes, "audio/ogg"
    if "wav" in mt:
        return pcm_to_wav_bytes(raw_bytes), "audio/wav"
    return raw_bytes, mime_type


def model_supports_separated_system_instruction(model: str) -> bool:
    """Return True only for models that accept a separate top-level systemInstruction for speech style.

    Dedicated Gemini TTS models (*-tts, *-tts-preview) treat user text strictly as a verbatim
    transcript and do not reliably separate inline instructions; they MUST receive a minimal
    text-only synthesis request and rely on the selected prebuilt voice's default style.
    """
    low = (model or "").strip().lower()
    if not low:
        return False
    if low.endswith("-tts") or "-tts-" in low or low.endswith("_tts"):
        return False
    return True


def build_tts_speaking_instruction(
    lang: Literal["en", "ar"],
    voice_name: str = "Charon",
) -> str:
    """Concise speaking style instruction used ONLY in a separated systemInstruction field when supported."""
    if lang == "ar":
        return (
            "Deliver the Arabic agricultural summary naturally and clearly in a calm advisor tone. "
            "Read only the provided transcript verbatim without altering numbers, units, or warnings."
        )
    return (
        "Deliver the agricultural summary naturally and clearly in a calm advisor tone. "
        "Read only the provided transcript verbatim without altering numbers, units, or warnings."
    )


def build_tts_prompt(
    spoken_text: str,
    lang: Literal["en", "ar"],
    voice_name: str = "Charon",
) -> str:
    """Return ONLY the clean verbatim transcript to be spoken.

    CRITICAL REGRESSION GUARD: Never prepend speaking instructions, stage directions, or
    meta-prompts to the transcript text, because Gemini TTS models can read inline
    instructions aloud before the intended narration.
    """
    return (spoken_text or "").strip()


def build_tts_request_body(
    spoken_text: str,
    *,
    voice_name: str,
    model: str,
    lang: Literal["en", "ar"] = "en",
) -> dict[str, Any]:
    """Build a Gemini generateContent TTS request with strict transcript isolation.

    - `contents[0].parts[0].text` ALWAYS contains ONLY the clean spoken transcript.
    - If the selected model supports separated `systemInstruction`, attach style guidance there.
    - Otherwise (all dedicated Gemini *-tts models), send a minimal text-only request relying
      on `speechConfig.voiceConfig.prebuiltVoiceConfig.voiceName`.
    """
    clean_transcript = build_tts_prompt(spoken_text, lang=lang, voice_name=voice_name)
    body: dict[str, Any] = {
        "contents": [
            {
                "role": "user",
                "parts": [{"text": clean_transcript}],
            }
        ],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {
                        "voiceName": voice_name,
                    }
                }
            },
        },
    }
    if model_supports_separated_system_instruction(model):
        body["systemInstruction"] = {
            "parts": [{"text": build_tts_speaking_instruction(lang=lang, voice_name=voice_name)}]
        }
    return body


class GeminiTtsProvider:
    """Google Gemini REST Text-to-Speech provider (header-based auth; never exposes credentials)."""

    name = "gemini"

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-3.8-flash-lite-tts",
        base_url: str = "https://generativelanguage.googleapis.com",
        client: httpx.Client | None = None,
    ) -> None:
        self._api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self._client = client
        self.last_http_status: int | None = None

    def synthesize(
        self,
        prompt_text: str,
        voice_name: str,
        timeout_s: float,
        lang: Literal["en", "ar"] = "en",
    ) -> tuple[bytes, str]:
        self.last_http_status = None
        url = f"{self.base_url}/v1beta/models/{self.model}:generateContent"
        body = build_tts_request_body(
            prompt_text,
            voice_name=voice_name,
            model=self.model,
            lang=lang,
        )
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
                raise TtsError("Gemini TTS request timed out.", category="timeout", http_status=None) from exc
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
                cat = _classify_tts_http_error(status_code, str(raw_msg))
                retry_after = _parse_retry_after_seconds(exc.response.headers, str(raw_msg))
                raise TtsError(
                    f"Gemini TTS returned HTTP {status_code}{detail}.",
                    category=cat,
                    http_status=status_code,
                    retry_after_seconds=retry_after,
                ) from exc
            except (httpx.HTTPError, ValueError) as exc:
                raise TtsError(
                    "Gemini TTS service could not be reached or returned invalid JSON.",
                    category="provider_error",
                    http_status=self.last_http_status,
                ) from exc
        finally:
            if owns_client:
                http.close()

        candidates = payload.get("candidates") if isinstance(payload, dict) else None
        if not isinstance(candidates, list) or not candidates:
            raise TtsError("Gemini TTS response contained no candidates.", category="provider_error", http_status=self.last_http_status)
        parts = ((candidates[0].get("content") or {}).get("parts")) or []
        for part in parts:
            if not isinstance(part, dict):
                continue
            inline = part.get("inlineData") or part.get("inline_data")
            if isinstance(inline, dict) and inline.get("data"):
                try:
                    raw_audio = base64.b64decode(str(inline["data"]), validate=True)
                except Exception as exc:
                    raise TtsError("Gemini TTS returned malformed base64 audio.", category="provider_error", http_status=self.last_http_status) from exc
                mime = str(inline.get("mimeType") or inline.get("mime_type") or "audio/L16;codec=pcm;rate=24000")
                return normalize_audio_to_wav(raw_audio, mime)
        raise TtsError("Gemini TTS response contained no audio inlineData part.", category="provider_error", http_status=self.last_http_status)


def build_tts_provider(
    settings: Settings,
    client: httpx.Client | None = None,
    model_override: str | None = None,
) -> TtsProvider | None:
    if not settings.tts_enabled:
        return None
    key = settings.resolve_gemini_api_key()
    if not key:
        return None
    return GeminiTtsProvider(
        api_key=key,
        model=model_override or settings.gemini_tts_model,
        base_url=settings.gemini_base_url,
        client=client,
    )


def tts_status_payload(settings: Settings) -> dict[str, Any]:
    """Return non-sensitive Gemini TTS capability status and selectable voice catalog."""
    return {
        "enabled": bool(settings.tts_enabled),
        "provider": "gemini",
        "model": settings.gemini_tts_model,
        "fallback_model": settings.gemini_tts_fallback_model,
        "default_voice": settings.gemini_tts_voice_en,
        "voice_en": settings.gemini_tts_voice_en,
        "voice_ar": settings.gemini_tts_voice_ar,
        "available_voices": [dict(v) for v in SUPPORTED_TTS_VOICES],
        "api_key_configured": bool(settings.resolve_gemini_api_key()),
        "ready": bool(settings.tts_enabled and settings.resolve_gemini_api_key()),
        "browser_fallback_available": True,
        "arabic_english_voice_blocked": True,
        "rate_limit_rpm": settings.tts_rate_limit_rpm,
        "max_chars": settings.tts_max_chars,
        "cache_schema_version": TTS_CACHE_SCHEMA_VERSION,
        "prompt_isolation_mode": (
            "separated_system_instruction"
            if model_supports_separated_system_instruction(settings.gemini_tts_model)
            else "minimal_text_only"
        ),
        "demo_cache_entries": get_demo_audio_cache().size(),
        "private_farm_requires_consent": True,
        "billing_note": (
            "gemini-3.8-flash-lite-tts (with gemini-3.1-flash-tts-preview fallback) was empirically selected "
            "via live bilingual benchmark (6.5s EN / 7.1s AR native WAV, zero 429s); free browser speech "
            "synthesis remains automatic fallback (Arabic never uses English-only system voices)."
        ),
    }


def synthesize_tts_audio(
    text: str,
    lang: Literal["en", "ar"],
    settings: Settings,
    *,
    voice_name: str | None = None,
    source_kind: Literal["synthetic_demo", "private_farm"] = "synthetic_demo",
    content_kind: TtsContentKind = "demo_summary",
    external_tts_consent: bool = False,
    client_key: str = "local",
    provider_override: TtsProvider | None = None,
    http_client: httpx.Client | None = None,
) -> dict[str, Any]:
    """
    Generate optional Gemini TTS audio on-demand with selectable prebuilt voices (Charon, Aoede, Sulafat),
    privacy consent enforcement, scoped synthetic-demo caching (NEVER substituting demos for dynamic answers),
    quota-respecting bounded retries for transient errors, per-client rate limiting, optional HTTP 404 model
    fallback, and clean browser fallback metadata.
    """
    t0 = time.perf_counter()
    correlation_id = uuid.uuid4().hex[:12]
    secret_key = settings.resolve_gemini_api_key()

    expanded = expand_scientific_text_for_speech(text, lang=lang)
    if not expanded:
        raise ValueError("Spoken text is empty after formatting cleanup.")
    if len(expanded) > settings.tts_max_chars:
        # Preserve ending warnings when trimming unexpectedly long text
        head = expanded[: max(120, settings.tts_max_chars - 240)].rsplit(" ", 1)[0]
        tail = expanded[-220:]
        expanded = f"{head}. {tail}" if tail not in head else head

    default_voice = settings.gemini_tts_voice_ar if lang == "ar" else settings.gemini_tts_voice_en
    selected_voice = voice_name or default_voice
    if selected_voice not in ALLOWED_TTS_VOICE_IDS:
        raise ValueError(f"Unsupported TTS voice '{selected_voice}'. Allowed voices: {', '.join(sorted(ALLOWED_TTS_VOICE_IDS))}.")

    def _browser_fallback(
        reason: str,
        category: TtsFallbackCategory,
        http_status: int | None = None,
        model_used: str | None = None,
        attempts: int = 0,
        retry_after_seconds: float | None = None,
    ) -> dict[str, Any]:
        active_model = model_used or settings.gemini_tts_model
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        emit_tts_diagnostic_log(
            correlation_id=correlation_id,
            mode_used="browser_fallback",
            audio_origin="device_browser_tts",
            content_kind=content_kind,
            provider="gemini",
            model=active_model,
            voice_name=selected_voice,
            lang=lang,
            source_kind=source_kind,
            cached=False,
            attempts=attempts,
            fallback_category=category,
            fallback_reason=reason,
            http_status=http_status,
            retry_after_seconds=retry_after_seconds,
            mime_type=None,
            audio_bytes_len=0,
            latency_ms=latency_ms,
            secret_to_scrub=secret_key,
        )
        return {
            "mode_used": "browser_fallback",
            "audio_origin": "device_browser_tts",
            "content_kind": content_kind,
            "fallback_category": category,
            "fallback_reason": reason,
            "upstream_http_status": http_status,
            "retry_after_seconds": retry_after_seconds,
            "attempts": attempts,
            "latency_ms": latency_ms,
            "correlation_id": correlation_id,
            "provider": "gemini",
            "model": active_model,
            "voice_name": selected_voice,
            "lang": lang,
            "cached": False,
            "mime_type": None,
            "audio_base64": None,
            "spoken_text": expanded,
        }

    # 1. Privacy gate: NEVER send private farm text to external Gemini TTS without explicit consent
    if source_kind == "private_farm" and not external_tts_consent:
        return _browser_fallback("private_farm_consent_required", "private_farm_consent_required")

    # 2. Optional feature gate & credentials check (no external calls unless explicitly enabled & configured)
    if not settings.tts_enabled and provider_override is None:
        return _browser_fallback("tts_disabled_by_config", "tts_disabled")

    provider = provider_override or build_tts_provider(settings, client=http_client)
    if provider is None:
        return _browser_fallback("missing_api_credentials", "authentication_error")

    # 3. Scoped demo cache lookup BEFORE consuming external API call.
    # STRICT ISOLATION: Only cache fixed synthetic demo previews/summaries; NEVER cache private farms or dynamic answers.
    cache_key: str | None = None
    if source_kind == "synthetic_demo" and content_kind in ("voice_preview", "demo_summary"):
        digest = hashlib.sha256(
            f"{TTS_CACHE_SCHEMA_VERSION}|{content_kind}|{provider.model}|{selected_voice}|{lang}|{expanded}".encode("utf-8")
        ).hexdigest()
        cache_key = digest
        hit = get_demo_audio_cache().get(digest)
        if hit is not None:
            latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            emit_tts_diagnostic_log(
                correlation_id=correlation_id,
                mode_used="gemini_tts",
                audio_origin="cached_demo_audio",
                content_kind=content_kind,
                provider=getattr(provider, "name", "gemini"),
                model=hit.get("model") or getattr(provider, "model", settings.gemini_tts_model),
                voice_name=selected_voice,
                lang=lang,
                source_kind=source_kind,
                cached=True,
                attempts=0,
                fallback_category=None,
                fallback_reason=None,
                http_status=200,
                retry_after_seconds=None,
                mime_type=hit["mime_type"],
                audio_bytes_len=len(base64.b64decode(hit["audio_base64"])),
                latency_ms=latency_ms,
                secret_to_scrub=secret_key,
            )
            return {
                "mode_used": "gemini_tts",
                "audio_origin": "cached_demo_audio",
                "content_kind": content_kind,
                "fallback_category": None,
                "fallback_reason": None,
                "upstream_http_status": 200,
                "retry_after_seconds": None,
                "attempts": 0,
                "latency_ms": latency_ms,
                "correlation_id": correlation_id,
                "provider": getattr(provider, "name", "gemini"),
                "model": hit.get("model") or getattr(provider, "model", settings.gemini_tts_model),
                "voice_name": selected_voice,
                "lang": lang,
                "cached": True,
                "mime_type": hit["mime_type"],
                "audio_base64": hit["audio_base64"],
                "spoken_text": expanded,
            }

    # 4. Enforce per-client rate limiting before calling external Gemini TTS
    limiter = get_tts_rate_limiter(settings.tts_rate_limit_rpm)
    try:
        limiter.check_and_consume(client_key)
    except RateLimitExceeded as exc:
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        emit_tts_diagnostic_log(
            correlation_id=correlation_id,
            mode_used="browser_fallback",
            audio_origin="device_browser_tts",
            content_kind=content_kind,
            provider="gemini",
            model=settings.gemini_tts_model,
            voice_name=selected_voice,
            lang=lang,
            source_kind=source_kind,
            cached=False,
            attempts=0,
            fallback_category="quota_exceeded",
            fallback_reason=str(exc),
            http_status=429,
            retry_after_seconds=None,
            mime_type=None,
            audio_bytes_len=0,
            latency_ms=latency_ms,
            secret_to_scrub=secret_key,
        )
        raise TtsRateLimitExceeded(str(exc)) from exc

    # 5. Call Gemini TTS with bounded, quota-respecting retry for transient failures + HTTP 404 model fallback
    prompt_text = build_tts_prompt(expanded, lang=lang, voice_name=selected_voice)
    active_provider = provider
    max_retries = max(0, min(2, int(getattr(settings, "tts_max_retries", 1))))
    max_retry_wait_s = max(0.0, min(5.0, float(getattr(settings, "tts_retry_max_wait_seconds", 4.0))))

    def _invoke_provider(prov: TtsProvider) -> tuple[bytes, str]:
        if isinstance(prov, GeminiTtsProvider):
            return prov.synthesize(
                prompt_text=prompt_text,
                voice_name=selected_voice,
                timeout_s=settings.tts_timeout_seconds,
                lang=lang,
            )
        return prov.synthesize(
            prompt_text=prompt_text,
            voice_name=selected_voice,
            timeout_s=settings.tts_timeout_seconds,
        )

    attempts = 0
    audio_bytes: bytes = b""
    mime_type: str = "audio/wav"
    last_exc: TtsError | None = None

    while attempts <= max_retries:
        attempts += 1
        try:
            audio_bytes, mime_type = _invoke_provider(active_provider)
            last_exc = None
            break
        except TtsError as exc:
            last_exc = exc
            # Optional fallback model on HTTP 404 model_unavailable or exhausted quota_exceeded (does not enable paid billing)
            fallback_model = settings.gemini_tts_fallback_model
            if (
                exc.category in ("model_unavailable", "quota_exceeded")
                and provider_override is None
                and fallback_model
                and fallback_model != active_provider.model
            ):
                # For quota_exceeded, only switch model when no short retry-after applies
                if exc.category == "quota_exceeded":
                    should_retry_primary, _ = _is_transient_tts_error(exc, max_retry_wait_s=max_retry_wait_s)
                    if should_retry_primary and attempts <= max_retries:
                        alt_allowed = False
                    else:
                        alt_allowed = True
                else:
                    alt_allowed = True
                if alt_allowed:
                    alt_provider = build_tts_provider(settings, client=http_client, model_override=fallback_model)
                    if alt_provider is not None:
                        active_provider = alt_provider
                        attempts += 1
                        try:
                            audio_bytes, mime_type = _invoke_provider(active_provider)
                            last_exc = None
                            break
                        except TtsError as exc2:
                            last_exc = exc2
                    break

            should_retry, wait_s = _is_transient_tts_error(exc, max_retry_wait_s=max_retry_wait_s)
            if should_retry and attempts <= max_retries:
                if wait_s > 0:
                    time.sleep(wait_s)
                continue
            break

    if last_exc is not None:
        return _browser_fallback(
            str(last_exc),
            last_exc.category,
            last_exc.http_status,
            model_used=active_provider.model,
            attempts=attempts,
            retry_after_seconds=last_exc.retry_after_seconds,
        )

    audio_b64 = base64.b64encode(audio_bytes).decode("ascii")
    active_model = getattr(active_provider, "model", settings.gemini_tts_model)
    if cache_key is not None:
        get_demo_audio_cache().put(
            cache_key,
            {"mime_type": mime_type, "audio_base64": audio_b64, "model": active_model},
            max_entries=settings.tts_cache_max_entries,
        )

    latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    upstream_status = getattr(active_provider, "last_http_status", 200)
    emit_tts_diagnostic_log(
        correlation_id=correlation_id,
        mode_used="gemini_tts",
        audio_origin="live_cloud_tts",
        content_kind=content_kind,
        provider=getattr(active_provider, "name", "gemini"),
        model=active_model,
        voice_name=selected_voice,
        lang=lang,
        source_kind=source_kind,
        cached=False,
        attempts=attempts,
        fallback_category=None,
        fallback_reason=None,
        http_status=upstream_status,
        retry_after_seconds=None,
        mime_type=mime_type,
        audio_bytes_len=len(audio_bytes),
        latency_ms=latency_ms,
        secret_to_scrub=secret_key,
    )
    return {
        "mode_used": "gemini_tts",
        "audio_origin": "live_cloud_tts",
        "content_kind": content_kind,
        "fallback_category": None,
        "fallback_reason": None,
        "upstream_http_status": upstream_status,
        "retry_after_seconds": None,
        "attempts": attempts,
        "latency_ms": latency_ms,
        "correlation_id": correlation_id,
        "provider": getattr(active_provider, "name", "gemini"),
        "model": active_model,
        "voice_name": selected_voice,
        "lang": lang,
        "cached": False,
        "mime_type": mime_type,
        "audio_base64": audio_b64,
        "spoken_text": expanded,
    }


def synthesize_tts_preview(
    lang: Literal["en", "ar"],
    voice_name: str,
    settings: Settings,
    *,
    client_key: str = "local",
    provider_override: TtsProvider | None = None,
    http_client: httpx.Client | None = None,
) -> dict[str, Any]:
    """Generate or serve a cached synthetic preview clip for comparing prebuilt advisor voices."""
    script = VOICE_PREVIEW_SCRIPTS["ar" if lang == "ar" else "en"]
    return synthesize_tts_audio(
        text=script,
        lang=lang,
        settings=settings,
        voice_name=voice_name,
        source_kind="synthetic_demo",
        content_kind="voice_preview",
        external_tts_consent=False,
        client_key=client_key,
        provider_override=provider_override,
        http_client=http_client,
    )
