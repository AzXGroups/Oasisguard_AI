"""Regression tests for optional Gemini 3.8 Flash-Lite TTS service, caching, privacy consent,
rate limiting, PCM-to-WAV wrapping, secret protection, and automatic browser fallback.
"""

from __future__ import annotations

import base64
import json
import os
from pathlib import Path
import struct

from fastapi.testclient import TestClient
import httpx
import pytest

from app.config import Settings, get_settings
from app.main import create_app
from app.tts import (
    TtsRateLimitExceeded,
    get_demo_audio_cache,
    get_tts_rate_limiter,
    synthesize_tts_audio,
    tts_status_payload,
)


def _fake_pcm_bytes(num_samples: int = 240) -> bytes:
    """Create a tiny valid 16-bit little-endian mono PCM buffer (10 ms @ 24 kHz)."""
    return struct.pack(f"<{num_samples}h", *([0] * num_samples))


def _make_settings(tmp_path: Path, **overrides) -> Settings:
    defaults = dict(
        database_path=tmp_path / "tts_test.db",
        tts_enabled=True,
        gemini_api_key="SECRET-TTS-TEST-KEY-999",
        gemini_tts_model="gemini-3.8-flash-lite-tts",
        gemini_tts_voice_en="Sulafat",
        gemini_tts_voice_ar="Sulafat",
        tts_rate_limit_rpm=12,
        tts_max_chars=900,
        tts_cache_max_entries=16,
    )
    defaults.update(overrides)
    return Settings(**defaults)


def test_tts_disabled_by_default_and_status_exposes_zero_secrets(tmp_path: Path) -> None:
    get_demo_audio_cache().clear()
    settings = Settings(
        database_path=tmp_path / "default.db",
        gemini_api_key="SUPER-SECRET-NEVER-LEAK",
    )
    status = tts_status_payload(settings)
    assert status["enabled"] is False
    assert status["ready"] is False
    assert status["model"] == "gemini-3.8-flash-lite-tts"
    assert status["fallback_model"] == "gemini-3.1-flash-tts-preview"
    assert status["default_voice"] == "Charon"
    assert status["voice_en"] == "Charon"
    assert status["voice_ar"] == "Charon"
    assert [v["id"] for v in status["available_voices"]] == ["Charon", "Aoede", "Sulafat"]
    assert status["arabic_english_voice_blocked"] is True
    assert status["browser_fallback_available"] is True
    assert status["private_farm_requires_consent"] is True
    assert "SUPER-SECRET-NEVER-LEAK" not in json.dumps(status)

    # Disabled config makes zero network calls and falls back cleanly
    out = synthesize_tts_audio(
        "Estimated water need is 6,353 L/day.",
        lang="en",
        settings=settings,
        source_kind="synthetic_demo",
    )
    assert out["mode_used"] == "browser_fallback"
    assert out["fallback_reason"] == "tts_disabled_by_config"
    assert out["audio_base64"] is None
    assert "6,353 litres per day" in out["spoken_text"]


