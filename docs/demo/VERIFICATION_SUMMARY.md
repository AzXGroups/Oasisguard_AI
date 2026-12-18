# OasisGuard AI — Final Tatweer Competition Demonstration Video Verification Summary

## 1. Production Source & Scope Compliance

- **Live Production Website**: https://oasisguard-ai-demo.onrender.com/
- **Public Repository**: https://github.com/AzXGroups/Oasisguard_AI
- **Verified Production Release**: `v0.8.0` (commit `992079a`, confirmed live via `GET /api/v1/health`)
- **Repository Cleanliness**: `git status` on `the repository root` confirms `main` at `992079a` with **zero modified or untracked files**. All video deliverables and scripts are stored strictly outside the repository under `the external video production directory (`OasisGuard_Final_Demo_Video/`)`.
- **No Fabricated UI or Hardware**: Every application scene (Scenes 2–8) was recorded live via Playwright against the deployed production application and public GitHub repository. No AI-generated representations of physical hardware implying a built device were used; the Virtual Field Station is explicitly framed as a deterministic ESP32 simulation prototype.

---

## 2. Measured Technical Verification (`ffprobe`)

| Asset | Resolution / Format | Frame Rate / Sample Rate | Actual Duration | File Size | Codec / Bitrate |
| --- | --- | --- | --- | --- | --- |
| `OasisGuard_Final_Demo_1080p.mp4` | `1920×1080` (`16:9`) | `30.00 fps` / `48,000 Hz` stereo | **`226.13 s` (`3m 46.1s`)** | `82.52 MB` (`82,522,084 B`) | H.264 High (`2.72 Mbps`) + AAC-LC (`194.6 kbps`), `faststart` |
| `OasisGuard_Final_Narration.wav` | 16-bit PCM Stereo | `48,000 Hz` | **`226.14 s` (`3m 46.1s`)** | `43.42 MB` (`43,418,924 B`) | Uncompressed `pcm_s16le` |
| `OasisGuard_Final_Subtitles.srt` | UTF-8 SubRip | `36` cues | `00:00:00,450` – `00:03:44,440` | `3.5 KB` | Synchronized English captions + Arabic voice translation |
| `OasisGuard_Final_Demo_Thumbnail.png` | `1920×1080` (`16:9`) | PNG RGB | — | `1.75 MB` | Genuine Al Dhafra photo + live Home dashboard capture |

> **Duration Note**: Target duration was approximately `3m 35s` (`215s`). Final duration is `3m 46.1s` (`226.13s`) — within 11 seconds of target — to preserve every word of the approved 9-scene narration plus the complete, uncut `15.88s` real Arabic Charon cloud voice sample (including its spoken specialist-review disclaimer).

---

## 3. Narration & Prompt-Leakage Verification (Listening Audit)

All 10 narration clips were synthesized using the deployed production Gemini Cloud TTS provider (`Charon` voice, `prompt_isolation_mode: minimal_text_only`, `cache_schema_version: v2-clean-transcript`), sending **only spoken transcripts** with zero scene directions or acting instructions. Each clip was cached under `narration_cache/` and individually verified by audio listening/transcription.

### Defect Caught & Resolved During Production

- **Initial Catch**: During listening verification of the first generation pass, `scene_01.wav` and `scene_04.wav` triggered the server-side scientific symbol expander (`\bIn\b` → `"net irrigation requirement"` in `voice_accessibility.py`) on the capitalized English preposition `"In"` (`"In Al Dhafra..."` and `"In this synthetic..."`).
- **Resolution (Zero Repo Changes)**: Updated `generate_narration.py` to pass lowercase `"in"` in the TTS payload only for those two occurrences while preserving proper `"In"` capitalization in subtitles and transcripts, regenerating **only** `scene_01.wav` and `scene_04.wav` (reusing all 8 other cached clips to conserve API quota).
- **Final Listening Result**: **10 / 10 clips verified clean** (plus 2 post-mux audio spot-checks directly from `OasisGuard_Final_Demo_1080p.mp4` covering Scene 1 and the Scene 7 English→Arabic Charon transition):
  - **Audible prompt instructions or meta-directions**: **None (0 / 10)**.
  - **Scientific numbers & disclaimers preserved**: Verified (`4,380`, `3,442`, `21.42%`, `365 days`, `219 automated tests`, `"modeled potential, not verified field savings"`, Arabic `6,353 L/day` + `"تتطلب مراجعة مختص قبل تعديل الري"`).
  - **Background music**: Original, algorithmically synthesized harmonic ambient pad (`audio_work/ambient_bed.wav`, 100% copyright-safe), smoothly sidechain-ducked beneath Charon narration.

