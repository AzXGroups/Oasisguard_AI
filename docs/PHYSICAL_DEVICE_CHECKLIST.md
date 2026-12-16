# OasisGuard AI v0.8.0 — Physical-Device Staging Testing Checklist

Use this checklist on **real physical smartphones** against the isolated HTTPS staging URL (`https://oasisguard-ai-staging.onrender.com` — **never** test destructive actions on production).

> **Important Distinction**: Automated Playwright checks (`tests/e2e/test_mobile_pwa_readiness.py`) validate mobile layouts in **headless browser emulation (`physical_device_tested = false`)**. Completing the checklist below on real hardware is required before marking physical-device readiness complete.

---

## Pre-Test Setup

- **Staging URL (HTTPS)**: `________________________________________`
- **Build / Commit Hash Verified (`GET /api/v1/health`)**: `v0.8.0` / `dev/v0.8-phase-a`
- **Test Devices**:
  - [ ] Android handset (Model / OS / Chrome version): `__________________________`
  - [ ] iOS handset (Model / iOS / Safari version): `____________________________`
- **Synthetic Data Only**: Confirm no real farmer private data or production feedback credentials are entered.

---

## 1. Home-Screen PWA Installation & Standalone Display

### Android (Google Chrome)
- [ ] Open HTTPS staging URL in Chrome; confirm padlock (valid HTTPS TLS certificate).
- [ ] Tap **Menu (`⋮`) → Install app** (or **Add to Home screen**) and confirm installation.
- [ ] Confirm forest-green OasisGuard palm icon (`icon-192.png` / `icon-maskable-512.png`) appears crisply on the Android home screen without clipping.
- [ ] Launch from the home-screen icon: confirm **standalone full-screen mode** (no browser URL bar).
- [ ] Long-press the home-screen icon: confirm app shortcuts (**My Farm**, **Simulation**, **AI Assistant**) open the expected view.

### iPhone / iPad (iOS Safari)
- [ ] Open HTTPS staging URL in Safari over HTTPS.
- [ ] Tap **Share (`↑`) → Add to Home Screen → Add**.
- [ ] Confirm crisp `apple-touch-icon-180.png` on the iOS home screen and forest-green launch splash (`splash-1170x2532.png`).
- [ ] Launch from the home screen: confirm standalone display mode and proper spacing around the **top notch / Dynamic Island** and **bottom home indicator** (`env(safe-area-inset-*)`).

---

## 2. Core Flows, Bilingual RTL & Touch Ergonomics

- [ ] **Home**: Daily water need (`127 L/palm/day`), current irrigation (`8,000 L/day`), and safety caution banner appear **above** decorative imagery on initial mobile load.
- [ ] **Language Switch (`EN` ↔ `العربية`)**: Top bar, KPIs, badges, charts, and bottom 6-tab navigation mirror cleanly in Arabic RTL with `0` horizontal overflow or clipped Arabic text.
- [ ] **My Farm**: Create a temporary synthetic farm, refresh, confirm it persists within your session, and verify it cannot be seen from a second phone/incognito session.
- [ ] **Simulation**: Adjust irrigation/salinity sliders, play conceptual animation, and run the **2025 Al Dhafra Historical Simulation**; verify annual & 4-season comparison table renders cleanly.
- [ ] **Reports**: Download **Farm Summary (HTML)** and **Technical Report (HTML)**; verify SHA-256 hash stamp and model limitations appear.
- [ ] **Advanced Analytics**: Verify water–salinity frontier, Monte Carlo uncertainty bands, Measurement Intelligence card, and Maas-Hoffman comparison scroll cleanly on mobile.

---

## 3. Voice Accessibility & Microphone Permissions

- [ ] **Voice Playback**: Tap **Listen** on Home summary and `🔊 Listen` on an AI Assistant reply in English and Arabic; verify audio plays clearly (or shows graceful unavailable notice if muted/unsupported).
- [ ] **Microphone Allowed**: Tap the microphone icon in **AI Assistant**, allow microphone access, speak a question, and verify transcription fills the input box.
- [ ] **Microphone Denied**: Deny microphone permission in OS/browser settings, tap the microphone icon again, and verify the clear amber fallback message appears (`Microphone permission denied — you can type your question directly below.`) and text submission still works seamlessly.

---

## 4. Offline Behavior, Slow Network & Session Recovery

- [ ] **Airplane Mode / Offline**: Turn on Airplane Mode while the installed PWA is open → verify the amber **Offline mode** banner and **`CACHED SNAPSHOT (OFFLINE)`** pill appear clearly, distinguishing cached shell/last snapshot from live data.
- [ ] **Reconnect Online**: Disable Airplane Mode → verify the offline banner clears automatically and live data refreshes without reloading the app.
- [ ] **Slow / Poor Cellular Connection**: Test on throttled or weak signal → confirm loading indicator appears and, if a request times out, the error banner offers a working **Retry** button.
- [ ] **Security & Privacy Check**: Verify DevTools / Safari Web Inspector shows `HttpOnly; Secure; SameSite=Lax` on `oasisguard_demo_session`, `Cache-Control: no-store` on `/api/*`, and **zero** `/api/*` entries or secrets inside Service Worker Cache Storage.

---

## Sign-Off Record

| Check | Android Chrome | iOS Safari | Notes / Defects Found |
| :--- | :---: | :---: | :--- |
| Home-Screen Install & Standalone | [ ] Pass / [ ] Fail | [ ] Pass / [ ] Fail | |
| Safe Areas & Arabic RTL | [ ] Pass / [ ] Fail | [ ] Pass / [ ] Fail | |
| All 6 Views + Historical + Reports | [ ] Pass / [ ] Fail | [ ] Pass / [ ] Fail | |
| Voice Input / Mic Fallback / Audio | [ ] Pass / [ ] Fail | [ ] Pass / [ ] Fail | |
| Offline Banner & Online Recovery | [ ] Pass / [ ] Fail | [ ] Pass / [ ] Fail | |

- **Tester Name / Role**: `______________________________`
- **Date**: `______________________________`