def test_gemini_tts_pcm_to_wav_conversion_verbatim_prompt_and_synthetic_demo_cache(tmp_path: Path) -> None:
    get_demo_audio_cache().clear()
    get_tts_rate_limiter(20).reset()
    settings = _make_settings(tmp_path)

    captured_requests: list[dict] = []
    pcm_b64 = base64.b64encode(_fake_pcm_bytes()).decode("ascii")

    def handler(request: httpx.Request) -> httpx.Response:
        assert "gemini-3.8-flash-lite-tts:generateContent" in str(request.url)
        # Credentials MUST be sent in header, NEVER in URL query string
        assert "SECRET-TTS-TEST-KEY-999" not in str(request.url)
        assert request.headers.get("x-goog-api-key") == "SECRET-TTS-TEST-KEY-999"
        body = json.loads(request.content.decode("utf-8"))
        captured_requests.append(body)
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "inlineData": {
                                        "mimeType": "audio/L16;codec=pcm;rate=24000",
                                        "data": pcm_b64,
                                    }
                                }
                            ]
                        }
                    }
                ]
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        # 1. First English synthetic demo call -> hits Gemini, wraps PCM into valid WAV, caches result
        res1 = synthesize_tts_audio(
            "Need is 6,353 L/day; modeled ECe_ss is 3.27 dS/m. Specialist review is required.",
            lang="en",
            settings=settings,
            source_kind="synthetic_demo",
            http_client=client,
        )
        assert res1["mode_used"] == "gemini_tts"
        assert res1["cached"] is False
        assert res1["mime_type"] == "audio/wav"
        assert res1["voice_name"] == "Sulafat"
        wav_bytes = base64.b64decode(res1["audio_base64"])
        assert wav_bytes[:4] == b"RIFF" and wav_bytes[8:12] == b"WAVE"
        assert len(captured_requests) == 1

        # Verify request payload uses AUDIO modality, Sulafat voice, minimal text-only transcript (ZERO inline prompt) & expanded abbreviations
        req_body = captured_requests[0]
        assert req_body["generationConfig"]["responseModalities"] == ["AUDIO"]
        assert req_body["generationConfig"]["speechConfig"]["voiceConfig"]["prebuiltVoiceConfig"]["voiceName"] == "Sulafat"
        assert "systemInstruction" not in req_body
        prompt_sent = req_body["contents"][0]["parts"][0]["text"]
        assert prompt_sent == res1["spoken_text"]
        for forbidden_meta in (
            "friendly, knowledgeable agricultural advisor",
            "warm, lively female voice",
            "avoid robotic narration",
            "read the following",
            "say the following",
        ):
            assert forbidden_meta not in prompt_sent.lower()
        assert "6,353 litres per day" in prompt_sent
        assert "3.27 deci-siemens per meter" in prompt_sent
        assert "Specialist review is required" in prompt_sent
        assert "ECe_ss" not in prompt_sent and "dS/m" not in prompt_sent

        # 2. Second identical synthetic demo call -> served from cache with ZERO additional API requests
        res2 = synthesize_tts_audio(
            "Need is 6,353 L/day; modeled ECe_ss is 3.27 dS/m. Specialist review is required.",
            lang="en",
            settings=settings,
            source_kind="synthetic_demo",
            http_client=client,
        )
        assert res2["mode_used"] == "gemini_tts"
        assert res2["cached"] is True
        assert res2["audio_base64"] == res1["audio_base64"]
        assert len(captured_requests) == 1

        # 3. Arabic synthetic demo call -> uses Arabic verbatim advisor prompt & expands Arabic abbreviations
        res_ar = synthesize_tts_audio(
            "الاحتياج اليومي 6,353 لتر/يوم وملوحة ECe 3.27 dS/m؛ يلزم تأكيد مهندس زراعي.",
            lang="ar",
            settings=settings,
            source_kind="synthetic_demo",
            http_client=client,
        )
        assert res_ar["mode_used"] == "gemini_tts"
        assert res_ar["cached"] is False
        assert len(captured_requests) == 2
        ar_prompt = captured_requests[1]["contents"][0]["parts"][0]["text"]
        # Minimal text-only transcript prevents Gemini TTS from reading any EN or AR meta-instructions aloud
        assert ar_prompt == res_ar["spoken_text"]
        assert "systemInstruction" not in captured_requests[1]
        assert "say the following" not in ar_prompt.lower()
        assert "warm, lively female" not in ar_prompt.lower()
        assert "اقرأ الملخص الزراعي" not in ar_prompt
        assert "6,353 لتر يومياً" in ar_prompt
        assert "ديسي سيمنز لكل متر" in ar_prompt
        assert "مهندس زراعي" in ar_prompt


def test_private_farm_privacy_consent_gate_and_no_shared_caching(tmp_path: Path) -> None:
    get_demo_audio_cache().clear()
    get_tts_rate_limiter(20).reset()
    settings = _make_settings(tmp_path)

    call_count = 0
    pcm_b64 = base64.b64encode(_fake_pcm_bytes()).decode("ascii")

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        return httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "audio/L16;rate=24000", "data": pcm_b64}}]}}]},
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        # 1. Private farm WITHOUT consent -> blocked before external API call, falls back locally
        blocked = synthesize_tts_audio(
            "Private farm Al Ain block 4 needs 9,120 L/day.",
            lang="en",
            settings=settings,
            source_kind="private_farm",
            external_tts_consent=False,
            http_client=client,
        )
        assert blocked["mode_used"] == "browser_fallback"
        assert blocked["fallback_reason"] == "private_farm_consent_required"
        assert blocked["audio_base64"] is None
        assert call_count == 0

        # 2. Private farm WITH explicit consent -> succeeds, and is NEVER stored in shared demo cache
        ok1 = synthesize_tts_audio(
            "Private farm Al Ain block 4 needs 9,120 L/day.",
            lang="en",
            settings=settings,
            source_kind="private_farm",
            external_tts_consent=True,
            http_client=client,
        )
        ok2 = synthesize_tts_audio(
            "Private farm Al Ain block 4 needs 9,120 L/day.",
            lang="en",
            settings=settings,
            source_kind="private_farm",
            external_tts_consent=True,
            http_client=client,
        )
        assert ok1["mode_used"] == "gemini_tts" and ok1["cached"] is False
        assert ok2["mode_used"] == "gemini_tts" and ok2["cached"] is False
        assert call_count == 2
        assert get_demo_audio_cache().size() == 0