| Segment | Voice / Lang | Production TTS Model | Duration | Listening Audit |
| --- | --- | --- | --- | --- |
| `scene_01.wav` | `Charon` (`en`) | `gemini-3.8-flash-lite-tts` | `28.47 s` | Verified clean (post-fix) |
| `scene_02.wav` | `Charon` (`en`) | `gemini-3.8-flash-lite-tts` | `16.37 s` | Verified clean |
| `scene_03.wav` | `Charon` (`en`) | `gemini-3.8-flash-lite-tts` | `23.05 s` | Verified clean |
| `scene_04.wav` | `Charon` (`en`) | `gemini-3.1-flash-tts-preview` | `35.84 s` | Verified clean (post-fix) |
| `scene_05.wav` | `Charon` (`en`) | `gemini-3.1-flash-tts-preview` | `26.88 s` | Verified clean |
| `scene_06.wav` | `Charon` (`en`) | `gemini-3.8-flash-lite-tts` | `23.86 s` | Verified clean |
| `scene_07.wav` | `Charon` (`en`) | `gemini-3.8-flash-lite-tts` | `17.08 s` | Verified clean |
| `scene_07_ar_sample.wav` | `Charon` (`ar`) | `gemini-3.8-flash-lite-tts` | `15.88 s` | Verified clean (live Arabic preview) |
| `scene_08.wav` | `Charon` (`en`) | `gemini-3.8-flash-lite-tts` | `23.24 s` | Verified clean |
| `scene_09.wav` | `Charon` (`en`) | `gemini-3.8-flash-lite-tts` | `9.17 s` | Verified clean |

---

## 4. Genuine UI Footage & Visual Frame Verification

Representative frames extracted directly from the final rendered `OasisGuard_Final_Demo_1080p.mp4` (`verification_checks/`) were visually inspected across all nine scenes:

1. **Scene 1 (`0:00–0:29`)**: Smooth Ken Burns motion over Al Dhafra date palm photography and root-zone illustration transitioning to the OasisGuard AI forest-green title reveal.
2. **Scene 2 (`0:29–0:46`)**: Genuine live Home dashboard under Normal Conditions (`127 L/palm/day`, `8,000 L/day`, field checks, advisory notes).
3. **Scene 3 (`0:46–1:09`)**: Live parameter editing and recalculation on My Farm followed by live Advanced Analytics (FAO-29 comparison, strategy table, water-salinity frontier, uncertainty ranges).
4. **Scene 4 (`1:09–1:46`)**: Live Excess Irrigation scenario → Simulation → live execution of the 365-day 2025 Liwa ERA5 historical comparison displaying genuine **`4,380 m³`**, **`3,441.8 m³`**, **`-21.42%`**, `0` nominal water/salinity failures, seasonal table, and scientific limitations.
5. **Scene 5 (`1:46–2:13`)**: Live Virtual Field Station (`SIMULATED TELEMETRY`, ESP32 concept diagram labeled `SIMULATED PROTOTYPE CONCEPT — NO PHYSICAL HARDWARE`, `Bulk EC ≠ Lab ECe`), stepping through Normal Conditions, Excess Irrigation, and High Salinity, analyzing telemetry, and showing the updated dashboard.
6. **Scene 6 (`2:13–2:37`)**: Live AI Assistant grounded in active telemetry → Simulation Sensor Failure (`Last valid analysis — outdated telemetry`) → AI Assistant displaying the stale telemetry warning and explicitly withholding current irrigation guidance.
7. **Scene 7 (`2:37–3:11`)**: Live desktop English→Arabic RTL flip (`العربية`) transitioning into a live full-frame mobile viewport (`430×932`) Arabic RTL showcase synchronized with the real Arabic Charon cloud voice sample and English translation captions.
8. **Scene 8 (`3:11–3:35`)**: Live public GitHub repository (`AzXGroups/Oasisguard_AI`) and root `TEST_REPORT.md` paired with an explicit transparency card separating external usability feedback (2 environmental engineering reviewers) from future agricultural field validation and reporting `219 / 219` automated tests.
9. **Scene 9 (`3:35–3:46`)**: Forest-green closing card over Al Dhafra date palm farm showing live URL `https://oasisguard-ai-demo.onrender.com/`, public repository link, and `Release v0.8.0 · Commit 992079a`.

### Visual Defects Caught & Fixed Before Final Sign-Off

- Fixed Playwright mobile viewport capture (`430×932` @ 1x instead of `390×844` @ 2x padded canvas) so the Arabic mobile UI fills the device bezel edge-to-edge.
- Corrected the GitHub test report URL from `docs/TEST_REPORT.md` to root `TEST_REPORT.md` after sanity-frame inspection caught a 404 page.
- Replaced Pillow-rendered Arabic script in thumbnail/overlay pills with `"Arabic"` (Chromium renders all live Arabic RTL natively) to eliminate disconnected glyph shaping.
- Converted burned-in subtitles to an explicit `1920×1080` ASS style (`34px` Segoe UI bold, 84%-opaque deep-forest box, bottom-center `MarginV=24`) for crisp WCAG-compliant readability on both dark scenes and light UI screens.

---

## 5. Complete Deliverables Checklist

All files reside under `the external video production directory (`OasisGuard_Final_Demo_Video/`)`:

1. `OasisGuard_Final_Demo_1080p.mp4` — Final 1080p judge-ready demonstration video (`82.52 MB`)
2. `OasisGuard_Final_Narration.wav` — Clean 48 kHz master Charon narration WAV (`43.42 MB`)
3. `OasisGuard_Final_Subtitles.srt` — Accurately synchronized English subtitles (`36` cues)
4. `build_demo_video.py`, `build_audio_and_subtitles.py`, `record_scenes.py`, `generate_narration.py` — Complete editable, reproducible Python/FFmpeg assembly pipeline
5. `OasisGuard_Final_Narration_Transcript.md` — Timestamped final narration transcript (EN + AR translation)
6. `OasisGuard_Final_Demo_Thumbnail.png` — `1920×1080` video thumbnail
7. `VERIFICATION_SUMMARY.md` — This verification summary
