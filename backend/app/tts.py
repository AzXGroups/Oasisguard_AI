"""Optional Gemini 3.8 Flash-Lite Text-to-Speech service with caching, privacy consent, rate limiting, and browser fallback."""

from __future__ import annotations

import base64
from collections import OrderedDict
import hashlib
import io
import re
import threading
from typing import Any, Literal, Protocol
import wave

import httpx

from app.config import Settings
from app.copilot import RateLimitExceeded, SlidingWindowRateLimiter
from oasisguard.voice_accessibility import expand_scientific_text_for_speech


class TtsError(RuntimeError):
    """Raised when the external Gemini TTS API fails, times out, or returns invalid audio."""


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


def build_tts_prompt(spoken_text: str, lang: Literal["en", "ar"]) -> str:
    """Wrap expanded spoken text with friendly, lively, reassuring female advisor delivery instructions preserving exact numbers & warnings."""
    if lang == "ar":
        return (
            "تحدثي كمستشارة زراعية ودودة وخبيرة في محادثة طبيعية. "
            "استخدمي صوتاً نسائياً دافئاً وحيوياً بنبرة معبّرة وتوقفات طبيعية وأسلوب مطمئن، "
            "وتجنبي الإلقاء الآلي والرتابة والمبالغة في الحماس. "
            "اقرئي الملخص الزراعي التالي بدقة دون إضافة أو حذف أو تغيير أي أرقام أو استنتاجات أو تحذيرات سلامة:\n\n"
            f"{spoken_text}"
        )
    return (
        "Speak like a friendly, knowledgeable agricultural advisor having a natural conversation. "
        "Use a warm, lively female voice with expressive intonation, natural pauses, and a reassuring tone. "
        "Avoid robotic narration, monotonous pacing, and exaggerated enthusiasm. "
        "Read the following agricultural summary aloud accurately without adding, removing, or altering any numbers, conclusions, or safety warnings:\n\n"
        f"{spoken_text}"
    )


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

    def synthesize(
        self,
        prompt_text: str,
        voice_name: str,
        timeout_s: float,
    ) -> tuple[bytes, str]:
        url = f"{self.base_url}/v1beta/models/{self.model}:generateContent"
        body = {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": prompt_text}],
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
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self._api_key,
        }

        owns_client = self._client is None
        http = self._client or httpx.Client(timeout=timeout_s)
        try:
            try:
                response = http.post(url, json=body, headers=headers, timeout=timeout_s)
                response.raise_for_status()
                payload = response.json()
            except httpx.TimeoutException as exc:
                raise TtsError("Gemini TTS request timed out.") from exc
            except httpx.HTTPStatusError as exc:
                detail = ""
                try:
                    err_json = exc.response.json()
                    raw_msg = (err_json.get("error") or {}).get("message", "") if isinstance(err_json, dict) else ""
                    if raw_msg:
                        safe_msg = str(raw_msg).replace(self._api_key, "[REDACTED]").strip()[:180]
                        detail = f" ({safe_msg})"
                except ValueError:
                    pass
                raise TtsError(f"Gemini TTS returned HTTP {exc.response.status_code}{detail}.") from exc
            except (httpx.HTTPError, ValueError) as exc:
                raise TtsError("Gemini TTS service could not be reached or returned invalid JSON.") from exc
        finally:
            if owns_client:
                http.close()

        candidates = payload.get("candidates") if isinstance(payload, dict) else None
        if not isinstance(candidates, list) or not candidates:
            raise TtsError("Gemini TTS response contained no candidates.")
        parts = ((candidates[0].get("content") or {}).get("parts")) or []
        for part in parts:
            if not isinstance(part, dict):
                continue
            inline = part.get("inlineData") or part.get("inline_data")
            if isinstance(inline, dict) and inline.get("data"):
                try:
                    raw_audio = base64.b64decode(str(inline["data"]), validate=True)
                except Exception as exc:
                    raise TtsError("Gemini TTS returned malformed base64 audio.") from exc
                mime = str(inline.get("mimeType") or inline.get("mime_type") or "audio/L16;codec=pcm;rate=24000")
                return normalize_audio_to_wav(raw_audio, mime)
        raise TtsError("Gemini TTS response contained no audio inlineData part.")


def build_tts_provider(
    settings: Settings,
    client: httpx.Client | None = None,
) -> TtsProvider | None:
    if not settings.tts_enabled:
        return None
    key = settings.resolve_gemini_api_key()
    if not key:
        return None
    return GeminiTtsProvider(
        api_key=key,
        model=settings.gemini_tts_model,
        base_url=settings.gemini_base_url,
        client=client,
    )