def test_tts_rate_limiting_and_upstream_error_fallback_without_key_leak(tmp_path: Path) -> None:
    get_demo_audio_cache().clear()
    get_tts_rate_limiter(2).reset()
    settings = _make_settings(tmp_path, tts_rate_limit_rpm=2)

    # 1. Upstream HTTP 403 billing/permission error containing secret -> scrubbed & graceful browser fallback
    def err_403(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            403,
            json={"error": {"message": "Billing required for key SECRET-TTS-TEST-KEY-999 on TTS model."}},
        )

    with httpx.Client(transport=httpx.MockTransport(err_403)) as client:
        fb = synthesize_tts_audio(
            "Summary one.",
            lang="en",
            settings=settings,
            source_kind="synthetic_demo",
            client_key="client-err",
            http_client=client,
        )
        assert fb["mode_used"] == "browser_fallback"
        assert "HTTP 403" in (fb["fallback_reason"] or "")
        assert "SECRET-TTS-TEST-KEY-999" not in (fb["fallback_reason"] or "")
        assert "[REDACTED]" in (fb["fallback_reason"] or "")

    # 2. Rate limiting after 2 calls in 60s for same client_key
    def timeout_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out")

    with httpx.Client(transport=httpx.MockTransport(timeout_handler)) as client:
        fb2 = synthesize_tts_audio(
            "Summary two.",
            lang="en",
            settings=settings,
            source_kind="synthetic_demo",
            client_key="client-err",
            http_client=client,
        )
        assert fb2["mode_used"] == "browser_fallback"
        assert "timed out" in (fb2["fallback_reason"] or "").lower()

        with pytest.raises(TtsRateLimitExceeded):
            synthesize_tts_audio(
                "Summary three.",
                lang="en",
                settings=settings,
                source_kind="synthetic_demo",
                client_key="client-err",
                http_client=client,
            )


def test_tts_fastapi_endpoint_security_auth_and_no_store_headers(tmp_path: Path, monkeypatch) -> None:
    get_demo_audio_cache().clear()
    get_tts_rate_limiter(12).reset()
    monkeypatch.setenv("OASISGUARD_DATABASE_PATH", str(tmp_path / "api_tts.db"))
    monkeypatch.setenv("OASISGUARD_PUBLIC_DEMO_MODE", "true")
    monkeypatch.setenv("OASISGUARD_INTERNAL_API_TOKEN", "tts-internal-token")
    monkeypatch.setenv("OASISGUARD_SESSION_SECRET", "tts-hmac-secret")
    monkeypatch.setenv("OASISGUARD_TTS_ENABLED", "false")
    get_settings.cache_clear()
    try:
        app = create_app()
        client = TestClient(app)

        # Public read-only status succeeds and never leaks tokens
        st = client.get("/api/v1/tts/status")
        assert st.status_code == 200
        assert st.json()["enabled"] is False
        assert "no-store" in st.headers.get("cache-control", "").lower()

        # Unauthenticated POST rejected with 401
        unauth = client.post(
            "/api/v1/tts/synthesize",
            json={"text": "Hello palms", "lang": "en", "source_kind": "synthetic_demo"},
        )
        assert unauth.status_code == 401

        # Authenticated via signed HttpOnly public-demo cookie + CSRF token succeeds cleanly
        sess = client.post("/api/v1/session/demo")
        assert sess.status_code == 200
        csrf = sess.json()["csrf_token"]
        ok = client.post(
            "/api/v1/tts/synthesize",
            headers={"X-OasisGuard-CSRF-Token": csrf},
            json={"text": "Estimated water need is 6,353 L/day.", "lang": "en", "source_kind": "synthetic_demo"},
        )
        assert ok.status_code == 200
        assert "no-store" in ok.headers.get("cache-control", "").lower()
        data = ok.json()
        assert data["mode_used"] == "browser_fallback"
        assert data["fallback_category"] == "tts_disabled"
        assert data["fallback_reason"] == "tts_disabled_by_config"
        assert ok.headers.get("x-oasisguard-correlation-id") == data["correlation_id"]
        assert "6,353 litres per day" in data["spoken_text"]
    finally:
        get_settings.cache_clear()


