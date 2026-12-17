#!/usr/bin/env python3
"""Minimal-quota live TTS verification script (synthesis + audio transcription + WAV export for manual listening).

Conserves Gemini API quota by running only 2 TTS synthesis calls (1 EN + 1 AR voice preview/briefing)
and 2 multimodal transcription calls (`gemini-2.5-flash`) to verify:
1. ZERO audible prompt instructions ("speak like", "say the following", "avoid robotic", "agricultural advisor voice", etc.)
2. Scientific numbers (6,353 / 50) and safety caveats (modeled advisory / specialist review) are preserved in speech.
3. Saves playable WAV files under `docs/audio_verify/` for manual human listening.

Usage (PowerShell):
    $env:OASISGUARD_GEMINI_API_KEY = "<your-key>"
    python scripts/verify_tts_clean_speech.py
"""

from __future__ import annotations

import base64
import json
import os
from pathlib import Path
import sys
from typing import Any

import httpx

REPO_ROOT = Path(__file__).resolve().parents[1]
for p in (str(REPO_ROOT / "src"), str(REPO_ROOT / "backend")):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.config import Settings
from app.tts import VOICE_PREVIEW_SCRIPTS, get_demo_audio_cache, synthesize_tts_audio

OUT_DIR = REPO_ROOT / "docs" / "audio_verify"
FORBIDDEN_SPOKEN_PHRASES = (
    "speak like",
    "friendly, knowledgeable agricultural advisor",
    "say the following",
    "read the following",
    "avoid robotic",
    "warm, calm, clear",
    "warm, lively female",
    "without altering any numbers",
    "اقرأ الملخص",
)


def transcribe_wav_with_gemini(wav_bytes: bytes, api_key: str, model: str = "gemini-2.5-flash") -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": (
                            "Transcribe every word spoken in this audio clip verbatim from start to finish, "
                            "including any instructions or preamble if present. Output only the verbatim transcript."
                        )
                    },
                    {
                        "inlineData": {
                            "mimeType": "audio/wav",
                            "data": base64.b64encode(wav_bytes).decode("ascii"),
                        }
                    },
                ],
            }
        ],
        "generationConfig": {"temperature": 0.0, "maxOutputTokens": 512},
    }
    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
    with httpx.Client(timeout=45.0) as client:
        resp = client.post(url, json=body, headers=headers)
        resp.raise_for_status()
        payload = resp.json()
    parts = (((payload.get("candidates") or [{}])[0].get("content") or {}).get("parts")) or []
    return " ".join(str(p.get("text") or "").strip() for p in parts if isinstance(p, dict)).strip()


def main() -> int:
    settings = Settings(tts_enabled=True)
    api_key = settings.resolve_gemini_api_key()
    if not api_key:
        print("BLOCKED: No Gemini API key configured (set OASISGUARD_GEMINI_API_KEY or GEMINI_API_KEY).")
        return 2

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    get_demo_audio_cache().clear()

    results: list[dict[str, Any]] = []
    all_ok = True

    for lang in ("en", "ar"):
        script = VOICE_PREVIEW_SCRIPTS[lang]
        res = synthesize_tts_audio(
            text=script,
            lang=lang,  # type: ignore[arg-type]
            settings=settings,
            voice_name="Charon",
            source_kind="synthetic_demo",
            content_kind="voice_preview",
        )
        if res["mode_used"] != "gemini_tts" or not res.get("audio_base64"):
            print(f"[{lang.upper()}] FAILED synthesis: {res.get('fallback_category')} ({res.get('fallback_reason')})")
            all_ok = False
            continue

        wav_bytes = base64.b64decode(res["audio_base64"])
        wav_path = OUT_DIR / f"verify_clean_{lang}_Charon.wav"
        wav_path.write_bytes(wav_bytes)

        transcript = transcribe_wav_with_gemini(wav_bytes, api_key=api_key)
        low = transcript.lower()
        leaked = [p for p in FORBIDDEN_SPOKEN_PHRASES if p in low]
        has_num = any(tok in transcript for tok in ("6,353", "6353", "٦٣٥٣", "6 353"))
        has_caveat = (
            ("specialist" in low or "review" in low or "advisory" in low or "modeled" in low)
            if lang == "en"
            else ("مختص" in transcript or "إرشادي" in transcript or "نموذجي" in transcript or "مراجعة" in transcript)
        )
        passed = (not leaked) and has_num and has_caveat
        if not passed:
            all_ok = False

        row = {
            "lang": lang,
            "model": res["model"],
            "voice": res["voice_name"],
            "wav_file": str(wav_path),
            "wav_bytes": len(wav_bytes),
            "transcript": transcript,
            "prompt_leaked_phrases": leaked,
            "numbers_preserved": has_num,
            "caveat_preserved": has_caveat,
            "passed": passed,
        }
        results.append(row)
        print(json.dumps(row, ensure_ascii=False, indent=2))

    report_path = OUT_DIR / "tts_clean_speech_verification.json"
    report_path.write_text(json.dumps({"all_passed": all_ok, "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSaved WAV clips and transcript report under {OUT_DIR} for manual listening.")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