def tts_status_payload(settings: Settings) -> dict[str, Any]:
    """Return non-sensitive Gemini TTS capability status for frontend coordination."""
    return {
        "enabled": bool(settings.tts_enabled),
        "provider": "gemini",
        "model": settings.gemini_tts_model,
        "voice_en": settings.gemini_tts_voice_en,
        "voice_ar": settings.gemini_tts_voice_ar,
        "api_key_configured": bool(settings.resolve_gemini_api_key()),
        "ready": bool(settings.tts_enabled and settings.resolve_gemini_api_key()),
        "browser_fallback_available": True,
        "rate_limit_rpm": settings.tts_rate_limit_rpm,
        "max_chars": settings.tts_max_chars,
        "demo_cache_entries": get_demo_audio_cache().size(),
        "private_farm_requires_consent": True,
        "billing_note": (
            "Gemini TTS models may require a billing-enabled Gemini API project; "
            "free browser speech synthesis is always available automatically as fallback."
        ),
    }


def synthesize_tts_audio(
    text: str,
    lang: Literal["en", "ar"],
    settings: Settings,
    *,
    source_kind: Literal["synthetic_demo", "private_farm"] = "synthetic_demo",
    external_tts_consent: bool = False,
    client_key: str = "local",
    provider_override: TtsProvider | None = None,
    http_client: httpx.Client | None = None,
) -> dict[str, Any]:
    """
    Generate optional Gemini TTS audio on-demand with privacy consent enforcement,
    synthetic demo audio caching, per-client rate limiting, and clean browser fallback metadata.
    """
    expanded = expand_scientific_text_for_speech(text, lang=lang)
    if not expanded:
        raise ValueError("Spoken text is empty after formatting cleanup.")
    if len(expanded) > settings.tts_max_chars:
        # Preserve ending warnings when trimming unexpectedly long text
        head = expanded[: max(120, settings.tts_max_chars - 240)].rsplit(" ", 1)[0]
        tail = expanded[-220:]
        expanded = f"{head}. {tail}" if tail not in head else head

    voice_name = settings.gemini_tts_voice_ar if lang == "ar" else settings.gemini_tts_voice_en

    def _browser_fallback(reason: str) -> dict[str, Any]:
        return {
            "mode_used": "browser_fallback",
            "fallback_reason": reason,
            "provider": "gemini",
            "model": settings.gemini_tts_model,
            "voice_name": voice_name,
            "lang": lang,
            "cached": False,
            "mime_type": None,
            "audio_base64": None,
            "spoken_text": expanded,
        }

    # 1. Privacy gate: NEVER send private farm text to external Gemini TTS without explicit consent
    if source_kind == "private_farm" and not external_tts_consent:
        return _browser_fallback("private_farm_consent_required")

    # 2. Optional feature gate & credentials check (no external calls unless explicitly enabled & configured)
    if not settings.tts_enabled and provider_override is None:
        return _browser_fallback("tts_disabled_by_config")

    provider = provider_override or build_tts_provider(settings, client=http_client)
    if provider is None:
        return _browser_fallback("missing_api_credentials")

    # 3. Synthetic demo cache lookup BEFORE consuming external API call (never cache private farm data)
    cache_key: str | None = None
    if source_kind == "synthetic_demo":
        digest = hashlib.sha256(f"{provider.model}|{voice_name}|{lang}|{expanded}".encode("utf-8")).hexdigest()
        cache_key = digest
        hit = get_demo_audio_cache().get(digest)
        if hit is not None:
            return {
                "mode_used": "gemini_tts",
                "fallback_reason": None,
                "provider": getattr(provider, "name", "gemini"),
                "model": getattr(provider, "model", settings.gemini_tts_model),
                "voice_name": voice_name,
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
        raise TtsRateLimitExceeded(str(exc)) from exc

    # 5. Call Gemini 3.8 Flash-Lite TTS with verbatim warm/calm agricultural advisor delivery
    prompt_text = build_tts_prompt(expanded, lang=lang)
    try:
        audio_bytes, mime_type = provider.synthesize(
            prompt_text=prompt_text,
            voice_name=voice_name,
            timeout_s=settings.tts_timeout_seconds,
        )
    except TtsError as exc:
        return _browser_fallback(str(exc))

    audio_b64 = base64.b64encode(audio_bytes).decode("ascii")
    if cache_key is not None:
        get_demo_audio_cache().put(
            cache_key,
            {"mime_type": mime_type, "audio_base64": audio_b64},
            max_entries=settings.tts_cache_max_entries,
        )

    return {
        "mode_used": "gemini_tts",
        "fallback_reason": None,
        "provider": getattr(provider, "name", "gemini"),
        "model": getattr(provider, "model", settings.gemini_tts_model),
        "voice_name": voice_name,
        "lang": lang,
        "cached": False,
        "mime_type": mime_type,
        "audio_base64": audio_b64,
        "spoken_text": expanded,
    }