def test_tts_structured_diagnostic_logging_and_zero_secret_or_private_text_leak(tmp_path: Path, caplog) -> None:
    import logging

    get_demo_audio_cache().clear()
    get_tts_rate_limiter(20).reset()
    secret = "SECRET-TTS-DIAG-KEY-888"
    private_marker = "PRIVATE_FARM_SECRET_TEXT_442"
    settings = _make_settings(tmp_path, gemini_api_key=secret)
    caplog.set_level(logging.INFO, logger="oasisguard.tts")

    # 1. Billing required (403)
    def billing_403(req: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"error": {"message": f"Paid billing required for key {secret}"}})

    caplog.clear()
    with httpx.Client(transport=httpx.MockTransport(billing_403)) as client:
        r_bill = synthesize_tts_audio(
            f"{private_marker}: Estimated water need is 6,353 L/day.",
            lang="en",
            settings=settings,
            source_kind="private_farm",
            external_tts_consent=True,
            http_client=client,
        )
    assert r_bill["fallback_category"] == "billing_required"
    assert r_bill["upstream_http_status"] == 403
    logs = [json.loads(r.getMessage()) for r in caplog.records if r.name == "oasisguard.tts"]
    assert len(logs) == 1
    assert logs[0]["fallback_category"] == "billing_required"
    assert logs[0]["http_status"] == 403
    assert logs[0]["correlation_id"] == r_bill["correlation_id"]
    raw_log = json.dumps(logs[0], ensure_ascii=False)
    assert secret not in raw_log and private_marker not in raw_log

    # 2. Model unavailable (404)
    def model_404(req: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"error": {"message": "Model not found"}})

    caplog.clear()
    with httpx.Client(transport=httpx.MockTransport(model_404)) as client:
        r_404 = synthesize_tts_audio(
            "Estimated water need is 6,353 L/day.",
            lang="en",
            settings=settings,
            source_kind="synthetic_demo",
            http_client=client,
        )
    assert r_404["fallback_category"] == "model_unavailable"
    assert r_404["upstream_http_status"] == 404


