# OasisGuard AI — Final Demonstration Video Narration Transcript

- **Production Target**: https://oasisguard-ai-demo.onrender.com/ (`v0.8.0`, commit `992079a`)
- **Repository**: https://github.com/AzXGroups/Oasisguard_AI
- **Voice Provider**: Gemini Cloud TTS (`Charon`) via deployed `/api/v1/tts/synthesize` & `/api/v1/tts/preview`
- **Total Video Duration**: `226.14s` (`3m 46.1s`)
- **Prompt Leakage Audit**: All 10 WAV segments listened and verified — zero audible instructions, zero prompt leakage.

---

## Scene 1 — The Environmental Problem
- **Visual Window**: `00:00:00,000` – `00:00:29,470` (`29.47s`)
- **Narration Window**: `00:00:00,450` – `00:00:28,920` | Model: `gemini-3.8-flash-lite-tts` | Voice: `Charon`

> In Al Dhafra, agriculture faces a difficult environmental challenge. Farmers must conserve scarce water resources while preventing salt from accumulating around the roots of their crops. Simply reducing irrigation is not always the answer. Insufficient water can increase salinity and threaten long-term crop health. Introducing OasisGuard AI, a scientific agricultural decision-support platform designed for date palm farms.

## Scene 2 — The Working Application
- **Visual Window**: `00:00:28,970` – `00:00:46,240` (`17.27s`)
- **Narration Window**: `00:00:29,370` – `00:00:45,740` | Model: `gemini-3.8-flash-lite-tts` | Voice: `Charon`

> OasisGuard translates complex agricultural science into accessible daily guidance. Farmers can immediately understand their estimated water requirements, current irrigation practices, and modeled salinity risk, without needing to interpret complex scientific equations.

## Scene 3 — Scientific Decision Engine
- **Visual Window**: `00:00:45,740` – `00:01:09,690` (`23.95s`)
- **Narration Window**: `00:00:46,140` – `00:01:09,190` | Model: `gemini-3.8-flash-lite-tts` | Voice: `Charon`

> Behind the interface is a deterministic scientific engine based on FAO crop water demand and salinity methods. Monte Carlo analysis examines how uncertain field conditions may influence irrigation decisions. Rather than promising a single perfect answer, OasisGuard identifies modeled alternatives and explains when specialist verification is necessary.

## Scene 4 — Environmental Impact
- **Visual Window**: `00:01:09,190` – `00:01:45,980` (`36.79s`)
- **Narration Window**: `00:01:09,590` – `00:01:45,430` | Model: `gemini-3.1-flash-tts-preview` | Voice: `Charon`

> To evaluate environmental potential, OasisGuard compares irrigation policies across three hundred and sixty-five days of historical Al Dhafra weather. In this synthetic excess-irrigation scenario, the uncertainty-aware approach reduces modeled annual irrigation from four thousand three hundred and eighty to approximately three thousand four hundred and forty-two cubic meters. That represents a modeled reduction of twenty-one point four two percent, while avoiding nominal water and salinity constraint failures in this simulation. These results demonstrate potential, not verified field savings.

## Scene 5 — Virtual Hardware Integration
- **Visual Window**: `00:01:45,480` – `00:02:13,260` (`27.78s`)
- **Narration Window**: `00:01:45,880` – `00:02:12,760` | Model: `gemini-3.1-flash-tts-preview` | Voice: `Charon`

> OasisGuard is also designed for future hardware integration. Our virtual field station simulates an ESP32-based monitoring system with soil moisture, temperature, electrical conductivity, and water flow measurements. Valid simulated measurements feed directly into the existing scientific engine. This prototype demonstrates how future field sensors could support more informed irrigation decisions.

## Scene 6 — Responsible AI and Fault Tolerance
- **Visual Window**: `00:02:12,760` – `00:02:37,520` (`24.76s`)
- **Narration Window**: `00:02:13,160` – `00:02:37,020` | Model: `gemini-3.8-flash-lite-tts` | Voice: `Charon`

> The bilingual AI assistant explains scientific results using the active farm analysis. Crucially, it does not replace the scientific engine. When sensor measurements become invalid or outdated, OasisGuard preserves the last valid analysis for reference and withholds current irrigation recommendations until reliable measurements are restored. This helps prevent decisions based on unreliable data.

## Scene 7 — Accessibility
- **Visual Window**: `00:02:37,020` – `00:03:11,480` (`34.46s`)
- **Narration Window**: `00:02:37,420` – `00:02:54,500` | Model: `gemini-3.8-flash-lite-tts` | Voice: `Charon`

> Accessibility is central to our design. OasisGuard supports English and Arabic, responsive desktop and mobile layouts, and voice-assisted guidance. Its progressive web application can be accessed through a browser without requiring farmers to navigate a complex installation process.

- **Live Arabic Cloud Voice Sample**: `00:02:55,050` – `00:03:10,930` | Model: `gemini-3.8-flash-lite-tts` | Voice: `Charon (ar)`

> مرحباً بك في أويسس جارد. احتياج النخيل اليومي في العرض التجريبي 6,353 لتر يومياً لخمسين نخلة، وهي تقديرات نموذجية إرشادية تتطلب مراجعة مختص قبل تعديل الري.

> *(English translation: "Welcome to OasisGuard. The daily palm water requirement in the demo is 6,353 litres per day for fifty palms — modeled advisory estimates that require specialist review before adjusting irrigation.")*

## Scene 8 — Testing and Future Development
- **Visual Window**: `00:03:10,980` – `00:03:35,120` (`24.14s`)
- **Narration Window**: `00:03:11,380` – `00:03:34,620` | Model: `gemini-3.8-flash-lite-tts` | Voice: `Charon`

> The working prototype was reviewed by two external users from environmental engineering backgrounds. Their feedback helped us simplify terminology, clarify irrigation figures, and improve the accessibility of scientific information. Our software release also passed two hundred and nineteen automated tests. Future development will focus on physical sensor deployment, agricultural field calibration, and validated environmental outcomes.

## Scene 9 — Closing
- **Visual Window**: `00:03:34,620` – `00:03:46,140` (`11.52s`)
- **Narration Window**: `00:03:35,120` – `00:03:44,290` | Model: `gemini-3.8-flash-lite-tts` | Voice: `Charon`

> OasisGuard AI. Bringing scientific clarity, accessible intelligence, and responsible water management to agriculture in Al Dhafra.
