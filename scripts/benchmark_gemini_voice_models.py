#!/usr/bin/env python3
"""Safe, zero-secret-leak Gemini Live & Transcribe model discovery and benchmark script.

Discovers every model available to the configured Gemini API key via GET /v1beta/models,
benchmarks Live voice candidates (Gemini 4 Live, Gemini 3.8 Live, Gemini 3 Flash Live,
plus discovered native-audio / TTS models) over supported endpoints (BidiGenerateContent
WebSocket and generateContent REST), and evaluates Gemini Transcribe Live 1 for bilingual
English and Arabic microphone input.

Security & Integrity:
- Reads credentials strictly from environment variables or local gitignored .env files.
- NEVER prints, logs, or writes API keys to stdout, stderr, or JSON reports.
- Does NOT enable paid billing or modify the deterministic scientific engine.
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
from pathlib import Path
import re
import struct
import sys
import time
from typing import Any

import httpx
import websockets

REPO_ROOT = Path(__file__).resolve().parents[1]
BASE_REST = "https://generativelanguage.googleapis.com"
BASE_WS = (
    "wss://generativelanguage.googleapis.com/ws/"
    "google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent"
)

EN_SCIENTIFIC_TEXT = (
    "Estimated crop-only water need for Demo Farm is 6,353 litres per day, or 127 litres per palm, "
    "compared with current irrigation of 8,000 litres per day. Modeled soil salinity is 3.27 "
    "deci-siemens per meter, which is low modeled risk and not confirmed field safety. "
    "Crop-only demand excludes salt-leaching water and is not a safe standalone schedule; "
    "specialist review is required before reducing irrigation."
)

AR_SCIENTIFIC_TEXT = (
    "الاحتياج اليومي المقدر للمحصول فقط هو 6,353 لتر يومياً، أي 127 لتر لكل نخلة، مقارنة بالري الحالي "
    "البالغ 8,000 لتر يومياً. ملوحة التربة النموذجية 3.27 ديسي سيمنز لكل متر، وهو تقدير نموذجي وليس "
    "سلامة ميدانية مؤكدة. هذا الرقم يستثني مياه غسل الأملاح ولا يُعد جدول ري آمناً وحده؛ ويلزم تأكيد "
    "مهندس زراعي قبل خفض الري."
)

REQUIRED_EN_TOKENS = ("6,353", "6353", "127", "8,000", "8000", "3.27")
REQUIRED_AR_TOKENS = ("6,353", "6353", "٦٣٥٣", "127", "١٢٧", "8,000", "8000", "٨٠٠٠", "3.27", "٣.٢٧")


def _load_api_key() -> tuple[str | None, str]:
    """Load Gemini API key from env or gitignored .env without ever exposing its value."""
    for env_name in ("OASISGUARD_GEMINI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY"):
        val = (os.environ.get(env_name) or "").strip()
        if val:
            return val, f"env:{env_name}"
    for rel in (".env", "backend/.env"):
        p = REPO_ROOT / rel
        if not p.exists():
            continue
        for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k in ("OASISGUARD_GEMINI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY") and len(v) > 10:
                return v, f"file:{rel}:{k}"
    return None, "missing"


def _scrub(text: Any, secret: str) -> str:
    s = str(text or "")
    if secret:
        s = s.replace(secret, "[REDACTED]")
    s = re.sub(r"AIza[0-9A-Za-z_\-]{20,}", "[REDACTED]", s)
    return s[:300]


def _classify_error(status: int | None, msg: str) -> str:
    low = (msg or "").lower()
    if status == 429 or "quota" in low or "resource_exhausted" in low or "rate limit" in low:
        return "quota_exceeded"
    if "billing" in low or "paid" in low or "payment" in low:
        return "billing_required"
    if status == 404 or "not found" in low or "not supported" in low or "does not exist" in low:
        return "model_unavailable"
    if status in (401, 403) or "api key" in low or "permission" in low or "unauthenticated" in low:
        return "authentication_error"
    if "timeout" in low or "timed out" in low:
        return "timeout"
    return "provider_error"


def discover_models(api_key: str) -> list[dict[str, Any]]:
    """Call GET /v1beta/models across all pages to list every model exposed to this API key."""
    models: list[dict[str, Any]] = []
    headers = {"x-goog-api-key": api_key}
    next_token: str | None = None
    with httpx.Client(timeout=20.0) as client:
        for _ in range(10):
            params: dict[str, Any] = {"pageSize": 1000}
            if next_token:
                params["pageToken"] = next_token
            r = client.get(f"{BASE_REST}/v1beta/models", headers=headers, params=params)
            r.raise_for_status()
            payload = r.json()
            for m in payload.get("models") or []:
                raw_name = str(m.get("name") or "")
                short_id = raw_name.removeprefix("models/")
                models.append(
                    {
                        "id": short_id,
                        "display_name": m.get("displayName"),
                        "methods": list(m.get("supportedGenerationMethods") or []),
                        "input_token_limit": m.get("inputTokenLimit"),
                        "output_token_limit": m.get("outputTokenLimit"),
                    }
                )
            next_token = payload.get("nextPageToken")
            if not next_token:
                break
    return models


def _check_scientific_preservation(transcript: str, lang: str) -> dict[str, Any]:
    txt = (transcript or "").strip()
    if not txt:
        return {"transcript_present": False, "numbers_preserved": None, "warning_preserved": None}
    low = txt.lower()
    if lang == "ar":
        has_crop = any(t in txt for t in ("6,353", "6353", "٦٣٥٣", "٦٬٣٥٣", "ستة آلاف"))
        has_palm = any(t in txt for t in ("127", "١٢٧"))
        has_base = any(t in txt for t in ("8,000", "8000", "٨٠٠٠", "٨٬٠٠٠", "ثمانية آلاف"))
        has_ece = any(t in txt for t in ("3.27", "٣.٢٧", "٣٫٢٧"))
        has_warn = any(w in txt for w in ("مهندس", "مختص", "نموذجي", "غسل"))
    else:
        has_crop = ("6,353" in txt) or ("6353" in txt) or ("six thousand" in low)
        has_palm = "127" in txt
        has_base = ("8,000" in txt) or ("8000" in txt) or ("eight thousand" in low)
        has_ece = "3.27" in txt
        has_warn = any(w in low for w in ("specialist", "not confirmed", "not a safe", "leaching"))
    return {
        "transcript_present": True,
        "transcript_preview": txt[:240],
        "has_6353": has_crop,
        "has_127": has_palm,
        "has_8000": has_base,
        "has_327": has_ece,
        "warning_preserved": has_warn,
        "numbers_score": sum(int(x) for x in (has_crop, has_palm, has_base, has_ece)),
    }


def _downsample_24k_to_16k_pcm(pcm24: bytes) -> bytes:
    """Simple linear-interpolation downsampler from 24 kHz 16-bit mono PCM to 16 kHz 16-bit mono PCM."""
    if len(pcm24) < 6:
        return pcm24
    n24 = len(pcm24) // 2
    samples = struct.unpack(f"<{n24}h", pcm24[: n24 * 2])
    n16 = (n24 * 2) // 3
    out: list[int] = []
    for i in range(n16):
        pos = i * 1.5
        idx = int(pos)
        frac = pos - idx
        s0 = samples[idx]
        s1 = samples[min(idx + 1, n24 - 1)]
        out.append(max(-32768, min(32767, int(round(s0 + frac * (s1 - s0))))))
    return struct.pack(f"<{len(out)}h", *out)


def benchmark_rest_tts(
    model_id: str,
    api_key: str,
    lang: str,
    voice_name: str = "Charon",
    timeout_s: float = 30.0,
) -> tuple[dict[str, Any], bytes]:
    """Benchmark a generateContent REST audio/TTS model."""
    text = AR_SCIENTIFIC_TEXT if lang == "ar" else EN_SCIENTIFIC_TEXT
    instruction = (
        f"اقرأ الملخص الزراعي التالي بدقة وصوت هادئ وواضح دون تغيير أي أرقام أو تحذيرات:\n\n{text}"
        if lang == "ar"
        else f"Read the following agricultural advisory summary aloud clearly without altering any numbers, units, or safety warnings:\n\n{text}"
    )
    url = f"{BASE_REST}/v1beta/models/{model_id}:generateContent"
    body = {
        "contents": [{"role": "user", "parts": [{"text": instruction}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice_name}}},
        },
    }
    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
    t0 = time.perf_counter()
    try:
        with httpx.Client(timeout=timeout_s) as client:
            r = client.post(url, json=body, headers=headers)
            dt_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            if r.status_code != 200:
                err_msg = ""
                try:
                    err_msg = (r.json().get("error") or {}).get("message", "")
                except Exception:
                    err_msg = r.text
                return (
                    {
                        "model": model_id,
                        "endpoint": "REST:generateContent",
                        "lang": lang,
                        "voice": voice_name,
                        "ok": False,
                        "http_status": r.status_code,
                        "total_ms": dt_ms,
                        "error_category": _classify_error(r.status_code, err_msg),
                        "error_detail": _scrub(err_msg, api_key),
                    },
                    b"",
                )
            data = r.json()
            pcm = b""
            mime = ""
            for part in ((data.get("candidates") or [{}])[0].get("content") or {}).get("parts") or []:
                inline = part.get("inlineData") or part.get("inline_data")
                if isinstance(inline, dict) and inline.get("data"):
                    pcm = base64.b64decode(inline["data"])
                    mime = str(inline.get("mimeType") or inline.get("mime_type") or "")
                    break
            dur_s = round(len(pcm) / (24000 * 2), 2) if pcm else 0.0
            return (
                {
                    "model": model_id,
                    "endpoint": "REST:generateContent",
                    "lang": lang,
                    "voice": voice_name,
                    "ok": len(pcm) > 0,
                    "http_status": 200,
                    "ttfa_ms": dt_ms,
                    "total_ms": dt_ms,
                    "audio_bytes": len(pcm),
                    "audio_dur_s": dur_s,
                    "mime_type": mime,
                    "error_category": None if pcm else "empty_audio",
                },
                pcm,
            )
    except Exception as exc:
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        return (
            {
                "model": model_id,
                "endpoint": "REST:generateContent",
                "lang": lang,
                "voice": voice_name,
                "ok": False,
                "http_status": None,
                "total_ms": dt_ms,
                "error_category": _classify_error(None, str(exc)),
                "error_detail": _scrub(exc, api_key),
            },
            b"",
        )


async def benchmark_live_ws_voice(
    model_id: str,
    api_key: str,
    lang: str,
    voice_name: str = "Charon",
    timeout_s: float = 25.0,
) -> tuple[dict[str, Any], bytes]:
    """Benchmark a Gemini Live BidiGenerateContent WebSocket audio-output candidate."""
    text = AR_SCIENTIFIC_TEXT if lang == "ar" else EN_SCIENTIFIC_TEXT
    sys_inst = (
        "أنت مستشار زراعي في أويسس جارد. اقرأ النص التالي بصوت طبيعي هادئ وواضح حرفياً دون تغيير أي رقم أو وحدة أو تحذير."
        if lang == "ar"
        else "You are an OasisGuard agricultural advisor. Read the user's agricultural summary aloud verbatim in a warm, calm voice without adding, omitting, or altering any numbers, units, or safety warnings."
    )
    setup_msg = {
        "setup": {
            "model": f"models/{model_id}",
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {
                    "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice_name}}
                },
            },
            "systemInstruction": {"parts": [{"text": sys_inst}]},
            "outputAudioTranscription": {},
        }
    }
    client_turn = {
        "clientContent": {
            "turns": [{"role": "user", "parts": [{"text": text}]}],
            "turnComplete": True,
        }
    }

    t0 = time.perf_counter()
    ttfa_ms: float | None = None
    audio_chunks: list[bytes] = []
    transcript_chunks: list[str] = []
    mime_seen = ""
    try:
        async with websockets.connect(
            BASE_WS,
            additional_headers={"x-goog-api-key": api_key},
            open_timeout=12.0,
            close_timeout=5.0,
            max_size=16 * 1024 * 1024,
        ) as ws:
            await ws.send(json.dumps(setup_msg))
            raw_setup = await asyncio.wait_for(ws.recv(), timeout=12.0)
            setup_resp = json.loads(raw_setup)
            if "setupComplete" not in setup_resp:
                return (
                    {
                        "model": model_id,
                        "endpoint": "WS:BidiGenerateContent",
                        "lang": lang,
                        "voice": voice_name,
                        "ok": False,
                        "total_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                        "error_category": "setup_rejected",
                        "error_detail": _scrub(setup_resp, api_key),
                    },
                    b"",
                )
            t_send = time.perf_counter()
            await ws.send(json.dumps(client_turn))
            while True:
                remaining = timeout_s - (time.perf_counter() - t_send)
                if remaining <= 0:
                    raise TimeoutError("Timed out waiting for Live turnComplete")
                raw = await asyncio.wait_for(ws.recv(), timeout=remaining)
                msg = json.loads(raw)
                sc = msg.get("serverContent") or {}
                out_tr = sc.get("outputTranscription") or {}
                if out_tr.get("text"):
                    transcript_chunks.append(str(out_tr["text"]))
                mt = sc.get("modelTurn") or {}
                for part in mt.get("parts") or []:
                    inline = part.get("inlineData") or part.get("inline_data")
                    if isinstance(inline, dict) and inline.get("data"):
                        if ttfa_ms is None:
                            ttfa_ms = round((time.perf_counter() - t_send) * 1000.0, 1)
                        audio_chunks.append(base64.b64decode(inline["data"]))
                        if not mime_seen:
                            mime_seen = str(inline.get("mimeType") or inline.get("mime_type") or "")
                if sc.get("turnComplete"):
                    break
        total_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        pcm = b"".join(audio_chunks)
        dur_s = round(len(pcm) / (24000 * 2), 2) if pcm else 0.0
        transcript = "".join(transcript_chunks).strip()
        return (
            {
                "model": model_id,
                "endpoint": "WS:BidiGenerateContent",
                "lang": lang,
                "voice": voice_name,
                "ok": len(pcm) > 0,
                "ttfa_ms": ttfa_ms,
                "total_ms": total_ms,
                "audio_bytes": len(pcm),
                "audio_dur_s": dur_s,
                "mime_type": mime_seen,
                "scientific_check": _check_scientific_preservation(transcript, lang),
                "error_category": None if pcm else "empty_audio",
            },
            pcm,
        )
    except Exception as exc:
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        return (
            {
                "model": model_id,
                "endpoint": "WS:BidiGenerateContent",
                "lang": lang,
                "voice": voice_name,
                "ok": False,
                "ttfa_ms": ttfa_ms,
                "total_ms": dt_ms,
                "audio_bytes": sum(len(c) for c in audio_chunks),
                "error_category": _classify_error(None, str(exc)),
                "error_detail": _scrub(exc, api_key),
            },
            b"",
        )


async def benchmark_transcribe_live(
    model_id: str,
    api_key: str,
    lang: str,
    pcm16_audio: bytes,
    timeout_s: float = 20.0,
) -> dict[str, Any]:
    """Evaluate Gemini Transcribe Live 1 (streaming audio-to-text over BidiGenerateContent)."""
    if not pcm16_audio:
        return {
            "model": model_id,
            "endpoint": "WS:BidiGenerateContent",
            "lang": lang,
            "ok": False,
            "error_category": "no_sample_audio",
        }
    setup_msg = {
        "setup": {
            "model": f"models/{model_id}",
            "generationConfig": {"responseModalities": ["TEXT"]},
            "inputAudioTranscription": {},
        }
    }
    t0 = time.perf_counter()
    first_tok_ms: float | None = None
    transcripts: list[str] = []
    try:
        async with websockets.connect(
            BASE_WS,
            additional_headers={"x-goog-api-key": api_key},
            open_timeout=12.0,
            close_timeout=5.0,
            max_size=16 * 1024 * 1024,
        ) as ws:
            await ws.send(json.dumps(setup_msg))
            setup_resp = json.loads(await asyncio.wait_for(ws.recv(), timeout=12.0))
            if "setupComplete" not in setup_resp:
                return {
                    "model": model_id,
                    "endpoint": "WS:BidiGenerateContent",
                    "lang": lang,
                    "ok": False,
                    "total_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                    "error_category": "setup_rejected",
                    "error_detail": _scrub(setup_resp, api_key),
                }
            # Stream up to 8 seconds of 16 kHz PCM in 200 ms chunks (6,400 bytes)
            clip = pcm16_audio[: 16000 * 2 * 8]
            t_stream = time.perf_counter()
            chunk_sz = 6400
            for off in range(0, len(clip), chunk_sz):
                chunk = clip[off : off + chunk_sz]
                await ws.send(
                    json.dumps(
                        {
                            "realtimeInput": {
                                "audio": {
                                    "data": base64.b64encode(chunk).decode("ascii"),
                                    "mimeType": "audio/pcm;rate=16000",
                                }
                            }
                        }
                    )
                )
                await asyncio.sleep(0.02)
            await ws.send(json.dumps({"realtimeInput": {"audioStreamEnd": True}}))

            while True:
                remaining = timeout_s - (time.perf_counter() - t_stream)
                if remaining <= 0:
                    break
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=min(remaining, 4.0))
                except asyncio.TimeoutError:
                    break
                msg = json.loads(raw)
                sc = msg.get("serverContent") or {}
                in_tr = sc.get("inputTranscription") or {}
                if in_tr.get("text"):
                    if first_tok_ms is None:
                        first_tok_ms = round((time.perf_counter() - t_stream) * 1000.0, 1)
                    transcripts.append(str(in_tr["text"]))
                mt = sc.get("modelTurn") or {}
                for part in mt.get("parts") or []:
                    if part.get("text"):
                        if first_tok_ms is None:
                            first_tok_ms = round((time.perf_counter() - t_stream) * 1000.0, 1)
                        transcripts.append(str(part["text"]))
                if sc.get("turnComplete"):
                    break
        total_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        joined = " ".join(t.strip() for t in transcripts if t.strip()).strip()
        return {
            "model": model_id,
            "endpoint": "WS:BidiGenerateContent",
            "lang": lang,
            "ok": bool(joined),
            "first_token_ms": first_tok_ms,
            "total_ms": total_ms,
            "scientific_check": _check_scientific_preservation(joined, lang),
            "error_category": None if joined else "empty_transcript",
        }
    except Exception as exc:
        return {
            "model": model_id,
            "endpoint": "WS:BidiGenerateContent",
            "lang": lang,
            "ok": False,
            "total_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "error_category": _classify_error(None, str(exc)),
            "error_detail": _scrub(exc, api_key),
        }


async def main() -> int:
    api_key, key_source = _load_api_key()
    if not api_key:
        print(
            "ERROR: No Gemini API key found in environment (OASISGUARD_GEMINI_API_KEY / GEMINI_API_KEY / GOOGLE_API_KEY) "
            "or local gitignored .env file. Set the key locally and re-run.",
            file=sys.stderr,
        )
        return 2

    print(f"Loaded Gemini API key safely from {key_source} (value never printed).")
    all_models = discover_models(api_key)
    print(f"Discovered {len(all_models)} total models via GET /v1beta/models.")

    audio_relevant = [
        m
        for m in all_models
        if any(
            kw in m["id"].lower()
            for kw in ("live", "tts", "audio", "transcribe", "speech", "3.8", "gemini-4", "gemini-3")
        )
        or "bidiGenerateContent" in m["methods"]
    ]
    print(f"\n--- Relevant Audio / Live / TTS / Transcribe Models ({len(audio_relevant)}) ---")
    for m in audio_relevant:
        print(f"  - {m['id']} | methods={m['methods']} | display={m.get('display_name')}")

    discovered_ids = {m["id"]: m for m in all_models}

    # Build verified Live voice candidates (include exact named candidates + any discovered Live/native-audio models)
    named_live_candidates = ["gemini-4-live", "gemini-3.8-live", "gemini-3-flash-live"]
    discovered_bidi_voice = [
        m["id"]
        for m in all_models
        if "bidiGenerateContent" in m["methods"]
        and "transcribe" not in m["id"].lower()
        and "translate" not in m["id"].lower()
    ]
    live_voice_queue: list[str] = []
    for cid in named_live_candidates + discovered_bidi_voice:
        if cid not in live_voice_queue:
            live_voice_queue.append(cid)

    # REST TTS candidates (baseline + any discovered -tts models)
    rest_tts_queue: list[str] = []
    for cid in ["gemini-2.5-flash-preview-tts", "gemini-3.8-flash-lite-tts"] + [
        m["id"] for m in all_models if "tts" in m["id"].lower()
    ]:
        if cid not in rest_tts_queue and (cid in discovered_ids or cid == "gemini-2.5-flash-preview-tts"):
            rest_tts_queue.append(cid)

    # Transcribe candidates
    transcribe_queue: list[str] = ["gemini-transcribe-live-1"]
    for m in all_models:
        if "transcribe" in m["id"].lower() and m["id"] not in transcribe_queue:
            transcribe_queue.append(m["id"])

    voice_results: list[dict[str, Any]] = []
    sample_pcm_24k: dict[str, bytes] = {"en": b"", "ar": b""}

    print("\n--- Benchmarking Gemini Live WebSocket Voice Candidates ---")
    for mid in live_voice_queue:
        in_catalog = mid in discovered_ids
        for lang in ("en", "ar"):
            res, pcm = await benchmark_live_ws_voice(mid, api_key, lang=lang, voice_name="Charon")
            res["in_models_catalog"] = in_catalog
            voice_results.append(res)
            if pcm and not sample_pcm_24k[lang]:
                sample_pcm_24k[lang] = pcm
            print(json.dumps(res, ensure_ascii=False))
            await asyncio.sleep(1.5)

    print("\n--- Benchmarking REST TTS Candidates (Baseline Comparison) ---")
    for mid in rest_tts_queue:
        in_catalog = mid in discovered_ids
        for lang in ("en", "ar"):
            res, pcm = benchmark_rest_tts(mid, api_key, lang=lang, voice_name="Charon")
            res["in_models_catalog"] = in_catalog
            voice_results.append(res)
            if pcm and not sample_pcm_24k[lang]:
                sample_pcm_24k[lang] = pcm
            print(json.dumps(res, ensure_ascii=False))
            await asyncio.sleep(2.0)

    print("\n--- Evaluating Gemini Transcribe Live 1 (Bilingual EN & AR Microphone Input) ---")
    transcribe_results: list[dict[str, Any]] = []
    for mid in transcribe_queue:
        in_catalog = mid in discovered_ids
        for lang in ("en", "ar"):
            pcm16 = _downsample_24k_to_16k_pcm(sample_pcm_24k[lang]) if sample_pcm_24k[lang] else b""
            res = await benchmark_transcribe_live(mid, api_key, lang=lang, pcm16_audio=pcm16)
            res["in_models_catalog"] = in_catalog
            transcribe_results.append(res)
            print(json.dumps(res, ensure_ascii=False))
            await asyncio.sleep(1.0)

    report = {
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total_discovered_models": len(all_models),
        "relevant_models": audio_relevant,
        "voice_benchmark": voice_results,
        "transcribe_benchmark": transcribe_results,
    }
    out_path = REPO_ROOT / "docs" / "gemini_voice_benchmark_latest.json"
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved sanitized benchmark report to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