def test_tts_prebuilt_voices_charon_aoede_sulafat_preview_and_model_fallback(tmp_path: Path, monkeypatch) -> None:
    """Verify Charon, Aoede, and Sulafat voices in EN & AR, automatic 404 fallback between
    TTS models, strict voice allowlisting (422), and secured /api/v1/tts/preview endpoint."""
    from app.tts import synthesize_tts_preview

    get_demo_audio_cache().clear()
    get_tts_rate_limiter(30).reset()
    settings = _make_settings(
        tmp_path,
        gemini_tts_model="gemini-2.5-flash-preview-tts",
        gemini_tts_fallback_model="gemini-3.8-flash-lite-tts",
        gemini_tts_voice_en="Charon",
        gemini_tts_voice_ar="Charon",
        tts_rate_limit_rpm=30,
    )
    pcm_b64 = base64.b64encode(_fake_pcm_bytes()).decode("ascii")
    seen_voices: list[tuple[str, str]] = []

    def multi_voice_handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        vname = body["generationConfig"]["speechConfig"]["voiceConfig"]["prebuiltVoiceConfig"]["voiceName"]
        prompt = body["contents"][0]["parts"][0]["text"]
        seen_voices.append((vname, prompt))
        return httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "audio/L16;codec=pcm;rate=24000", "data": pcm_b64}}]}}]},
        )

    with httpx.Client(transport=httpx.MockTransport(multi_voice_handler)) as client:
        for voice in ("Charon", "Aoede", "Sulafat"):
            res_en = synthesize_tts_audio(
                "Estimated crop water need is 6,353 L/day. Modeled ECe_ss is 3.27 dS/m. Specialist review is required.",
                lang="en",
                settings=settings,
                source_kind="synthetic_demo",
                voice_name=voice,
                http_client=client,
            )
            assert res_en["mode_used"] == "gemini_tts"
            assert res_en["voice_name"] == voice
            assert res_en["mime_type"] == "audio/wav"
            assert base64.b64decode(res_en["audio_base64"])[:4] == b"RIFF"

            res_ar = synthesize_tts_preview(lang="ar", voice_name=voice, settings=settings, http_client=client)
            assert res_ar["mode_used"] == "gemini_tts"
            assert res_ar["voice_name"] == voice
            assert "6,353" in res_ar["spoken_text"]
            assert "تقديرات نموذجية" in res_ar["spoken_text"]

        # Preview cache hit on second identical Charon AR preview -> zero extra API calls
        before_calls = len(seen_voices)
        res_ar_cached = synthesize_tts_preview(lang="ar", voice_name="Charon", settings=settings, http_client=client)
        assert res_ar_cached["cached"] is True
        assert len(seen_voices) == before_calls

    assert [v for v, _ in seen_voices[:6]] == ["Charon", "Charon", "Aoede", "Aoede", "Sulafat", "Sulafat"]
    # Minimal text-only transcript for all prebuilt voices — zero inline style instructions that could be spoken aloud
    for _, sent_text in seen_voices[:6]:
        low = sent_text.lower()
        assert "speak like" not in low
        assert "say the following" not in low
        assert "warm, calm, clear" not in low
        assert "warm, lively female" not in low
        assert "avoid robotic" not in low
    assert "6,353 litres per day" in seen_voices[0][1]
    assert "3.27 deci-siemens per meter" in seen_voices[0][1]
    assert "Specialist review is required" in seen_voices[0][1]

    # Automatic 404 fallback from primary model -> fallback model
    get_demo_audio_cache().clear()
    tried_urls: list[str] = []

    def fallback_404_handler(request: httpx.Request) -> httpx.Response:
        tried_urls.append(str(request.url))
        if "gemini-2.5-flash-preview-tts" in str(request.url):
            return httpx.Response(404, json={"error": {"message": "Preview TTS model not found"}})
        return httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "audio/L16;codec=pcm;rate=24000", "data": pcm_b64}}]}}]},
        )

    with httpx.Client(transport=httpx.MockTransport(fallback_404_handler)) as client:
        fb_ok = synthesize_tts_audio(
            "Crop water need is 6,353 L/day.",
            lang="en",
            settings=settings,
            source_kind="synthetic_demo",
            voice_name="Charon",
            http_client=client,
        )
    assert fb_ok["mode_used"] == "gemini_tts"
    assert fb_ok["model"] == "gemini-3.8-flash-lite-tts"
    assert len(tried_urls) == 2

    # FastAPI /api/v1/tts/preview auth + strict voice allowlist (422 on unknown voice)
    monkeypatch.setenv("OASISGUARD_DATABASE_PATH", str(tmp_path / "preview_api.db"))
    monkeypatch.setenv("OASISGUARD_PUBLIC_DEMO_MODE", "true")
    monkeypatch.setenv("OASISGUARD_INTERNAL_API_TOKEN", "preview-s2s")
    monkeypatch.setenv("OASISGUARD_SESSION_SECRET", "preview-hmac")
    monkeypatch.setenv("OASISGUARD_TTS_ENABLED", "false")
    get_settings.cache_clear()
    try:
        api_client = TestClient(create_app())
        assert api_client.post("/api/v1/tts/preview", json={"lang": "en", "voice_name": "Charon"}).status_code == 401
        csrf = api_client.post("/api/v1/session/demo").json()["csrf_token"]
        bad = api_client.post(
            "/api/v1/tts/preview",
            headers={"X-OasisGuard-CSRF-Token": csrf},
            json={"lang": "en", "voice_name": "UnknownVoice"},
        )
        assert bad.status_code == 422
        good = api_client.post(
            "/api/v1/tts/preview",
            headers={"X-OasisGuard-CSRF-Token": csrf},
            json={"lang": "ar", "voice_name": "Charon"},
        )
        assert good.status_code == 200
        assert good.json()["voice_name"] == "Charon"
        assert "no-store" in good.headers.get("cache-control", "").lower()
    finally:
        get_settings.cache_clear()


def test_tts_bounded_retries_respect_quotas_and_isolate_dynamic_answers(tmp_path: Path) -> None:
    """Verify bounded retry on transient timeout/503/short-429, NO retry on exhausted quota 429,
    accurate audio_origin reporting, and strict isolation of dynamic answers from demo preview cache."""
    from app.tts import synthesize_tts_preview

    get_demo_audio_cache().clear()
    get_tts_rate_limiter(50).reset()
    settings = _make_settings(
        tmp_path,
        gemini_tts_model="gemini-2.5-flash-preview-tts",
        gemini_tts_voice_en="Aoede",
        gemini_tts_voice_ar="Charon",
        tts_max_retries=1,
        tts_retry_max_wait_seconds=0.1,
        tts_rate_limit_rpm=50,
    )
    pcm_b64 = base64.b64encode(_fake_pcm_bytes()).decode("ascii")
    ok_payload = {
        "candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "audio/L16;codec=pcm;rate=24000", "data": pcm_b64}}]}}]
    }

    # 1. Transient ReadTimeout on attempt 1 -> retries once and succeeds on attempt 2 (Aoede EN)
    t_calls = 0

    def timeout_then_ok(req: httpx.Request) -> httpx.Response:
        nonlocal t_calls
        t_calls += 1
        if t_calls == 1:
            raise httpx.ReadTimeout("transient read timeout")
        return httpx.Response(200, json=ok_payload)

    with httpx.Client(transport=httpx.MockTransport(timeout_then_ok)) as client:
        r_to = synthesize_tts_audio(
            "Dynamic answer: crop-only demand is 6,353 L/day and is not a safe standalone schedule.",
            lang="en",
            settings=settings,
            voice_name="Aoede",
            source_kind="synthetic_demo",
            content_kind="dynamic_answer",
            http_client=client,
        )
    assert r_to["mode_used"] == "gemini_tts"
    assert r_to["audio_origin"] == "live_cloud_tts"
    assert r_to["content_kind"] == "dynamic_answer"
    assert r_to["attempts"] == 2
    assert r_to["cached"] is False
    # Dynamic answer MUST NEVER populate the shared demo audio cache
    assert get_demo_audio_cache().size() == 0

    # 2. HTTP 429 WITHOUT short retry-after -> strictly respects provider quota (no retry loop on primary;
    #    with fallback_model=None stays at attempts == 1)
    q_calls = 0

    def quota_long_429(req: httpx.Request) -> httpx.Response:
        nonlocal q_calls
        q_calls += 1
        return httpx.Response(
            429,
            headers={"Retry-After": "45"},
            json={"error": {"message": "Quota exceeded. Please retry in 45s."}},
        )

    no_fb_settings = _make_settings(
        tmp_path,
        gemini_tts_model="gemini-3.8-flash-lite-tts",
        gemini_tts_fallback_model=None,
        tts_max_retries=1,
        tts_retry_max_wait_seconds=0.1,
        tts_rate_limit_rpm=50,
    )
    with httpx.Client(transport=httpx.MockTransport(quota_long_429)) as client:
        r_q = synthesize_tts_audio(
            "Dynamic Arabic answer about salinity.",
            lang="ar",
            settings=no_fb_settings,
            voice_name="Charon",
            source_kind="synthetic_demo",
            content_kind="dynamic_answer",
            http_client=client,
        )
    assert q_calls == 1
    assert r_q["mode_used"] == "browser_fallback"
    assert r_q["audio_origin"] == "device_browser_tts"
    assert r_q["fallback_category"] == "quota_exceeded"
    assert r_q["attempts"] == 1
    assert r_q["retry_after_seconds"] == 45.0

    # 3. HTTP 429 WITH short Retry-After <= bound -> retries once and succeeds
    short_calls = 0

    def quota_short_429(req: httpx.Request) -> httpx.Response:
        nonlocal short_calls
        short_calls += 1
        if short_calls == 1:
            return httpx.Response(429, headers={"Retry-After": "0.02"}, json={"error": {"message": "Rate limit"}})
        return httpx.Response(200, json=ok_payload)

    with httpx.Client(transport=httpx.MockTransport(quota_short_429)) as client:
        r_s = synthesize_tts_audio(
            "Dynamic answer after brief retry.",
            lang="en",
            settings=settings,
            voice_name="Sulafat",
            source_kind="synthetic_demo",
            content_kind="dynamic_answer",
            http_client=client,
        )
    assert short_calls == 2
    assert r_s["mode_used"] == "gemini_tts"
    assert r_s["attempts"] == 2
    assert r_s["audio_origin"] == "live_cloud_tts"

    # 4. Preview clip caches under voice_preview and NEVER gets served for a dynamic_answer with identical text
    p_calls = 0

    def always_ok(req: httpx.Request) -> httpx.Response:
        nonlocal p_calls
        p_calls += 1
        return httpx.Response(200, json=ok_payload)

    with httpx.Client(transport=httpx.MockTransport(always_ok)) as client:
        p1 = synthesize_tts_preview(lang="ar", voice_name="Charon", settings=settings, http_client=client)
        p2 = synthesize_tts_preview(lang="ar", voice_name="Charon", settings=settings, http_client=client)
        dyn = synthesize_tts_audio(
            p1["spoken_text"],
            lang="ar",
            settings=settings,
            voice_name="Charon",
            source_kind="synthetic_demo",
            content_kind="dynamic_answer",
            http_client=client,
        )
    assert p1["audio_origin"] == "live_cloud_tts" and p1["cached"] is False
    assert p2["audio_origin"] == "cached_demo_audio" and p2["cached"] is True
    assert dyn["audio_origin"] == "live_cloud_tts" and dyn["cached"] is False
    assert p_calls == 2  # 1 for p1 + 1 fresh live call for dyn (p2 hit cache)


def test_tts_no_prompt_bleed_across_all_surfaces_and_cache_invalidation(tmp_path: Path) -> None:
    """Critical regression test:
    1. Dedicated Gemini TTS models receive minimal text-only transcript in contents (zero inline instructions).
    2. Models supporting separated systemInstruction place style guidance ONLY in top-level systemInstruction,
       never concatenated into contents[0].parts[0].text.
    3. Covers EN & AR across Home briefings (demo_summary), Assistant replies (dynamic_answer), and voice previews.
    4. Legacy unversioned v1 cache entries are invalidated by TTS_CACHE_SCHEMA_VERSION.
    """
    import hashlib
    from app.tts import (
        TTS_CACHE_SCHEMA_VERSION,
        build_tts_request_body,
        model_supports_separated_system_instruction,
        synthesize_tts_preview,
    )

    get_demo_audio_cache().clear()
    get_tts_rate_limiter(40).reset()

    # 1. Model capability & request body separation check
    for tts_model in ("gemini-3.8-flash-lite-tts", "gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"):
        assert model_supports_separated_system_instruction(tts_model) is False
        body = build_tts_request_body("Daily need is 6,353 litres per day.", voice_name="Charon", model=tts_model, lang="en")
        assert body["contents"][0]["parts"][0]["text"] == "Daily need is 6,353 litres per day."
        assert "systemInstruction" not in body
        assert body["generationConfig"]["speechConfig"]["voiceConfig"]["prebuiltVoiceConfig"]["voiceName"] == "Charon"

    # Non-TTS conversational/multimodal model gets separated top-level systemInstruction (NEVER in contents)
    assert model_supports_separated_system_instruction("gemini-2.5-flash") is True
    sep_body = build_tts_request_body("Daily need is 6,353 litres per day.", voice_name="Charon", model="gemini-2.5-flash", lang="en")
    assert sep_body["contents"][0]["parts"][0]["text"] == "Daily need is 6,353 litres per day."
    assert "systemInstruction" in sep_body
    assert "verbatim" in sep_body["systemInstruction"]["parts"][0]["text"].lower()

    # 2. End-to-end check across EN & AR, Home briefings, Assistant replies, and voice previews
    settings = _make_settings(tmp_path, gemini_tts_model="gemini-3.8-flash-lite-tts", tts_rate_limit_rpm=40)
    pcm_b64 = base64.b64encode(_fake_pcm_bytes()).decode("ascii")
    ok_payload = {"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "audio/L16;rate=24000", "data": pcm_b64}}]}}]}
    captured: list[dict] = []

    def handler(req: httpx.Request) -> httpx.Response:
        captured.append(json.loads(req.content.decode("utf-8")))
        return httpx.Response(200, json=ok_payload)

    forbidden_phrases = (
        "speak like",
        "say the following",
        "read the following",
        "avoid robotic",
        "agricultural advisor voice",
        "natural conversation",
        "without altering any numbers",
        "اقرأ الملخص",
    )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        # Home briefing (EN + AR)
        home_en = synthesize_tts_audio(
            "Estimated crop water need is 6,353 L/day for 50 palms. Specialist review is required before reducing irrigation.",
            lang="en",
            settings=settings,
            voice_name="Charon",
            source_kind="synthetic_demo",
            content_kind="demo_summary",
            http_client=client,
        )
        home_ar = synthesize_tts_audio(
            "الاحتياج اليومي المقدر 6,353 لتر/يوم لخمسين نخلة. يلزم تأكيد مهندس زراعي قبل خفض الري.",
            lang="ar",
            settings=settings,
            voice_name="Charon",
            source_kind="synthetic_demo",
            content_kind="demo_summary",
            http_client=client,
        )
        # Assistant reply (EN + AR)
        asst_en = synthesize_tts_audio(
            "Modeled soil salinity is 3.27 dS/m, which is modeled screening only, not confirmed field safety.",
            lang="en",
            settings=settings,
            voice_name="Aoede",
            source_kind="synthetic_demo",
            content_kind="dynamic_answer",
            http_client=client,
        )
        asst_ar = synthesize_tts_audio(
            "ملوحة التربة النموذجية 3.27 dS/m، وهو تقدير نموذجي وليس سلامة ميدانية مؤكدة.",
            lang="ar",
            settings=settings,
            voice_name="Sulafat",
            source_kind="synthetic_demo",
            content_kind="dynamic_answer",
            http_client=client,
        )
        # Voice previews (EN + AR)
        prev_en = synthesize_tts_preview(lang="en", voice_name="Charon", settings=settings, http_client=client)
        prev_ar = synthesize_tts_preview(lang="ar", voice_name="Charon", settings=settings, http_client=client)

    assert len(captured) == 6
    outputs = [home_en, home_ar, asst_en, asst_ar, prev_en, prev_ar]
    for req_body, out in zip(captured, outputs):
        assert "systemInstruction" not in req_body
        sent = req_body["contents"][0]["parts"][0]["text"]
        assert sent == out["spoken_text"]
        low = sent.lower()
        for phrase in forbidden_phrases:
            assert phrase not in low, f"Prompt instruction '{phrase}' leaked into TTS transcript: {sent}"

    # 3. Cache invalidation: legacy v1 unversioned cache key MUST NOT be served
    get_demo_audio_cache().clear()
    legacy_text = home_en["spoken_text"]
    legacy_v1_key = hashlib.sha256(
        f"demo_summary|gemini-3.8-flash-lite-tts|Charon|en|{legacy_text}".encode("utf-8")
    ).hexdigest()
    get_demo_audio_cache().put(
        legacy_v1_key,
        {"mime_type": "audio/wav", "audio_base64": "STALE_LEGACY_PROMPT_BLEED_AUDIO", "model": "gemini-3.8-flash-lite-tts"},
    )
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        fresh = synthesize_tts_audio(
            "Estimated crop water need is 6,353 L/day for 50 palms. Specialist review is required before reducing irrigation.",
            lang="en",
            settings=settings,
            voice_name="Charon",
            source_kind="synthetic_demo",
            content_kind="demo_summary",
            http_client=client,
        )
    assert fresh["cached"] is False
    assert fresh["audio_base64"] != "STALE_LEGACY_PROMPT_BLEED_AUDIO"
    assert tts_status_payload(settings)["cache_schema_version"] == TTS_CACHE_SCHEMA_VERSION


def test_tts_synthesize_preserves_in_preposition_and_expands_math_in_en_ar():
    """Verify full synthesize_tts_audio pipeline never expands ordinary 'In' while
    preserving mathematical 'In' expansion in both English and Arabic.
    """
    settings = Settings(
        tts_enabled=True,
        gemini_api_key="test-key-in-fix",
        gemini_tts_model="gemini-3.8-flash-lite-tts",
        gemini_tts_fallback_model="gemini-3.1-flash-tts-preview",
        tts_rate_limit_rpm=30,
    )
    pcm_b64 = base64.b64encode(_fake_pcm_bytes()).decode("ascii")
    ok_payload = {"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "audio/L16;rate=24000", "data": pcm_b64}}]}}]}
    captured_texts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        captured_texts.append(body["contents"][0]["parts"][0]["text"])
        return httpx.Response(200, json=ok_payload)

    get_demo_audio_cache().clear()
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        res_en = synthesize_tts_audio(
            "In Al Dhafra, modeled irrigation uses Ig = In / Ea. In this scenario, verify with a specialist.",
            lang="en",
            settings=settings,
            voice_name="Charon",
            source_kind="synthetic_demo",
            content_kind="dynamic_answer",
            http_client=client,
        )
        res_ar = synthesize_tts_audio(
            "في عرض In Al Dhafra التجريبي تُحسب المعادلة Ig = In / Ea مع مراجعة المختص.",
            lang="ar",
            settings=settings,
            voice_name="Charon",
            source_kind="synthetic_demo",
            content_kind="dynamic_answer",
            http_client=client,
        )

    assert res_en["mode_used"] == "gemini_tts"
    assert res_en["spoken_text"].startswith("In Al Dhafra,")
    assert "In this scenario" in res_en["spoken_text"]
    assert "gross irrigation depth = net irrigation requirement / application efficiency" in res_en["spoken_text"]
    assert captured_texts[0] == res_en["spoken_text"]

    assert res_ar["mode_used"] == "gemini_tts"
    assert "In Al Dhafra" in res_ar["spoken_text"]
    assert "إجمالي عمق الري = صافي احتياج الري / كفاءة تطبيق الري" in res_ar["spoken_text"]
    assert captured_texts[1] == res_ar["spoken_text"]


