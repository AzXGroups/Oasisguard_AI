/* OasisGuard AI — Responsive Farmer-Centered & Advanced Analytics Web App (ES6+)
 * Connects 100% live to FastAPI /api/v1/* endpoints. Never hardcodes scientific outputs.
 * Supports English LTR & Arabic RTL, PWA installation, Web Speech voice accessibility,
 * interactive Virtual Farm Simulator, Phase B Monte Carlo, and Phase C Measurement Intelligence.
 */
(function () {
  "use strict";

  const SESSION_ID =
    localStorage.getItem("og_session_id") ||
    (() => {
      const id = "og_" + Math.random().toString(36).slice(2) + Date.now().toString(36);
      localStorage.setItem("og_session_id", id);
      return id;
    })();

  const PRESETS = {
    "demo:normal": {
      id: "demo:normal",
      name_en: "Demo farm · Normal conditions",
      name_ar: "مزرعة تجريبية · ظروف عادية",
      pin_en: "Demo farm · Liwa, UAE",
      pin_ar: "مزرعة تجريبية · ليوا، الإمارات",
      origin: "synthetic_demonstration",
      area_m2: 1000,
      tree_count: 50,
      et0_mm_per_day: 6.0,
      kc: 0.9,
      effective_rain_mm_per_day: 0.0,
      rain_origin: "synthetic_demonstration",
      efficiency_percent: 85.0,
      reported_irrigation_l_per_day: 8000.0,
      irrigation_method: "drip",
      salinity_kind: "ecw",
      ec_value_ds_m: 2.5,
      measured_at: null,
      drainage_evidence_confirmed: false,
      latitude: 23.652,
      longitude: 53.706,
      ece_alert_ds_m: 5.0,
      ecw_alert_ds_m: 2.7,
    },
    "demo:excess": {
      id: "demo:excess",
      name_en: "Demo farm · Excess irrigation",
      name_ar: "مزرعة تجريبية · ري مفرط",
      pin_en: "Demo farm · Liwa, UAE",
      pin_ar: "مزرعة تجريبية · ليوا، الإمارات",
      origin: "synthetic_demonstration",
      area_m2: 1000,
      tree_count: 50,
      et0_mm_per_day: 6.0,
      kc: 0.9,
      effective_rain_mm_per_day: 0.0,
      rain_origin: "synthetic_demonstration",
      efficiency_percent: 85.0,
      reported_irrigation_l_per_day: 12000.0,
      irrigation_method: "drip",
      salinity_kind: "ecw",
      ec_value_ds_m: 1.2,
      measured_at: null,
      drainage_evidence_confirmed: false,
      latitude: 23.652,
      longitude: 53.706,
      ece_alert_ds_m: 5.0,
      ecw_alert_ds_m: 2.7,
    },
    "demo:high_salinity": {
      id: "demo:high_salinity",
      name_en: "Demo farm · High salinity",
      name_ar: "مزرعة تجريبية · ملوحة عالية",
      pin_en: "Demo farm · Liwa, UAE",
      pin_ar: "مزرعة تجريبية · ليوا، الإمارات",
      origin: "synthetic_demonstration",
      area_m2: 1000,
      tree_count: 50,
      et0_mm_per_day: 6.0,
      kc: 0.9,
      effective_rain_mm_per_day: 0.0,
      rain_origin: "synthetic_demonstration",
      efficiency_percent: 85.0,
      reported_irrigation_l_per_day: 8000.0,
      irrigation_method: "drip",
      salinity_kind: "ecw",
      ec_value_ds_m: 10.0,
      measured_at: null,
      drainage_evidence_confirmed: false,
      latitude: 23.652,
      longitude: 53.706,
      ece_alert_ds_m: 5.0,
      ecw_alert_ds_m: 2.7,
    },
  };

  const I18N = {
    en: {
      brand_sub: "Al Dhafra · v0.8.4",
      nav_home: "Home",
      nav_my_farm: "My Farm",
      nav_simulation: "Simulation",
      nav_sim_short: "Sim",
      nav_assistant: "AI Assistant",
      nav_ai_short: "AI",
      nav_reports: "Reports",
      nav_analytics: "Advanced Analytics",
      nav_analytics_short: "Analytics",
      title_home: "My farm",
      title_my_farm: "My farm setup",
      title_simulation: "Farm simulation",
      title_assistant: "AI Assistant",
      title_reports: "Reports & feedback",
      title_analytics: "Advanced analytics",
      api_connecting: "Connecting to FastAPI…",
      api_connected: "FastAPI connected",
      api_offline: "Backend unreachable",
      install_pwa_btn: "Install App",
      loading_msg: "Calculating deterministic FAO-56 / FAO-29 & Monte Carlo uncertainty…",
      loading_stage_connecting: "Connecting to OasisGuard…",
      loading_stage_validating: "Validating farm inputs…",
      loading_stage_calculating: "Calculating water requirements…",
      loading_stage_preparing: "Preparing irrigation guidance…",
      retry_btn: "Retry",
      footer_disclaimer:
        "OasisGuard AI · Advisory decision-support prototype only · Not verified water savings or autonomous irrigation control.",
      badge_live: "LIVE WEATHER",
      badge_cached: "CACHED WEATHER",
      badge_sim: "DEMO INPUT (SYNTHETIC)",
      badge_measured: "MANUAL FARM DATA",
      badge_future_iot: "Sensors: Future phase (not connected)",
      kpi_crop_title: "Estimated crop water need",
      kpi_crop_sub: "Per palm",
      kpi_crop_tag: "Model estimate",
      kpi_curr_title: "Current irrigation",
      kpi_curr_sub: "Entire farm",
      kpi_curr_tag_demo: "Demo input",
      kpi_curr_tag_real: "Farm reading",
      sim_card_title: "Try a farm simulation",
      sim_card_sub: "Illustrative simulation",
      sim_chip: "Conceptual illustration",
      btn_curr_sched: "Current schedule",
      btn_test_alt: "Test an alternative",
      btn_compare_irrig: "Compare irrigation",
      ai_quick_title: "How can I help with your farm today?",
      ai_quick_placeholder: "Ask a question",
      ai_send: "Ask",
      caution_review_title: "Check water and soil readings before changing irrigation.",
      caution_review_body:
        "A modeled option exists near {liters} L/day, but automatic reductions stay withheld until soil salt (ECe) and drainage are confirmed.",
      caution_high_title: "High modeled salt risk — do not reduce irrigation.",
      caution_high_body:
        "Current water salinity or zero drainage puts palm roots at risk. Consult an agricultural specialist and verify lab soil salt.",
      caution_insuff_title: "More water or soil readings are needed.",
      caution_insuff_body:
        "Enter irrigation-water salinity (ECw) and a dated lab soil test (ECe) in My Farm to screen salt safety.",
      caution_actionable_title: "Low-risk demo screening option identified ({liters} L/day).",
      caution_actionable_body:
        "Synthetic demonstration screening only — confirm local soil salinity and drainage before real-farm changes.",
      next_check_title: "Most helpful next check",
      voice_listen: "Listen to today's summary",
      voice_pause: "Pause",
      voice_resume: "Resume",
      voice_tap_to_play: "Tap to play",
      voice_stop: "Stop audio",
      voice_preparing: "Preparing audio…",
      voice_preview: "Preview voice",
      voice_select_label: "Advisor voice",
      voice_generating: "Generating live cloud voice…",
      voice_playing_gemini: "Live cloud speech ({voice})",
      voice_playing_gemini_cached: "Cached demo audio ({voice})",
      voice_playing_preview_live: "Live cloud preview ({voice})",
      voice_playing_preview_cached: "Cached demo preview ({voice})",
      voice_playing_answer_replay: "Replaying this answer ({voice})",
      voice_playing_device: "Device speech ({voice})",
      voice_autoplay_ready: "Audio ready — tap Play to start playback on this device.",
      voice_autoplay_blocked: "Browser blocked automatic voice playback — tap Listen again to start.",
      voice_no_engine: "No speech engine is installed in this browser (common in cloud or headless browsers) — you can read all guidance normally.",
      voice_fallback_rate_limit: "Cloud voice rate limit reached — playing with device speech instead.",
      voice_fallback_timeout: "Cloud voice timed out — playing with device speech instead.",
      voice_fallback_browser: "Cloud voice unavailable — playing with device speech instead.",
      voice_ar_cloud_rate_limit: "Cloud Arabic voice reached its temporary free-tier limit, and this device has no local Arabic voice (English voices are never used for Arabic). Wait ~20 seconds and try again.",
      voice_ar_cloud_timeout: "Cloud Arabic voice timed out on a slow response, and this device has no local Arabic voice (English voices are never used for Arabic). Please try again.",
      voice_ar_cloud_unavail: "Cloud Arabic voice is temporarily unavailable, and this device has no local Arabic voice (English voices are never used for Arabic). Please try again shortly.",
      voice_private_local_only: "Using local device speech so private farm data is not sent externally.",
      voice_private_consent_label: "Allow sending this private farm's spoken summary to Gemini TTS (optional)",
      voice_unavail: "Voice playback unavailable in this browser — read or type normally.",
      voice_no_ar_voice: "No Arabic voice is installed on this device — Arabic text will not be read with an English voice. You can read all guidance or use cloud Arabic voice when available.",
      voice_mic_denied: "Microphone permission denied — you can type your question directly below.",
      voice_mic_unavail: "Voice input is unavailable in this browser — type your question directly below.",
      voice_mic_nospeech: "No speech detected — try again or type your question below.",
      voice_mic_network: "Voice recognition requires an internet connection — type your question below.",
      offline_banner_msg:
        "Offline mode: showing cached app interface and last loaded screening snapshot. Live weather, new farm saves, and AI Assistant require connectivity.",
      badge_offline_cached: "CACHED SNAPSHOT (OFFLINE)",
      timeout_err_msg: "Request timed out on a slow connection — please tap Retry.",
      pwa_installed_badge: "Running as Installed App (Standalone Mode)",
      why_diff_title: "Why do the daily water numbers differ?",
      why_review_low_title: "Why check with a specialist when salt risk looks low?",
      glossary_title: "Simple terms guide",
      tech_expand_title: "Expandable technical summary",
      risk_low: "Low modeled risk",
      risk_moderate: "Moderate modeled risk",
      risk_high: "High modeled risk",
      risk_insufficient_evidence: "Missing data",
      sim_disclaimer:
        "Conceptual illustration only: visualizes steady-state FAO-29 40-30-20-10 screening outputs and assumed Monte Carlo uncertainty ranges. Not a dynamic transient soil simulation or real sensor feed.",
      sim_controls_title: "Interactive farm & weather controls",
      sim_compare_label: "Alternative to compare side-by-side",
      sim_mode_robust: "Monte Carlo minimum-water robust alternative",
      sim_mode_feasible: "Target-inverted / best feasible alternative",
      sim_mode_s2: "FAO-29 reference leaching (S2)",
      sim_pause: "Pause / Play animation",
      sim_playback_title: "Historical / multi-day weather playback",
      sim_playback_none:
        "No verified historical Al Dhafra weather archive is cached yet. Use the ET₀ slider or fetch live Open-Meteo days in My Farm to step through days.",
      sim_playback_live: "Stepping through {n} Open-Meteo weather days (weather-model ET₀, CC BY 4.0).",
      sim_playback_hist: "Verified historical archive active ({range} · {attr}).",
      my_farm_onboard: "Guided farm setup — enter your block details or fetch live Al Dhafra weather.",
      weather_fetch_btn: "Fetch live Open-Meteo ET₀",
      weather_harg_btn: "Use offline Hargreaves ET₀",
      save_farm_btn: "Save farm profile",
      create_farm_btn: "Create new farm in SQLite",
      delete_farm_btn: "Delete selected farm",
      apply_calc_btn: "Update live calculations",
      ai_clear_btn: "Clear chat",
      ai_audience_farmer: "Practical Guidance",
      ai_audience_expert: "Scientific Analysis",
      reports_intro: "Download deterministic reports stamped with a SHA-256 input hash, provenance tags, and model limitations.",
      dl_farmer_html: "Farm Summary (HTML)",
      dl_farmer_md: "Farm Summary (Markdown)",
      dl_tech_html: "Technical Report (HTML)",
      dl_tech_json: "JSON Data Bundle",
      dl_tech_csv: "CSV Comparison",
      pwa_guide_title: "Install OasisGuard on your phone",
      pwa_guide_body:
        "Android Chrome: Menu (⋮) → Install app / Add to Home screen. iPhone Safari: Share (↑) → Add to Home Screen.",
      analytics_frontier: "Water–Salinity Trade-Off Frontier (FAO-29 40-30-20-10)",
      analytics_mc: "Uncertainty-Aware Screening (Vectorized Monte Carlo — Assumed Uncalibrated Distributions)",
      analytics_mi: "Measurement Intelligence (Calculated Decision Sensitivity — Not Formal EVPI)",
      analytics_mh: "Theoretical Maas-Hoffman Relative Yield-Potential Comparison (Screening Only — Not a Yield Forecast)",
      analytics_ref: "FAO-29 Reference Leaching Comparison & Localized Drip Limitation",
      analytics_iot: "ML & Future ESP32 IoT Hardware Boundary (Honesty Guardrails)",
    },
    ar: {
      brand_sub: "الظفرة · الإصدار v0.8.4",
      nav_home: "الرئيسية",
      nav_my_farm: "مزرعتي",
      nav_simulation: "المحاكاة",
      nav_sim_short: "محاكاة",
      nav_assistant: "المساعد الذكي",
      nav_ai_short: "مساعد",
      nav_reports: "التقارير",
      nav_analytics: "التحليلات المتقدمة",
      nav_analytics_short: "تحليلات",
      title_home: "مزرعتي",
      title_my_farm: "إعداد مزرعتي",
      title_simulation: "محاكاة المزرعة",
      title_assistant: "المساعد الذكي",
      title_reports: "التقارير والملاحظات",
      title_analytics: "التحليلات المتقدمة",
      api_connecting: "جارٍ الاتصال بخادم FastAPI…",
      api_connected: "خادم FastAPI متصل",
      api_offline: "تعذر الوصول إلى الخادم",
      install_pwa_btn: "تثبيت التطبيق",
      loading_msg: "جارٍ حساب معادلات FAO-56 / FAO-29 وتحليل عدم اليقين مونت كارلو…",
      loading_stage_connecting: "جارٍ الاتصال بـ OasisGuard…",
      loading_stage_validating: "جارٍ التحقق من مدخلات المزرعة…",
      loading_stage_calculating: "جارٍ حساب الاحتياجات المائية…",
      loading_stage_preparing: "جارٍ إعداد إرشادات الري…",
      retry_btn: "إعادة المحاولة",
      footer_disclaimer:
        "OasisGuard AI · نموذج بحثي إرشادي لدعم القرار فقط · ليست وفورات مياه موثقة ولا يوجد تحكم آلي بالري.",
      badge_live: "طقس مباشر",
      badge_cached: "طقس مخزّن مؤقتاً",
      badge_sim: "بيانات محاكاة تجريبية",
      badge_measured: "بيانات مزرعة مدخلة",
      badge_future_iot: "المستشعرات: مرحلة مستقبلية (غير متصلة)",
      kpi_crop_title: "الاحتياج المائي المقدر",
      kpi_crop_sub: "لكل نخلة",
      kpi_crop_tag: "تقدير نموذجي",
      kpi_curr_title: "الري الحالي",
      kpi_curr_sub: "لكامل المزرعة",
      kpi_curr_tag_demo: "مدخل تجريبي",
      kpi_curr_tag_real: "قراءة المزرعة",
      sim_card_title: "جرّب محاكاة المزرعة",
      sim_card_sub: "محاكاة توضيحية مفاهيمية",
      sim_chip: "توضيح مفاهيمي",
      btn_curr_sched: "الجدول الحالي",
      btn_test_alt: "اختبر بديلاً",
      btn_compare_irrig: "قارن خيارات الري",
      ai_quick_title: "كيف يمكنني مساعدتك في مزرعتك اليوم؟",
      ai_quick_placeholder: "اطرح سؤالاً",
      ai_send: "اسأل",
      caution_review_title: "تحقق من قراءات المياه والتربة قبل تغيير الري.",
      caution_review_body:
        "يوجد خيار نموذجي قرب {liters} لتر/يوم، لكن الخفض التلقائي محجوب لحين تأكيد ملوحة التربة (ECe) والصرف.",
      caution_high_title: "مخاطر ملوحة مرتفعة — لا تخفض الري.",
      caution_high_body:
        "ملوحة المياه الحالية أو انعدام الصرف يعرّضان الجذور للخطر؛ استشر مهندساً زراعياً وأجرِ فحص تربة مخبري.",
      caution_insuff_title: "يلزم إدخال قراءات إضافية للمياه أو التربة.",
      caution_insuff_body:
        "أدخل ملوحة مياه الري (ECw) وفحصاً مخبرياً مؤرخاً للتربة (ECe) في صفحة مزرعتي.",
      caution_actionable_title: "تم تحديد خيار منخفض المخاطر للعرض التجريبي ({liters} لتر/يوم).",
      caution_actionable_body:
        "نتيجة عرض تجريبي افتراضي فقط — تحقق من ملوحة التربة والصرف الميداني قبل أي تعديل حقيقي.",
      next_check_title: "أهم فحص ميداني مقترح تالياً",
      voice_listen: "استمع لملخص اليوم",
      voice_pause: "إيقاف مؤقت",
      voice_resume: "استئناف",
      voice_tap_to_play: "اضغط للتشغيل",
      voice_stop: "إيقاف الصوت",
      voice_preparing: "جارٍ تجهيز الصوت…",
      voice_preview: "معاينة الصوت",
      voice_select_label: "صوت المستشار",
      voice_generating: "جاري تجهيز الصوت السحابي المباشر…",
      voice_playing_gemini: "صوت سحابي مباشر ({voice})",
      voice_playing_gemini_cached: "صوت عرض تجريبي مخزّن ({voice})",
      voice_playing_preview_live: "معاينة صوت سحابي مباشر ({voice})",
      voice_playing_preview_cached: "معاينة عرض تجريبي مخزّن ({voice})",
      voice_playing_answer_replay: "إعادة تشغيل هذه الإجابة ({voice})",
      voice_playing_device: "صوت الجهاز المحلي ({voice})",
      voice_autoplay_ready: "الصوت جاهز — اضغط تشغيل لبدء الاستماع على هذا الجهاز.",
      voice_autoplay_blocked: "منع المتصفح التشغيل التلقائي للصوت — اضغط استمع مجدداً للتشغيل.",
      voice_no_engine: "لا يتوفر محرك نطق مثبت في هذا المتصفح (شائع في المتصفحات السحابية) — يمكنك قراءة جميع الإرشادات بشكل طبيعي.",
      voice_fallback_rate_limit: "تم بلوغ حد طلبات الصوت السحابي — يُستخدم صوت الجهاز المحلي بدلاً منه.",
      voice_fallback_timeout: "انتهت مهلة الصوت السحابي — يُستخدم صوت الجهاز المحلي بدلاً منه.",
      voice_fallback_browser: "خدمة الصوت السحابي غير متاحة حالياً — يُستخدم صوت الجهاز المحلي بدلاً منها.",
      voice_ar_cloud_rate_limit: "بلغ الصوت العربي السحابي حد الاستخدام المجاني المؤقت، ولا يوجد صوت عربي مثبت على هذا الجهاز (لن يُقرأ النص العربي بصوت إنجليزي). انتظر نحو 20 ثانية ثم أعد المحاولة.",
      voice_ar_cloud_timeout: "انتهت مهلة الصوت العربي السحابي، ولا يوجد صوت عربي مثبت على هذا الجهاز (لن يُقرأ النص العربي بصوت إنجليزي). يرجى المحاولة مجدداً.",
      voice_ar_cloud_unavail: "الصوت العربي السحابي غير متاح مؤقتاً، ولا يوجد صوت عربي مثبت على هذا الجهاز (لن يُقرأ النص العربي بصوت إنجليزي). يرجى المحاولة بعد قليل.",
      voice_private_local_only: "يُستخدم صوت الجهاز المحلي لحماية بيانات المزرعة الخاصة من الإرسال الخارجي.",
      voice_private_consent_label: "السماح بإرسال الملخص الصوتي لهذه المزرعة الخاصة إلى خدمة صوت Gemini (اختياري)",
      voice_unavail: "القراءة الصوتية غير مدعومة في هذا المتصفح — يمكنك القراءة أو الكتابة مباشرة.",
      voice_no_ar_voice: "لا يتوفر صوت عربي مثبت على هذا الجهاز؛ لن يُقرأ النص العربي بصوت إنجليزي. يمكنك قراءة الإرشادات أو استخدام الصوت العربي السحابي عند توفره.",
      voice_mic_denied: "تم رفض إذن الميكروفون — يمكنك كتابة سؤالك مباشرة في الحقل أدناه.",
      voice_mic_unavail: "الإدخال الصوتي غير مدعوم في هذا المتصفح — يمكنك الكتابة مباشرة أدناه.",
      voice_mic_nospeech: "لم يتم التقاط صوت — حاول مجدداً أو اكتب سؤالك أدناه.",
      voice_mic_network: "يتطلب التعرف الصوتي اتصالاً بالإنترنت — يمكنك الكتابة مباشرة أدناه.",
      offline_banner_msg:
        "وضع عدم الاتصال: يتم عرض واجهة التطبيق المخزنة مؤقتاً وآخر نتيجة فحص محمّلة؛ الطقس المباشر وحفظ المزارع والمساعد الذكي تتطلب اتصالاً بالإنترنت.",
      badge_offline_cached: "لقطة مخزنة مؤقتاً (دون إنترنت)",
      timeout_err_msg: "انتهت مهلة الاتصال بسبب بطء الشبكة — يرجى الضغط على إعادة المحاولة.",
      pwa_installed_badge: "يعمل كتطبيق مثبّت (وضع مستقل)",
      why_diff_title: "ما الفرق بين أرقام احتياج المياه اليومية؟",
      why_review_low_title: "لماذا يُطلب رأي المختص حتى عندما تبدو الملوحة منخفضة؟",
      glossary_title: "دليل المصطلحات المبسّط",
      tech_expand_title: "ملخص فني قابل للتوسيع",
      risk_low: "مخاطر نموذجية منخفضة",
      risk_moderate: "مخاطر نموذجية متوسطة",
      risk_high: "مخاطر نموذجية مرتفعة",
      risk_insufficient_evidence: "بيانات ناقصة",
      sim_disclaimer:
        "توضيح مفاهيمي فقط: يعرض مخرجات الفحص المستقر لنموذج FAO-29 (40-30-20-10) ونطاقات عدم اليقين المفترضة؛ ليس محاكاة ديناميكية للتربة ولا مستشعرات حية.",
      sim_controls_title: "أدوات التحكم التفاعلية في المزرعة والطقس",
      sim_compare_label: "البديل للمقارنة جنباً إلى جنب",
      sim_mode_robust: "البديل القوي الأقل مائياً (مونت كارلو)",
      sim_mode_feasible: "البديل العكسي / أفضل بديل حتمي",
      sim_mode_s2: "متطلب الغسل المرجعي FAO-29 (S2)",
      sim_pause: "إيقاف / تشغيل الحركة",
      sim_playback_title: "إعادة تشغيل الطقس التاريخي / متعدد الأيام",
      sim_playback_none:
        "لا يوجد أرشيف طقس تاريخي موثق مخزّن حالياً. استخدم شريط ET₀ أو اجلب بيانات Open-Meteo من صفحة مزرعتي.",
      sim_playback_live: "عرض {n} أيام من نموذج الطقس Open-Meteo (CC BY 4.0).",
      sim_playback_hist: "أرشيف الطقس التاريخي الموثق مفعّل ({range} · {attr}).",
      my_farm_onboard: "إعداد مزرعتك بخطوات بسيطة — أدخل بيانات الحقل أو اجلب طقس الظفرة المباشر.",
      weather_fetch_btn: "جلب طقس Open-Meteo المباشر",
      weather_harg_btn: "حساب هارجريفز غير المتصل",
      save_farm_btn: "حفظ التعديلات",
      create_farm_btn: "إنشاء مزرعة جديدة في SQLite",
      delete_farm_btn: "حذف المزرعة المختارة",
      apply_calc_btn: "تحديث الحسابات المباشرة",
      ai_clear_btn: "مسح المحادثة",
      ai_audience_farmer: "إرشادات عملية",
      ai_audience_expert: "تحليل علمي",
      reports_intro: "نزّل تقارير حتمية مدموغة ببصمة SHA-256 للمدخلات ووسوم المصادر والحدود العلمية.",
      dl_farmer_html: "ملخص المزرعة (HTML)",
      dl_farmer_md: "ملخص المزرعة (Markdown)",
      dl_tech_html: "التقرير الفني (HTML)",
      dl_tech_json: "حزمة البيانات (JSON)",
      dl_tech_csv: "جدول المقارنة (CSV)",
      pwa_guide_title: "تثبيت OasisGuard على هاتفك",
      pwa_guide_body:
        "أندرويد (Chrome): القائمة (⋮) ← تثبيت التطبيق / إضافة للشاشة الرئيسية. آيفون (Safari): مشاركة (↑) ← إضافة للشاشة الرئيسية.",
      analytics_frontier: "منحنى المقايضة بين المياه والملوحة (FAO-29: 40-30-20-10)",
      analytics_mc: "الفحص الواعي بعدم اليقين (مونت كارلو متجه — توزيعات فحص غير معايرة)",
      analytics_mi: "ذكاء القياس (حساسية القرار المحسوبة — ليس حساب EVPI رسمياً)",
      analytics_mh: "مقارنة الإنتاج النسبي النظري وفق Maas-Hoffman (فحص فقط — ليس توقع إنتاج)",
      analytics_ref: "مقارنة معادلات الغسل FAO-29 وحدود التنقيط الموضعي",
      analytics_iot: "حدود التعلم الآلي ومعمارية مستشعرات ESP32 المستقبلية",
    },
  };

  const state = {
    lang: localStorage.getItem("og_lang") === "ar" ? "ar" : "en",
    page: "home",
    sourceId: "demo:normal",
    farms: [],
    activeConfig: { ...PRESETS["demo:normal"] },
    weatherMeta: null,
    analysis: null,
    meta: null,
    copilotStatus: null,
    ttsStatus: null,
    ttsAudioEl: null,
    ttsAudioUrl: null,
    ttsBusy: false,
    ttsRequestSeq: 0,
    ttsAbortController: null,
    ttsDemoCache: new Map(),
    ttsAnswerReplayCache: new Map(),
    ttsExternalConsent: false,
    selectedVoice: ["Charon", "Aoede", "Sulafat"].includes(localStorage.getItem("og_tts_voice"))
      ? localStorage.getItem("og_tts_voice")
      : "Charon",
    pumpKwhPerM3: 0.45,
    elecTariffAedPerKwh: 0.30,
    ttsSpeechSeq: 0,
    ttsActiveTargetKey: null,
    ttsActivePhase: "idle",
    lastVoiceDiag: null,
    forecastStatus: null,
    iotContract: null,
    vfState: null,
    simAltMode: "robust_mc",
    simPlaying: true,
    simAnimHandle: null,
    simPlaybackIdx: 0,
    simPlaybackOverride: null,
    histSim: null,
    histSimBusy: false,
    histSimError: null,
    pendingHistSimFocus: false,
    pendingHistSimAutoRun: false,
    analysisSeq: 0,
    analysisAbort: null,
    loadingStage: null,
    unsavedFarmDraft: null,
    vfStateSeq: 0,
    vfStateAbort: null,
    histSimSeq: 0,
    histSimAbort: null,
    demoCsrfToken: null,
    demoSessionPromise: null,
    speechVoices: [],
    isOffline: typeof navigator !== "undefined" ? !navigator.onLine : false,
    voiceNotice: "",
    apiTimeoutMs: 15000,
    mcTargetPct: 85,
    mcSamples: 1000,
    chatAudience: "farmer",
    chatMessages: [],
    chatBusy: false,
    deferredInstallPrompt: null,
    stationSessionId: (() => {
      try {
        const existing = sessionStorage.getItem("og_vfs_session_id");
        if (existing && /^[A-Za-z0-9_-]{8,64}$/.test(existing)) return existing;
        const fresh = `vfs_${Math.random().toString(36).slice(2, 10)}_${Date.now().toString(36)}`;
        sessionStorage.setItem("og_vfs_session_id", fresh);
        return fresh;
      } catch (_) {
        return `vfs_${Math.random().toString(36).slice(2, 10)}`;
      }
    })(),
    vfsState: null,
    vfsBusy: false,
    vfsError: null,
    vfsTimerHandle: null,
    vfsSyncedOverride: null,
    vfsPipelineResult: null,
    vfsStaleAnalysis: null,
    activeSnapshot: null,
  };

  function tr(key, vars) {
    let s = (I18N[state.lang] && I18N[state.lang][key]) || I18N.en[key] || key;
    if (vars) {
      for (const [k, v] of Object.entries(vars)) {
        s = s.replaceAll(`{${k}}`, String(v));
      }
    }
    return s;
  }

  function esc(str) {
    return String(str ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
  }

  function cleanDisplayMath(raw) {
    let s = String(raw ?? "").replace(/\r\n?/g, "\n");
    s = s.replace(/```[a-zA-Z0-9_-]*\n([\s\S]*?)```/g, (_, inner) => inner.trim());
    s = s.replace(/\$\$([\s\S]*?)\$\$/g, (_, inner) => inner.trim());
    s = s.replace(/\\\[([\s\S]*?)\\\]/g, (_, inner) => inner.trim());
    s = s.replace(/\\\(([\s\S]*?)\\\)/g, (_, inner) => inner.trim());
    s = s.replace(/\$(?!\s*\d+(?:[.,]\d+)?\s*(?:$|[\s.,;:!?)]))(?!\s)([^$\n]+?)(?<!\s)\$/g, "$1");
    for (let i = 0; i < 3; i += 1) {
      const next = s.replace(/\\(?:d?frac)\{([^{}]+)\}\{([^{}]+)\}/g, (_, a, b) => `(${a.trim()}) / (${b.trim()})`);
      if (next === s) break;
      s = next;
    }
    for (let i = 0; i < 3; i += 1) {
      const next = s.replace(/\\(?:text|mathrm|mathbf|mathit|textit|textbf|operatorname|mathsf)\{([^{}]*)\}/g, "$1");
      if (next === s) break;
      s = next;
    }
    for (let i = 0; i < 2; i += 1) {
      const next = s.replace(/\\sqrt\{([^{}]+)\}/g, "√($1)");
      if (next === s) break;
      s = next;
    }
    const opRules = [
      [/\\left|\\right|\\big|\\Big|\\bigg|\\Bigg/g, ""],
      [/\\times/g, "×"],
      [/\\cdot/g, "·"],
      [/\\div/g, "÷"],
      [/\\pm/g, "±"],
      [/\\approx/g, "≈"],
      [/\\leq|\\le\b/g, "≤"],
      [/\\geq|\\ge\b/g, "≥"],
      [/\\neq|\\ne\b/g, "≠"],
      [/\\rightarrow|\\to\b/g, "→"],
      [/\\infty/g, "∞"],
      [/\\Delta\b/g, "Δ"],
      [/\\alpha\b/g, "α"],
      [/\\beta\b/g, "β"],
      [/\\theta\b/g, "θ"],
      [/\\%/g, "%"],
      [/\\\\/g, "; "],
      [/\\quad|\\qquad|\\,|\\;|\\:|\\!/g, " "],
      [/\\ /g, " "],
      [/\bET_\{?0\}?\b/g, "ET₀"],
      [/\bET_\{?c\}?\b/g, "ETc"],
      [/\bK_\{?c\}?\b/g, "Kc"],
      [/\bEC_\{?e,ss\}?\b|\bEC_\{?e_ss\}?\b/g, "ECe_ss"],
      [/\bEC_\{?e\}?\b/g, "ECe"],
      [/\bEC_\{?w\}?\b/g, "ECw"],
      [/\bEC_\{?bulk\}?\b/g, "EC_bulk"],
      [/\bE_\{?a\}?\b/g, "Ea"],
      [/\bI_\{?g\}?\b/g, "Ig"],
      [/\bI_\{?n\}?\b/g, "In"],
      [/\bm\^\{?3\}?\b/g, "m³"],
      [/\bm\^\{?2\}?\b/g, "m²"],
      [/_\{([^{}]+)\}/g, "_$1"],
      [/\^\{2\}/g, "²"],
      [/\^\{3\}/g, "³"],
      [/\^\{([^{}]+)\}/g, "^$1"],
      [/\*{3}([^*\n]+?)\*{3}/g, "**$1**"],
    ];
    for (const [pat, rep] of opRules) s = s.replace(pat, rep);
    return s;
  }

  function renderSafeMarkdown(raw) {
    // Convert any raw LaTeX first, then strictly escape ALL HTML entities so untrusted tags/scripts can never execute.
    const safe = esc(cleanDisplayMath(raw));
    const isolateEquations = (htmlLine) =>
      htmlLine.replace(
        /\b((?:ETc\s*=\s*Kc\s*[×*]\s*ET(?:₀|0)(?:\s*=\s*[0-9.,]+\s*(?:mm\/day|مم\/يوم))?)|(?:Ig\s*=\s*In\s*\/\s*(?:\(\s*Ea\s*[×*]\s*\(\s*1\s*[−-]\s*LR\s*\)\s*\)|Ea))|(?:ECe(?:_ss)?\s*=\s*0\.2\s*[×*]\s*ECw\s*[×*]\s*\(\s*1\s*\+\s*1\/LF\s*\))|(?:(?:ETc|ET₀|Ig|In|ECe_ss|ECe|ECw|LF|LR|Kc)\s*(?:=|≤|≥|≈)\s*[0-9.,]+(?:\s*(?:dS\/m|mm\/day|L\/day|L\/palm\/day|%|مم\/يوم))?))/g,
        (match) => `<span class="math-inline" dir="ltr">${match.trim()}</span>`
      );
    const applyInline = (line) =>
      isolateEquations(
        line
          .replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>')
          .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
          .replace(/`([^`\n]+)`/g, "<code>$1</code>")
          .replace(/\*\*([^*\n]+?)\*\*/g, "<strong>$1</strong>")
          .replace(/__([^_\n]+?)__/g, "<strong>$1</strong>")
          .replace(/~~([^~\n]+?)~~/g, "<del>$1</del>")
          .replace(/(^|[\s(])\*([^*\n]+?)\*(?=[\s).,;:!?،؛]|$)/g, "$1<em>$2</em>")
          .replace(/(^|[\s(])_([^_\n]+?)_(?=[\s).,;:!?،؛]|$)/g, "$1<em>$2</em>")
          .replace(/\*\*/g, "")
      );

    const lines = safe.split("\n");
    const out = [];
    let listTag = null;
    let paraBuf = [];
    let quoteBuf = [];

    const flushPara = () => {
      if (!paraBuf.length) return;
      out.push(`<p>${paraBuf.map(applyInline).join("<br>")}</p>`);
      paraBuf = [];
    };
    const flushQuote = () => {
      if (!quoteBuf.length) return;
      out.push(`<blockquote class="chat-quote">${quoteBuf.map(applyInline).join("<br>")}</blockquote>`);
      quoteBuf = [];
    };
    const closeList = () => {
      if (!listTag) return;
      out.push(`</${listTag}>`);
      listTag = null;
    };

    for (const rawLine of lines) {
      const trimmed = rawLine.trim();
      if (!trimmed) {
        flushPara();
        flushQuote();
        closeList();
        continue;
      }
      if (/^([-*_])\1{2,}$/.test(trimmed)) {
        flushPara();
        flushQuote();
        closeList();
        out.push('<hr class="chat-hr" />');
        continue;
      }
      const hMatch = trimmed.match(/^#{1,6}\s+(.+)$/);
      if (hMatch) {
        flushPara();
        flushQuote();
        closeList();
        out.push(`<h4 class="chat-md-h">${applyInline(hMatch[1])}</h4>`);
        continue;
      }
      if (trimmed.startsWith("&gt;")) {
        flushPara();
        closeList();
        quoteBuf.push(trimmed.replace(/^&gt;\s?/, ""));
        continue;
      }
      const ulMatch = trimmed.match(/^[-*•]\s+(.+)$/);
      if (ulMatch) {
        flushPara();
        flushQuote();
        if (listTag !== "ul") {
          closeList();
          listTag = "ul";
          out.push('<ul class="chat-list">');
        }
        out.push(`<li>${applyInline(ulMatch[1])}</li>`);
        continue;
      }
      const olMatch = trimmed.match(/^\d+\.\s+(.+)$/);
      if (olMatch) {
        flushPara();
        flushQuote();
        if (listTag !== "ol") {
          closeList();
          listTag = "ol";
          out.push('<ol class="chat-list">');
        }
        out.push(`<li>${applyInline(olMatch[1])}</li>`);
        continue;
      }
      flushQuote();
      closeList();
      paraBuf.push(trimmed);
    }
    flushPara();
    flushQuote();
    closeList();
    return out.join("");
  }

  function fmtNum(v, maxFrac = 0) {
    if (v === null || v === undefined || Number.isNaN(Number(v))) return "—";
    return Number(v).toLocaleString("en-US", { maximumFractionDigits: maxFrac });
  }

  /* ===================== NATURAL DEVICE VOICE SYNTHESIS (ZERO PAID API) ===================== */
  function refreshSpeechVoices() {
    if (typeof window === "undefined" || !("speechSynthesis" in window) || !window.speechSynthesis.getVoices) {
      return [];
    }
    try {
      const list = window.speechSynthesis.getVoices() || [];
      if (list.length) state.speechVoices = list;
      return state.speechVoices;
    } catch (_) {
      return [];
    }
  }

  function selectBestVoice(lang) {
    const voices = refreshSpeechVoices();
    const isAr = lang === "ar";
    const prefix = isAr ? "ar" : "en";
    const matches = voices.filter((v) => String(v.lang || "").toLowerCase().startsWith(prefix));
    if (!matches.length) return null;

    const scoreVoice = (v) => {
      const name = String(v.name || "").toLowerCase();
      const vLang = String(v.lang || "").toLowerCase();
      let s = 0;
      if (isAr) {
        if (vLang === "ar-ae") s += 55;
        else if (/^ar-(sa|qa|kw|bh|om)/.test(vLang)) s += 42;
        else if (vLang === "ar-eg" || vLang === "ar-001" || vLang === "ar") s += 25;
        // Prioritize natural female Arabic voices first, falling back to natural male voices only if none available
        if (/(fatima|zariyah|salma|amal|noura|laila|layla|mariam|hoda|amina|rana|lana|samira|female)/.test(name)) s += 75;
        else if (/(hamdan|hamed|shakir|majed|maged|tarik)/.test(name)) s += 20;
      } else {
        if (vLang === "en-us" || vLang === "en-gb") s += 35;
        else if (vLang === "en-au" || vLang === "en-ca") s += 25;
        // Prioritize natural female English voices first, falling back to natural male voices only if none available
        if (/(aria|jenny|sonia|samantha|ava|emma|libby|allison|michelle|clara|natasha|serena|karen|moira|tessa|victoria|zira|susan|hazel|google uk english female|google us english|female)/.test(name)) {
          s += 70;
        } else if (/(guy|daniel|ryan|brian|andrew)/.test(name)) {
          s += 20;
        }
      }
      if (/(natural|neural|online|enhanced|premium|wavenet|studio)/.test(name)) s += 55;
      if (/google/.test(name)) s += 25;
      if (/(espeak|festival|compact|fred|albert|zarvox)/.test(name)) s -= 60;
      if (v.default) s += 5;
      if (v.localService) s += 3;
      return s;
    };

    const ranked = matches.slice().sort((a, b) => scoreVoice(b) - scoreVoice(a));
    return ranked[0] || null;
  }

  function expandScientificTextForSpeech(raw, lang) {
    const isAr = lang === "ar";
    let s = cleanDisplayMath(raw);
    // Strip Markdown, links, bullets, code ticks, emojis, and UI symbols while preserving natural pauses
    s = s
      .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
      .replace(/[`*#]+/g, "")
      .replace(/(?:^|\s)>\s*/gm, " ")
      .replace(/^\s*[-•]\s+/gm, "")
      .replace(/^\s*\d+\.\s+/gm, "")
      .replace(/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/gu, " ")
      .replace(/\n{2,}/g, ". ")
      .replace(/\n+/g, ". ");

    // Context-aware expansion of mathematical symbol "In" (net irrigation requirement) BEFORE unit expansion
    // so ordinary English prepositions ("In Al Dhafra", "In 2025", "In this scenario") are never expanded.
    const inLabel = isAr ? "صافي احتياج الري" : "net irrigation requirement";
    s = s
      .replace(/\bIn\b(?=\s*(?:[=≈≤≥<>\/×*+−-]|:\s*\d|\((?:mm|L|m³|مم|لتر)))/g, inLabel)
      .replace(/([=≈≤≥<>\/×*+−-]\s*)\bIn\b/g, `$1${inLabel}`)
      .replace(/\(\s*In\s*\)/g, `(${inLabel})`);

    const rules = isAr
      ? [
        [/\bECe_ss\b/g, "ملوحة التربة النموذجية"],
        [/\bECe\b/g, "ملوحة التربة"],
        [/\bECw\b/g, "ملوحة مياه الري"],
        [/\bEC_bulk\b/g, "القراءة الخام لمستشعر ملوحة التربة"],
        [/\bET(?:₀|0\b)/g, "التبخر والنتح المرجعي"],
        [/\bETc\b/g, "الاحتياج المائي للمحصول"],
        [/\bdS\/m\b/g, "ديسي سيمنز لكل متر"],
        [/\bL\/palm\/day\b/g, "لتر لكل نخلة يومياً"],
        [/\bL\/palm\b/g, "لتر لكل نخلة"],
        [/\bL\/day\b|\bL\/d\b|لتر\/يوم/g, "لتر يومياً"],
        [/\bmm\/day\b|\bmm\/d\b|مم\/يوم/g, "مليمتر يومياً"],
        [/m³\/year|m³\/yr|م³\/سنة/g, "متر مكعب سنوياً"],
        [/m³|م³/g, "متر مكعب"],
        [/m²|م²/g, "متر مربع"],
        [/\bLF\b/g, "نسبة الغسيل"],
        [/\bLR\b/g, "متطلب الغسيل"],
        [/\bKc\b/g, "معامل المحصول"],
        [/\bEa\b/g, "كفاءة تطبيق الري"],
        [/\bIg\b/g, "إجمالي عمق الري"],
        [/\bFAO-56\b/g, "منظمة الأغذية والزراعة ستة وخمسون"],
        [/\bFAO-29\b/g, "منظمة الأغذية والزراعة تسعة وعشرون"],
        [/\bS2_target\b/g, "بديل الغسيل المستهدف"],
        [/\bS0\b/g, "الجدول المرجعي الحالي"],
        [/\bS1\b/g, "بديل احتياج المحصول فقط"],
        [/\bS2\b/g, "بديل الغسيل المرجعي"],
        [/\bOasisGuard\b/g, "أويسس جارد"],
      ]
      : [
        [/\bECe_ss\b/g, "modeled soil salinity"],
        [/\bECe\b/g, "soil salinity"],
        [/\bECw\b/g, "irrigation water salinity"],
        [/\bEC_bulk\b/g, "raw bulk soil sensor conductivity"],
        [/\bET(?:₀|0\b)/g, "reference evapotranspiration"],
        [/\bETc\b/g, "crop water demand"],
        [/\bdS\/m\b/g, "deci-siemens per meter"],
        [/\bL\/palm\/day\b/g, "litres per palm per day"],
        [/\bL\/palm\b/g, "litres per palm"],
        [/\bL\/day\b|\bL\/d\b/g, "litres per day"],
        [/\bmm\/day\b|\bmm\/d\b/g, "millimeters per day"],
        [/m³\/year|m³\/yr/g, "cubic meters per year"],
        [/m³/g, "cubic meters"],
        [/m²/g, "square meters"],
        [/\bLF\b/g, "leaching fraction"],
        [/\bLR\b/g, "leaching requirement"],
        [/\bKc\b/g, "crop coefficient"],
        [/\bEa\b/g, "application efficiency"],
        [/\bIg\b/g, "gross irrigation depth"],
        [/\bFAO-56\b/g, "F A O 56"],
        [/\bFAO-29\b/g, "F A O 29"],
        [/\bp05[–-]p95\b/gi, "5th to 95th percentile range"],
        [/\bp50\b/gi, "median"],
        [/\bp95\b/gi, "95th percentile"],
        [/\bS2_target\b/g, "target leaching schedule"],
        [/\bS0\b/g, "current baseline schedule"],
        [/\bS1\b/g, "crop-only schedule"],
        [/\bS2\b/g, "reference leaching schedule"],
        [/\bOasisGuard\b/g, "Oasis Guard"],
      ];

    for (const [pat, rep] of rules) {
      s = s.replace(pat, rep);
    }

    return s
      .replace(/\b(modeled|soil)\s+\1\b/gi, "$1")
      .replace(/\bsoil\s+modeled\s+soil\b/gi, "modeled soil")
      .replace(/(ملوحة\s+التربة)(?:\s+النموذجية)?\s+\1/g, "$1")
      .replace(/التربة\s+ملوحة\s+التربة/g, "ملوحة التربة")
      .replace(/\s*[·|]\s*/g, isAr ? "، " : ", ")
      .replace(/\s*—\s*/g, isAr ? "، " : ", ")
      .replace(/\(\s*\)/g, "")
      .replace(/\.{2,}/g, ".")
      .replace(/\s+([.,،؛:!?])/g, "$1")
      .replace(/\s{2,}/g, " ")
      .trim();
  }

  function buildAssistantSpeechSummary(raw, lang) {
    const cleaned = expandScientificTextForSpeech(raw, lang);
    if (cleaned.length <= 560) return cleaned;

    // Condense long technical replies into a concise conversational summary while NEVER omitting safety/review warnings
    const sentences = cleaned
      .split(/(?<=[.!?؟])\s+/)
      .map((x) => x.trim())
      .filter(Boolean);
    if (sentences.length <= 3) return cleaned;

    const safetyRe =
      lang === "ar"
        ? /(مختص|استشاري|مراجعة|تحذير|محجوب|نموذجي|إرشادي|ملاحظة مهمة|لا تخفض|ملوحة مرتفعة|الصرف)/
        : /(specialist|agronom|withheld|do not reduce|high.*salt|drainage|important note|advisory|not verified|not field|limitation|confirm)/i;

    const core = sentences.slice(0, 2);
    const safety = sentences.slice(2).filter((st) => safetyRe.test(st));
    const chosen = core.slice();
    for (const st of safety) {
      if (!chosen.includes(st) && chosen.join(" ").length + st.length < 680) {
        chosen.push(st);
      }
    }
    if (!safety.length) {
      chosen.push(
        lang === "ar"
          ? "هذه تقديرات نموذجية إرشادية وليست قياسات ميدانية موثقة، ويرجى مراجعة المختص قبل تغيير جدول الري."
          : "Note that these are modeled advisory estimates, not verified field measurements, and specialist review is recommended before changing irrigation."
      );
    }
    return chosen.join(" ");
  }

  function buildHomeSpokenSummary({ farmName, cropL, perPalmL, baseL, riskLabel, cautionTitle, topCheckTitle, lang }) {
    const isAr = lang === "ar";
    const parts = isAr
      ? [
        `مرحباً، إليك نظرة سريعة على حالة مزرعة ${farmName} اليوم.`,
        `يُقدّر احتياج النخيل اليومي بنحو ${fmtNum(cropL, 0)} لتر يومياً، أي حوالي ${fmtNum(perPalmL, 0)} لتر لكل نخلة، مقارنة بالري الحالي البالغ ${fmtNum(baseL, 0)} لتر يومياً.`,
        `وبالنسبة للملوحة النموذجية، فالحالة الحالية هي: ${riskLabel}.`,
        `${cautionTitle}.`,
        topCheckTitle ? `أهم خطوة ميدانية مفيدة تالياً هي: ${topCheckTitle}.` : "",
        "وتذكّر أن هذه تقديرات نموذجية إرشادية وليست قياسات ميدانية أو وفورات مياه موثقة، ويلزم تأكيد ملوحة التربة والصرف مع مختص قبل خفض الري.",
      ]
      : [
        `Here is a quick check-in on ${farmName} today.`,
        `Your palms' estimated crop water need is ${fmtNum(cropL, 0)} litres per day in total, or about ${fmtNum(perPalmL, 0)} litres per palm, compared with current watering of ${fmtNum(baseL, 0)} litres per day.`,
        `On salt balance, the modeled status is ${riskLabel}.`,
        `${cautionTitle}.`,
        topCheckTitle ? `For your most helpful next step, consider checking ${topCheckTitle}.` : "",
        "Just keep in mind that these are modeled advisory estimates, not verified field measurements or sensor readings, and specialist confirmation is required before reducing irrigation.",
      ];
    return expandScientificTextForSpeech(parts.filter(Boolean).join(" "), lang);
  }

  function recordVoiceDiag(entry) {
    const safe = {
      stage: String(entry.stage || "unknown"),
      code: String(entry.code || "ok"),
      lang: state.lang,
      tts_ready: Boolean(state.ttsStatus && state.ttsStatus.ready),
      voices_count: refreshSpeechVoices().length,
      correlation_id: entry.correlation_id || null,
    };
    state.lastVoiceDiag = safe;
    if (typeof window !== "undefined") {
      window.__oasisguardVoiceDiag = safe;
    }
    return safe;
  }

  function syncTtsButtonsUI() {
    document.querySelectorAll("[data-tts-key]").forEach((btn) => {
      const key = btn.getAttribute("data-tts-key");
      const idleLabel = btn.getAttribute("data-tts-idle-label") || btn.textContent;
      if (key && key === state.ttsActiveTargetKey && state.ttsActivePhase === "loading") {
        btn.textContent = `⏳ ${tr("voice_preparing")}`;
        btn.setAttribute("data-tts-state", "loading");
        btn.setAttribute("aria-pressed", "true");
        btn.disabled = true;
      } else if (key && key === state.ttsActiveTargetKey && state.ttsActivePhase === "playing") {
        btn.textContent = `⏹ ${tr("voice_stop")}`;
        btn.setAttribute("data-tts-state", "playing");
        btn.setAttribute("aria-pressed", "true");
        btn.disabled = false;
      } else if (key && key === state.ttsActiveTargetKey && state.ttsActivePhase === "autoplay_blocked") {
        btn.textContent = `▶ ${tr("voice_tap_to_play")}`;
        btn.setAttribute("data-tts-state", "autoplay_blocked");
        btn.setAttribute("aria-pressed", "false");
        btn.disabled = false;
      } else {
        btn.textContent = idleLabel;
        btn.setAttribute("data-tts-state", "idle");
        btn.setAttribute("aria-pressed", "false");
        if (btn.dataset.ttsUnavailable !== "true") {
          btn.disabled = false;
        }
      }
    });
  }

  function stopSpeaking() {
    state.ttsSpeechSeq += 1;
    state.ttsRequestSeq += 1;
    if (state.ttsAbortController) {
      try {
        state.ttsAbortController.abort();
      } catch (_) { }
      state.ttsAbortController = null;
    }
    state.ttsBusy = false;
    state.ttsActiveTargetKey = null;
    state.ttsActivePhase = "idle";
    if (state.ttsAudioEl) {
      try {
        state.ttsAudioEl.pause();
        state.ttsAudioEl.currentTime = 0;
      } catch (_) { }
      state.ttsAudioEl = null;
    }
    if (state.ttsAudioUrl) {
      try {
        URL.revokeObjectURL(state.ttsAudioUrl);
      } catch (_) { }
      state.ttsAudioUrl = null;
    }
    syncTtsButtonsUI();
    document.querySelectorAll("#home-voice-status, #chat-voice-status").forEach((el) => {
      if (el.dataset && el.dataset.voiceState === "playing") {
        el.textContent = "";
        el.hidden = true;
        delete el.dataset.voiceState;
      }
    });
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      try {
        window.speechSynthesis.cancel();
      } catch (_) { }
    }
  }

  function isSyntheticVoiceSource() {
    return Boolean(state.sourceId && state.sourceId.startsWith("demo:") && state.activeConfig.origin === "synthetic_demonstration");
  }

  function togglePauseAudio(pauseBtn) {
    if (state.ttsAudioEl) {
      if (state.ttsAudioEl.paused) {
        state.ttsAudioEl.play().catch(() => { });
        if (pauseBtn) pauseBtn.textContent = `⏸ ${tr("voice_pause")}`;
      } else {
        state.ttsAudioEl.pause();
        if (pauseBtn) pauseBtn.textContent = `▶ ${tr("voice_resume")}`;
      }
      return;
    }
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      try {
        if (window.speechSynthesis.paused) {
          window.speechSynthesis.resume();
          if (pauseBtn) pauseBtn.textContent = `⏸ ${tr("voice_pause")}`;
        } else if (window.speechSynthesis.speaking) {
          window.speechSynthesis.pause();
          if (pauseBtn) pauseBtn.textContent = `▶ ${tr("voice_resume")}`;
        }
      } catch (_) { }
    }
  }

  function base64ToBlobUrl(b64, mimeType) {
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i += 1) bytes[i] = bin.charCodeAt(i);
    const blob = new Blob([bytes], { type: mimeType || "audio/wav" });
    return URL.createObjectURL(blob);
  }

  const DEFAULT_TTS_VOICES = [
    { id: "Charon", label_en: "Charon — Calm, informative advisor", label_ar: "شارون — مستشار هادئ وواضح" },
    { id: "Aoede", label_en: "Aoede — Warm, expressive advisor", label_ar: "آويدي — مستشارة دافئة ومعبّرة" },
    { id: "Sulafat", label_en: "Sulafat — Warm, reassuring advisor", label_ar: "سلافات — مستشارة دافئة ومطمئنة" },
  ];

  function getVoiceCatalog() {
    const remote = state.ttsStatus && Array.isArray(state.ttsStatus.available_voices) ? state.ttsStatus.available_voices : null;
    return remote && remote.length ? remote : DEFAULT_TTS_VOICES;
  }

  function renderVoiceOptionsHtml() {
    const isAr = state.lang === "ar";
    return getVoiceCatalog()
      .map((v) => {
        const lbl = isAr ? v.label_ar || v.id : v.label_en || v.id;
        return `<option value="${esc(v.id)}" ${state.selectedVoice === v.id ? "selected" : ""}>${esc(lbl)}</option>`;
      })
      .join("");
  }

  function setSelectedVoice(voiceId) {
    if (!["Charon", "Aoede", "Sulafat"].includes(voiceId)) return;
    if (state.selectedVoice !== voiceId) {
      stopSpeaking();
    }
    state.selectedVoice = voiceId;
    try {
      localStorage.setItem("og_tts_voice", voiceId);
    } catch (_) { }
  }

  function createPrimedAudio() {
    try {
      const a = new Audio();
      a.playsInline = true;
      a.preload = "auto";
      return a;
    } catch (_) {
      return null;
    }
  }

  function playGeminiAudio({ b64, mimeType, statusEl, targetKey, statusMessage, primedAudio, onFallback }) {
    stopSpeaking();
    try {
      const url = base64ToBlobUrl(b64, mimeType || "audio/wav");
      let audio = primedAudio;
      if (audio) {
        audio.src = url;
      } else {
        audio = new Audio(url);
      }
      audio.playsInline = true;
      state.ttsAudioEl = audio;
      state.ttsAudioUrl = url;
      state.ttsActiveTargetKey = targetKey || null;
      state.ttsActivePhase = "playing";
      syncTtsButtonsUI();
      if (statusEl && statusMessage) {
        statusEl.textContent = statusMessage;
        statusEl.dataset.voiceState = "playing";
        statusEl.hidden = false;
      }
      audio.onended = () => {
        if (state.ttsAudioEl === audio) {
          stopSpeaking();
        }
      };
      audio.onerror = () => {
        if (state.ttsAudioEl === audio) {
          recordVoiceDiag({ stage: "gemini_audio", code: "audio_decode_error" });
          stopSpeaking();
          if (onFallback) onFallback();
        }
      };
      const playPromise = audio.play();
      if (playPromise && typeof playPromise.catch === "function") {
        playPromise.catch((err) => {
          if (state.ttsAudioEl !== audio) return;
          const errName = String((err && err.name) || "");
          const errMsg = String((err && err.message) || "");
          if (errName === "NotAllowedError" || /notallowed|gesture|autoplay/i.test(errMsg)) {
            recordVoiceDiag({ stage: "gemini_audio", code: "autoplay_blocked" });
            state.ttsActiveTargetKey = targetKey || null;
            state.ttsActivePhase = "autoplay_blocked";
            syncTtsButtonsUI();
            if (statusEl) {
              statusEl.textContent = tr("voice_autoplay_ready");
              statusEl.hidden = false;
            }
            return;
          }
          recordVoiceDiag({ stage: "gemini_audio", code: errName || "audio_play_error" });
          stopSpeaking();
          if (onFallback) onFallback();
        });
      }
      recordVoiceDiag({ stage: "gemini_audio", code: "playing" });
      return true;
    } catch (_) {
      stopSpeaking();
      if (onFallback) onFallback();
      return false;
    }
  }

  function voiceDisplayName(voiceId) {
    const isAr = state.lang === "ar";
    const mapAr = { Charon: "شارون", Aoede: "آويدي", Sulafat: "سلافات" };
    return isAr ? mapAr[voiceId] || voiceId : voiceId;
  }

  function applyCloudFallbackNotice({ ok, targetLang, statusEl, fallbackCategory, fallbackReason }) {
    if (!statusEl) return;
    const cat = String(fallbackCategory || "");
    const reason = String(fallbackReason || "");
    if (!ok) {
      // Strictly never use English voice for Arabic; explain the ACTUAL cloud failure category when cloud TTS fell back
      if (targetLang === "ar") {
        if (cat === "quota_exceeded" || /429|rate\s*limit|quota/i.test(reason)) {
          statusEl.textContent = tr("voice_ar_cloud_rate_limit");
        } else if (cat === "timeout" || /timed\s*out|timeout/i.test(reason)) {
          statusEl.textContent = tr("voice_ar_cloud_timeout");
        } else if (cat && cat !== "tts_disabled" && cat !== "private_farm_consent_required") {
          statusEl.textContent = tr("voice_ar_cloud_unavail");
        }
        statusEl.hidden = false;
      }
      return;
    }
    if (reason === "private_farm_consent_required" || cat === "private_farm_consent_required") {
      statusEl.textContent = tr("voice_private_local_only");
    } else if (cat === "quota_exceeded" || /429|rate\s*limit|quota/i.test(reason)) {
      statusEl.textContent = tr("voice_fallback_rate_limit");
    } else if (cat === "timeout" || /timed\s*out|timeout/i.test(reason)) {
      statusEl.textContent = tr("voice_fallback_timeout");
    } else if (reason && reason !== "tts_disabled_by_config") {
      statusEl.textContent = tr("voice_fallback_browser");
    }
    if (statusEl.textContent) statusEl.hidden = false;
  }

  async function speakWithOptionalGemini({ text, lang, statusEl, triggerBtn, targetKey, contentKind, replayKey }) {
    const resolvedTargetKey = targetKey || triggerBtn?.getAttribute("data-tts-key") || null;
    if (resolvedTargetKey && state.ttsActiveTargetKey === resolvedTargetKey && state.ttsActivePhase === "playing") {
      stopSpeaking();
      return false;
    }
    if (resolvedTargetKey && state.ttsActiveTargetKey === resolvedTargetKey && state.ttsActivePhase === "autoplay_blocked" && state.ttsAudioEl) {
      state.ttsActivePhase = "playing";
      syncTtsButtonsUI();
      state.ttsAudioEl.play().catch(() => stopSpeaking());
      return true;
    }
    const targetLang = lang === "ar" ? "ar" : "en";
    const spoken = expandScientificTextForSpeech(text, targetLang);
    if (!spoken) return false;

    const sourceKind = isSyntheticVoiceSource() ? "synthetic_demo" : "private_farm";
    const resolvedContentKind = contentKind || (sourceKind === "synthetic_demo" ? "demo_summary" : "dynamic_answer");
    const geminiReady = Boolean(state.ttsStatus && state.ttsStatus.ready && !state.isOffline);
    const allowedByPrivacy = sourceKind === "synthetic_demo" || state.ttsExternalConsent;

    if (!geminiReady || !allowedByPrivacy) {
      const ok = speakNaturally(spoken, targetLang, statusEl, resolvedTargetKey);
      if (geminiReady && sourceKind === "private_farm" && !state.ttsExternalConsent && statusEl) {
        statusEl.textContent = tr("voice_private_local_only");
        statusEl.hidden = false;
      }
      return ok;
    }

    const voiceName = state.selectedVoice || "Charon";
    const voiceLabel = voiceDisplayName(voiceName);
    const ttsCacheVer = (state.ttsStatus && state.ttsStatus.cache_schema_version) || "v3-clean-in-math";

    // 1. Dynamic AI Assistant answers NEVER read from the demo cache; only exact per-message replays reuse their own clip
    if (resolvedContentKind === "dynamic_answer" && replayKey) {
      const fullReplayKey = `${ttsCacheVer}|${replayKey}|${targetLang}|${voiceName}|${spoken}`;
      if (state.ttsAnswerReplayCache.has(fullReplayKey)) {
        const replayed = state.ttsAnswerReplayCache.get(fullReplayKey);
        return playGeminiAudio({
          b64: replayed.audio_base64,
          mimeType: replayed.mime_type,
          statusEl,
          targetKey: resolvedTargetKey,
          statusMessage: tr("voice_playing_answer_replay", { voice: voiceLabel }),
          onFallback: () => speakNaturally(spoken, targetLang, statusEl, resolvedTargetKey),
        });
      }
    }

    // 2. Fixed synthetic demo summaries may reuse their exact scoped demo cache entry
    const demoCacheKey =
      sourceKind === "synthetic_demo" && resolvedContentKind === "demo_summary"
        ? `${ttsCacheVer}|demo_summary|${targetLang}|${voiceName}|${spoken}`
        : null;
    if (demoCacheKey && state.ttsDemoCache.has(demoCacheKey)) {
      const cached = state.ttsDemoCache.get(demoCacheKey);
      return playGeminiAudio({
        b64: cached.audio_base64,
        mimeType: cached.mime_type,
        statusEl,
        targetKey: resolvedTargetKey,
        statusMessage: tr("voice_playing_gemini_cached", { voice: voiceLabel }),
        onFallback: () => speakNaturally(spoken, targetLang, statusEl, resolvedTargetKey),
      });
    }

    // Abort any prior in-flight TTS request cleanly so rapid switching never plays stale audio or deadlocks
    stopSpeaking();
    const myReqSeq = state.ttsRequestSeq;
    const controller = typeof AbortController !== "undefined" ? new AbortController() : null;
    state.ttsAbortController = controller;
    state.ttsBusy = true;
    state.ttsActiveTargetKey = resolvedTargetKey;
    state.ttsActivePhase = "loading";
    syncTtsButtonsUI();
    const primedAudio = createPrimedAudio();
    if (statusEl) {
      statusEl.textContent = tr("voice_generating");
      statusEl.hidden = false;
    }

    try {
      const resp = await apiJson("/tts/synthesize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: spoken,
          lang: targetLang,
          voice_name: voiceName,
          source_kind: sourceKind,
          content_kind: resolvedContentKind,
          external_tts_consent: state.ttsExternalConsent,
        }),
        timeoutMs: 42000,
        signal: controller ? controller.signal : undefined,
      });
      if (myReqSeq !== state.ttsRequestSeq) return false;
      if (resp && resp.mode_used === "gemini_tts" && resp.audio_base64) {
        if (demoCacheKey) {
          if (state.ttsDemoCache.size >= 24) {
            const firstKey = state.ttsDemoCache.keys().next().value;
            if (firstKey !== undefined) state.ttsDemoCache.delete(firstKey);
          }
          state.ttsDemoCache.set(demoCacheKey, {
            audio_base64: resp.audio_base64,
            mime_type: resp.mime_type || "audio/wav",
          });
        } else if (resolvedContentKind === "dynamic_answer" && replayKey) {
          if (state.ttsAnswerReplayCache.size >= 16) {
            const firstKey = state.ttsAnswerReplayCache.keys().next().value;
            if (firstKey !== undefined) state.ttsAnswerReplayCache.delete(firstKey);
          }
          state.ttsAnswerReplayCache.set(`${ttsCacheVer}|${replayKey}|${targetLang}|${voiceName}|${spoken}`, {
            audio_base64: resp.audio_base64,
            mime_type: resp.mime_type || "audio/wav",
          });
        }
        const isCachedDemo = resp.audio_origin === "cached_demo_audio" || Boolean(resp.cached);
        const playMsg = isCachedDemo
          ? tr("voice_playing_gemini_cached", { voice: voiceLabel })
          : tr("voice_playing_gemini", { voice: voiceLabel });
        return playGeminiAudio({
          b64: resp.audio_base64,
          mimeType: resp.mime_type || "audio/wav",
          statusEl,
          targetKey: resolvedTargetKey,
          primedAudio,
          statusMessage: playMsg,
          onFallback: () => speakNaturally(spoken, targetLang, statusEl, resolvedTargetKey),
        });
      }
      // Structured server-side browser fallback (disabled / consent / quota / timeout / upstream error)
      const ok = speakNaturally(spoken, targetLang, statusEl, resolvedTargetKey);
      applyCloudFallbackNotice({
        ok,
        targetLang,
        statusEl,
        fallbackCategory: resp && resp.fallback_category,
        fallbackReason: resp && resp.fallback_reason,
      });
      return ok;
    } catch (err) {
      if ((err && err.isSuperseded) || myReqSeq !== state.ttsRequestSeq) return false;
      const msg = String((err && err.message) || "");
      const ok = speakNaturally(spoken, targetLang, statusEl, resolvedTargetKey);
      const isRateLimited = msg.includes("429") || /rate\s*limit/i.test(msg);
      const isTimeout = /timed\s*out|timeout/i.test(msg);
      applyCloudFallbackNotice({
        ok,
        targetLang,
        statusEl,
        fallbackCategory: isRateLimited ? "quota_exceeded" : isTimeout ? "timeout" : "provider_error",
        fallbackReason: msg,
      });
      return ok;
    } finally {
      if (state.ttsAbortController === controller) {
        state.ttsAbortController = null;
      }
      if (myReqSeq === state.ttsRequestSeq) {
        state.ttsBusy = false;
        if (state.ttsActivePhase === "loading") {
          state.ttsActiveTargetKey = null;
          state.ttsActivePhase = "idle";
          syncTtsButtonsUI();
        }
      }
    }
  }

  async function previewSelectedVoice({ lang, statusEl, triggerBtn, targetKey }) {
    const resolvedTargetKey = targetKey || triggerBtn?.getAttribute("data-tts-key") || null;
    if (resolvedTargetKey && state.ttsActiveTargetKey === resolvedTargetKey && state.ttsActivePhase === "playing") {
      stopSpeaking();
      return false;
    }
    if (resolvedTargetKey && state.ttsActiveTargetKey === resolvedTargetKey && state.ttsActivePhase === "autoplay_blocked" && state.ttsAudioEl) {
      state.ttsActivePhase = "playing";
      syncTtsButtonsUI();
      state.ttsAudioEl.play().catch(() => stopSpeaking());
      return true;
    }
    const targetLang = lang === "ar" ? "ar" : "en";
    const voiceName = state.selectedVoice || "Charon";
    const voiceLabel = voiceDisplayName(voiceName);
    const fallbackText =
      targetLang === "ar"
        ? "مرحباً بك في أويسس جارد. احتياج النخيل اليومي في العرض التجريبي 6,353 لتر يومياً لخمسين نخلة، وهي تقديرات نموذجية إرشادية تتطلب مراجعة مختص قبل تعديل الري."
        : "Hello from OasisGuard. Today's demo crop water need is 6,353 litres per day for 50 date palms—modeled advisory estimates that require specialist review before changing irrigation.";

    const geminiReady = Boolean(state.ttsStatus && state.ttsStatus.ready && !state.isOffline);
    if (!geminiReady) {
      return speakNaturally(fallbackText, targetLang, statusEl, resolvedTargetKey);
    }

    const ttsCacheVer = (state.ttsStatus && state.ttsStatus.cache_schema_version) || "v3-clean-in-math";
    const previewCacheKey = `${ttsCacheVer}|preview|${targetLang}|${voiceName}`;
    if (state.ttsDemoCache.has(previewCacheKey)) {
      const cached = state.ttsDemoCache.get(previewCacheKey);
      return playGeminiAudio({
        b64: cached.audio_base64,
        mimeType: cached.mime_type,
        statusEl,
        targetKey: resolvedTargetKey,
        statusMessage: tr("voice_playing_preview_cached", { voice: voiceLabel }),
        onFallback: () => speakNaturally(fallbackText, targetLang, statusEl, resolvedTargetKey),
      });
    }

    stopSpeaking();
    const myReqSeq = state.ttsRequestSeq;
    const controller = typeof AbortController !== "undefined" ? new AbortController() : null;
    state.ttsAbortController = controller;
    state.ttsBusy = true;
    state.ttsActiveTargetKey = resolvedTargetKey;
    state.ttsActivePhase = "loading";
    syncTtsButtonsUI();
    const primedAudio = createPrimedAudio();
    if (statusEl) {
      statusEl.textContent = tr("voice_generating");
      statusEl.hidden = false;
    }

    try {
      const resp = await apiJson("/tts/preview", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ lang: targetLang, voice_name: voiceName }),
        timeoutMs: 42000,
        signal: controller ? controller.signal : undefined,
      });
      if (myReqSeq !== state.ttsRequestSeq) return false;
      if (resp && resp.mode_used === "gemini_tts" && resp.audio_base64) {
        state.ttsDemoCache.set(previewCacheKey, {
          audio_base64: resp.audio_base64,
          mime_type: resp.mime_type || "audio/wav",
        });
        const isCachedDemo = resp.audio_origin === "cached_demo_audio" || Boolean(resp.cached);
        return playGeminiAudio({
          b64: resp.audio_base64,
          mimeType: resp.mime_type || "audio/wav",
          statusEl,
          targetKey: resolvedTargetKey,
          primedAudio,
          statusMessage: isCachedDemo
            ? tr("voice_playing_preview_cached", { voice: voiceLabel })
            : tr("voice_playing_preview_live", { voice: voiceLabel }),
          onFallback: () => speakNaturally(fallbackText, targetLang, statusEl, resolvedTargetKey),
        });
      }
      const ok = speakNaturally(fallbackText, targetLang, statusEl, resolvedTargetKey);
      applyCloudFallbackNotice({
        ok,
        targetLang,
        statusEl,
        fallbackCategory: resp && resp.fallback_category,
        fallbackReason: resp && resp.fallback_reason,
      });
      return ok;
    } catch (err) {
      if ((err && err.isSuperseded) || myReqSeq !== state.ttsRequestSeq) return false;
      const msg = String((err && err.message) || "");
      const ok = speakNaturally(fallbackText, targetLang, statusEl, resolvedTargetKey);
      const isRateLimited = msg.includes("429") || /rate\s*limit/i.test(msg);
      const isTimeout = /timed\s*out|timeout/i.test(msg);
      applyCloudFallbackNotice({
        ok,
        targetLang,
        statusEl,
        fallbackCategory: isRateLimited ? "quota_exceeded" : isTimeout ? "timeout" : "provider_error",
        fallbackReason: msg,
      });
      return ok;
    } finally {
      if (state.ttsAbortController === controller) {
        state.ttsAbortController = null;
      }
      if (myReqSeq === state.ttsRequestSeq) {
        state.ttsBusy = false;
        if (state.ttsActivePhase === "loading") {
          state.ttsActiveTargetKey = null;
          state.ttsActivePhase = "idle";
          syncTtsButtonsUI();
        }
      }
    }
  }

  function speakNaturally(rawText, lang, statusEl, targetKey = null) {
    const targetLang = lang === "ar" ? "ar" : "en";
    if (typeof window === "undefined" || !("speechSynthesis" in window)) {
      recordVoiceDiag({ stage: "browser_tts", code: "no_speech_api" });
      if (statusEl) {
        statusEl.textContent = tr("voice_no_engine");
        statusEl.hidden = false;
      }
      return false;
    }
    stopSpeaking();
    const mySeq = state.ttsSpeechSeq;
    const spoken = expandScientificTextForSpeech(rawText, targetLang);
    if (!spoken) return false;

    const u = new SpeechSynthesisUtterance(spoken);
    const voice = selectBestVoice(targetLang);
    // STRICT ARABIC VOICE GUARD: NEVER fall back to an English-only system voice for Arabic text!
    if (targetLang === "ar" && !voice) {
      recordVoiceDiag({ stage: "browser_tts", code: "arabic_voice_unavailable" });
      if (statusEl) {
        statusEl.textContent = tr("voice_no_ar_voice");
        statusEl.hidden = false;
      }
      return false;
    }
    if (voice) {
      try {
        u.voice = voice;
      } catch (_) { }
      u.lang = voice.lang || (targetLang === "ar" ? "ar-AE" : "en-US");
      if (statusEl) {
        statusEl.textContent = tr("voice_playing_device", { voice: voice.name || (targetLang === "ar" ? "Arabic" : "English") });
        statusEl.dataset.voiceState = "playing";
        statusEl.hidden = false;
      }
    } else {
      u.lang = "en-US";
      if (statusEl) {
        statusEl.textContent = tr("voice_playing_device", { voice: state.lang === "ar" ? "الجهاز" : "Default" });
        statusEl.dataset.voiceState = "playing";
        statusEl.hidden = false;
      }
    }
    u.rate = targetLang === "ar" ? 0.92 : 0.94;
    u.pitch = 1.03;
    u.volume = 1.0;
    state.ttsActiveTargetKey = targetKey || null;
    state.ttsActivePhase = "playing";
    syncTtsButtonsUI();
    u.onstart = () => {
      if (mySeq === state.ttsSpeechSeq) {
        recordVoiceDiag({ stage: "browser_tts", code: "playing" });
      }
    };
    u.onend = () => {
      if (mySeq === state.ttsSpeechSeq) {
        stopSpeaking();
      }
    };
    u.onerror = (ev) => {
      const code = String((ev && ev.error) || "unknown").toLowerCase();
      // Stopping or restarting playback fires 'canceled'/'interrupted' in Chromium/Safari — never show an error!
      if (code === "canceled" || code === "interrupted" || mySeq !== state.ttsSpeechSeq) {
        recordVoiceDiag({ stage: "browser_tts", code });
        return;
      }
      recordVoiceDiag({ stage: "browser_tts", code });
      state.ttsActiveTargetKey = null;
      state.ttsActivePhase = "idle";
      syncTtsButtonsUI();
      if (!statusEl) return;
      if (code === "not-allowed") {
        statusEl.textContent = tr("voice_autoplay_blocked");
      } else if (code === "language-unavailable" || code === "voice-unavailable") {
        statusEl.textContent = targetLang === "ar" ? tr("voice_no_ar_voice") : tr("voice_no_engine");
      } else if (code === "synthesis-unavailable" || code === "audio-hardware" || code === "audio-busy") {
        statusEl.textContent = tr("voice_no_engine");
      } else {
        statusEl.textContent = tr("voice_unavail");
      }
      statusEl.hidden = false;
    };
    window.speechSynthesis.speak(u);
    return true;
  }

  async function ensureDemoSession(force = false) {
    if (!state.meta || !state.meta.public_demo_mode) return;
    if (!force && state.demoSessionPromise) {
      return state.demoSessionPromise;
    }
    const run = (async () => {
      try {
        const resp = await fetch("/api/v1/session/demo", {
          method: "POST",
          credentials: "same-origin",
        });
        if (resp.ok) {
          const body = await resp.json();
          state.demoCsrfToken = body.csrf_token || null;
        }
      } catch (_) {
        state.demoCsrfToken = null;
      } finally {
        if (state.demoSessionPromise === run) {
          state.demoSessionPromise = null;
        }
      }
    })();
    state.demoSessionPromise = run;
    return run;
  }

  function isStandaloneMode() {
    return Boolean(
      (window.matchMedia && window.matchMedia("(display-mode: standalone)").matches) ||
      window.navigator.standalone === true
    );
  }

  function updateNetworkBanner() {
    const el = document.getElementById("offline-banner");
    const txt = document.getElementById("offline-text");
    if (!el || !txt) return;
    const offline = Boolean(state.isOffline || (typeof navigator !== "undefined" && navigator.onLine === false));
    state.isOffline = offline;
    if (offline) {
      txt.textContent = tr("offline_banner_msg");
      el.hidden = false;
    } else {
      el.hidden = true;
    }
    updateStatusStrip();
  }

  async function apiFetch(path, options = {}, _retried = false) {
    if (typeof navigator !== "undefined" && navigator.onLine === false) {
      state.isOffline = true;
      updateNetworkBanner();
      throw new Error(tr("offline_banner_msg"));
    }
    const method = String(options.method || "GET").toUpperCase();
    const needsSession =
      state.meta &&
      state.meta.public_demo_mode &&
      method !== "GET" &&
      (path.startsWith("/farms") || path.startsWith("/copilot/chat") || path.startsWith("/feedback") || path.startsWith("/tts/"));
    if (needsSession) {
      if (state.demoSessionPromise) {
        await state.demoSessionPromise;
      } else if (!state.demoCsrfToken) {
        await ensureDemoSession();
      }
    }
    const headers = Object.assign({}, options.headers || {});
    if (state.demoCsrfToken) {
      headers["X-OasisGuard-CSRF-Token"] = state.demoCsrfToken;
    } else if (!state.meta || !state.meta.public_demo_mode) {
      headers["X-OasisGuard-Session-Id"] = SESSION_ID;
    }
    const timeoutMs = Number(window.__OG_API_TIMEOUT_MS__ || options.timeoutMs || state.apiTimeoutMs || 15000);
    const externalSignal = options.signal || null;
    const controller = typeof AbortController !== "undefined" ? new AbortController() : null;
    let timedOut = false;
    let onExtAbort = null;
    if (controller && externalSignal) {
      if (externalSignal.aborted) {
        const superseded = new Error("superseded");
        superseded.isSuperseded = true;
        throw superseded;
      }
      onExtAbort = () => controller.abort();
      externalSignal.addEventListener("abort", onExtAbort, { once: true });
    }
    const timer = controller
      ? setTimeout(() => {
        timedOut = true;
        controller.abort();
      }, timeoutMs)
      : null;
    const fetchOpts = {
      ...options,
      credentials: "same-origin",
      headers,
      signal: controller ? controller.signal : undefined,
    };
    delete fetchOpts.timeoutMs;
    let resp;
    try {
      resp = await fetch("/api/v1" + path, fetchOpts);
    } catch (err) {
      if (externalSignal && externalSignal.aborted && !timedOut) {
        const superseded = new Error("superseded");
        superseded.isSuperseded = true;
        throw superseded;
      }
      if (err && err.name === "AbortError") {
        throw new Error(tr("timeout_err_msg"));
      }
      if (typeof navigator !== "undefined" && navigator.onLine === false) {
        state.isOffline = true;
        updateNetworkBanner();
      }
      throw err;
    } finally {
      if (timer) clearTimeout(timer);
      if (externalSignal && onExtAbort) externalSignal.removeEventListener("abort", onExtAbort);
    }
    if (resp.status === 401 && !_retried && state.meta && state.meta.public_demo_mode) {
      state.demoCsrfToken = null;
      await ensureDemoSession(true);
      if (state.demoCsrfToken) {
        return apiFetch(path, options, true);
      }
    }
    if (!resp.ok) {
      let detail = `HTTP ${resp.status}`;
      try {
        const body = await resp.json();
        detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail || body.error || body);
      } catch (_) { }
      throw new Error(detail);
    }
    if (state.isOffline) {
      state.isOffline = false;
      updateNetworkBanner();
    }
    return resp;
  }

  async function apiJson(path, options = {}) {
    const resp = await apiFetch(path, options);
    return resp.json();
  }

  function setLoading(show, stage = null) {
    const el = document.getElementById("loading-bar");
    if (!show) {
      state.loadingStage = null;
      if (el) {
        el.hidden = true;
        el.removeAttribute("data-loading-stage");
      }
      return;
    }
    const resolvedStage = stage || state.loadingStage || "calculating";
    const key = `loading_stage_${resolvedStage}`;
    state.loadingStage = resolvedStage;
    if (el) {
      el.setAttribute("data-i18n", key);
      el.setAttribute("data-loading-stage", resolvedStage);
      el.textContent = tr(key);
      el.hidden = false;
    }
  }

  function setError(msg) {
    const banner = document.getElementById("error-banner");
    const txt = document.getElementById("error-text");
    if (!banner || !txt) return;
    if (msg) {
      txt.textContent = msg;
      banner.hidden = false;
    } else {
      banner.hidden = true;
    }
  }

  function buildAnalysisPayload(cfgOverride) {
    const baseCfg = cfgOverride || state.activeConfig;
    // P1 #7: Historical playback uses an isolated override and never mutates saved/real-farm config
    const playback = !cfgOverride && state.page === "simulation" ? state.simPlaybackOverride : null;
    const vfsSync = !cfgOverride ? state.vfsSyncedOverride : null;
    const c = playback ? { ...baseCfg, et0_mm_per_day: playback.et0_mm_per_day } : baseCfg;
    const isDemo = c.origin === "synthetic_demonstration";
    const et0Origin = playback
      ? "weather_model"
      : state.weatherMeta && (state.weatherMeta.provenance === "open_meteo_api" || state.weatherMeta.provenance === "open_meteo_cache")
        ? "weather_model"
        : isDemo
          ? "synthetic_demonstration"
          : "measured";
    const originVal = vfsSync ? "simulated_telemetry" : isDemo ? "synthetic_demonstration" : "measured";

    // P0 #4: Never fabricate previous_ece_ds_m; keep null unless explicitly entered by the user
    const rawPrevEce = c.previous_ece_ds_m;
    const prevEceVal =
      !vfsSync && c.salinity_kind === "ece" && rawPrevEce !== null && rawPrevEce !== undefined && String(rawPrevEce).trim() !== ""
        ? Number(rawPrevEce)
        : null;

    const salObj = vfsSync
      ? {
        kind: "ecw",
        value_ds_m: Number(vfsSync.ecw_ds_m),
        origin: "simulated_telemetry",
        measured_at: vfsSync.timestamp || null,
        ece_alert_ds_m: null,
        ecw_alert_ds_m: Number(c.ecw_alert_ds_m || 2.7),
        previous_ece_ds_m: null,
      }
      : {
        kind: c.salinity_kind || "ecw",
        value_ds_m: Number(c.ec_value_ds_m ?? 2.5),
        origin: originVal,
        measured_at: c.salinity_kind === "ece" && c.measured_at ? c.measured_at : null,
        ece_alert_ds_m: c.salinity_kind === "ece" ? Number(c.ece_alert_ds_m || 5.0) : null,
        ecw_alert_ds_m: c.salinity_kind === "ecw" ? Number(c.ecw_alert_ds_m || 2.7) : null,
        previous_ece_ds_m: prevEceVal,
      };

    return {
      area_m2: Math.max(1, Number(c.area_m2 || 1000)),
      tree_count: Math.max(1, Math.round(Number(c.tree_count || 50))),
      et0_mm_per_day: Math.max(0, Number(c.et0_mm_per_day ?? 6.0)),
      et0_origin: et0Origin,
      kc: Math.max(0, Number(c.kc ?? 0.9)),
      kc_origin: isDemo ? "synthetic_demonstration" : "measured",
      efficiency_percent: Math.min(100, Math.max(1, Number(c.efficiency_percent ?? 85))),
      effective_rain_mm_per_day: Math.max(0, Number(c.effective_rain_mm_per_day ?? 0)),
      rain_origin: c.rain_origin || (isDemo ? "synthetic_demonstration" : "measured"),
      reported_irrigation_l_per_day: Math.max(
        0,
        Number(vfsSync ? vfsSync.reported_irrigation_l_per_day : c.reported_irrigation_l_per_day ?? 8000)
      ),
      reported_irrigation_origin: vfsSync ? "simulated_telemetry" : originVal,
      irrigation_method: c.irrigation_method || "drip",
      scenario_origin: originVal,
      drainage_evidence_confirmed: Boolean(c.drainage_evidence_confirmed),
      salinity: salObj,
      uncertainty: {
        enabled: true,
        n_samples: Number(state.mcSamples || 1000),
        seed: 42,
        min_satisfaction_fraction: Number((state.mcTargetPct || 85) / 100),
      },
    };
  }

  function getEffectiveAnalysisPayload() {
    if (state.activeSnapshot && state.activeSnapshot.analysisRequest && (state.vfsSyncedOverride || state.vfsStaleAnalysis)) {
      return state.activeSnapshot.analysisRequest;
    }
    return buildAnalysisPayload();
  }

  function getEffectiveBaselineLiters() {
    const fromAnalysis = state.analysis?.v04_optimization?.baseline_assessment?.daily_liters;
    if (fromAnalysis != null && Number.isFinite(Number(fromAnalysis))) return Number(fromAnalysis);
    const fromSnap = state.activeSnapshot?.analysisRequest?.reported_irrigation_l_per_day;
    if (fromSnap != null && Number.isFinite(Number(fromSnap))) return Number(fromSnap);
    return Number(state.activeConfig.reported_irrigation_l_per_day || 0);
  }

  function getEffectiveOrigin() {
    if (state.vfsSyncedOverride || state.vfsStaleAnalysis) return "simulated_telemetry";
    return state.activeSnapshot?.origin || state.activeConfig.origin || "synthetic_demonstration";
  }

  function formatWeatherNote(isAr) {
    const w = state.weatherMeta;
    const c = state.activeConfig;
    if (!w) {
      return isAr
        ? "مطر نموذج الطقس لا يُطرح تلقائياً كأمطار فعالة."
        : "Open-Meteo model precipitation is never automatically subtracted as effective rainfall.";
    }
    const days = w.days || [];
    const dateRange =
      days.length > 1
        ? `${days[0].date} → ${days[days.length - 1].date}`
        : days.length === 1
          ? days[0].date
          : "";
    const provLabel =
      w.provenance === "open_meteo_cache"
        ? isAr
          ? "بيانات طقس مخزنة مؤقتاً (Open-Meteo)"
          : "Cached weather (Open-Meteo)"
        : w.provenance === "open_meteo_api"
          ? isAr
            ? "طقس مباشر (Open-Meteo)"
            : "Live weather (Open-Meteo)"
          : isAr
            ? "تقدير هارجريفز البديل"
            : "Hargreaves fallback";
    let ageStr = "";
    const fetchedIso = w.fetched_at_utc || w.fetched_at || w.retrieved_at || null;
    if (fetchedIso) {
      const parsed = Date.parse(fetchedIso);
      if (Number.isFinite(parsed)) {
        const diffMin = Math.max(0, Math.round((Date.now() - parsed) / 60000));
        const ageText =
          diffMin < 60
            ? isAr
              ? `${diffMin} دقيقة`
              : `${diffMin} min`
            : isAr
              ? `${Math.round(diffMin / 60)} ساعة`
              : `${Math.round(diffMin / 60)} hr`;
        ageStr = isAr ? ` · عمر البيانات: ${ageText}` : ` · Cache age: ${ageText}`;
      }
    }
    const obsPart = dateRange
      ? isAr
        ? ` · تواريخ الرصد/التوقع: ${dateRange}`
        : ` · Observation/forecast dates: ${dateRange}`
      : "";
    return `${provLabel} · ET₀ = ${fmtNum(c.et0_mm_per_day, 2)} mm/day${obsPart}${ageStr}`;
  }

  function activeFarmName() {
    const c = state.activeConfig;
    if (c.name_en) return state.lang === "ar" ? c.name_ar : c.name_en;
    return c.name || "Al Dhafra Farm";
  }

  function activePinLabel() {
    const c = state.activeConfig;
    if (c.pin_en) return state.lang === "ar" ? c.pin_ar : c.pin_en;
    return `${c.name || "My Farm"} · Al Dhafra, UAE`;
  }

  async function refreshVirtualFarmLocalization() {
    if (state.vfStateAbort) {
      try {
        state.vfStateAbort.abort();
      } catch (_) { }
    }
    const vfReqId = ++state.vfStateSeq;
    const abortCtrl = typeof AbortController !== "undefined" ? new AbortController() : null;
    state.vfStateAbort = abortCtrl;
    const reqLang = state.lang;
    setLoading(true, "calculating");
    setError(null);
    try {
      // Always post the authoritative effective analysis payload (preserving retained stale/simulated
      // snapshots during language switches or view transitions — NEVER overwriting state.analysis).
      const payload = getEffectiveAnalysisPayload();
      const vfRes = await apiJson(
        `/virtual-farm/state?alternative_mode=${encodeURIComponent(state.simAltMode)}&lang=${reqLang}&farm_name=${encodeURIComponent(activeFarmName())}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
          signal: abortCtrl ? abortCtrl.signal : undefined,
        }
      );
      if (vfReqId !== state.vfStateSeq || reqLang !== state.lang) return;
      setLoading(true, "preparing");
      state.vfState = vfRes;
      updateStatusStrip();
      renderActiveView();
    } catch (err) {
      if (err && err.isSuperseded) return;
      if (vfReqId !== state.vfStateSeq) return;
      setError(`${tr("api_offline")}: ${err.message}`);
    } finally {
      if (vfReqId === state.vfStateSeq) {
        state.vfStateAbort = null;
        setLoading(false);
      }
    }
  }

  async function refreshAnalysis() {
    // Defense-in-depth: never overwrite a retained stale-telemetry snapshot from manual activeConfig
    // during localization refreshes, view navigation, reconnects, or retry clicks.
    // Explicit exits (selectSource, My Farm submit, Simulation sliders, Exit Simulated Telemetry)
    // clear state.vfsStaleAnalysis before calling refreshAnalysis().
    if (state.vfsStaleAnalysis && state.activeSnapshot && state.analysis) {
      if (state.page === "simulation") {
        await refreshVirtualFarmLocalization();
      } else {
        updateStatusStrip();
        renderActiveView();
      }
      return;
    }
    if (state.analysisAbort) {
      try {
        state.analysisAbort.abort();
      } catch (_) { }
    }
    const reqId = ++state.analysisSeq;
    const abortCtrl = typeof AbortController !== "undefined" ? new AbortController() : null;
    state.analysisAbort = abortCtrl;
    const reqLang = state.lang;
    setLoading(true, "calculating");
    setError(null);
    try {
      const payload = buildAnalysisPayload();
      const reqOpts = {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
        signal: abortCtrl ? abortCtrl.signal : undefined,
      };
      const needVf = state.page === "simulation";
      const [analysisRes, vfRes] = await Promise.all([
        apiJson("/analyze", reqOpts),
        needVf
          ? apiJson(
            `/virtual-farm/state?alternative_mode=${encodeURIComponent(state.simAltMode)}&lang=${reqLang}&farm_name=${encodeURIComponent(activeFarmName())}`,
            reqOpts
          )
          : Promise.resolve(null),
      ]);
      if (reqId !== state.analysisSeq || reqLang !== state.lang) return;
      setLoading(true, "preparing");
      state.analysis = analysisRes;
      state.activeSnapshot = {
        analysisRequest: payload,
        analysis: analysisRes,
        origin: payload.scenario_origin || state.activeConfig.origin || "synthetic_demonstration",
        capturedAt: new Date().toISOString(),
      };
      if (needVf) state.vfState = vfRes;
      updateStatusStrip();
      renderActiveView();
    } catch (err) {
      if (err && err.isSuperseded) return;
      if (reqId !== state.analysisSeq) return;
      setError(`${tr("api_offline")}: ${err.message}`);
    } finally {
      if (reqId === state.analysisSeq) {
        state.analysisAbort = null;
        setLoading(false);
      }
    }
  }

  function populateSourceSelector() {
    const sel = document.getElementById("global-source-select");
    if (!sel) return;
    sel.innerHTML = "";
    const demoGroup = document.createElement("optgroup");
    demoGroup.label = state.lang === "ar" ? "سيناريوهات المحاكاة التجريبية" : "Demo Scenarios (Synthetic)";
    for (const key of Object.keys(PRESETS)) {
      const opt = document.createElement("option");
      opt.value = key;
      opt.textContent = state.lang === "ar" ? PRESETS[key].name_ar : PRESETS[key].name_en;
      demoGroup.appendChild(opt);
    }
    sel.appendChild(demoGroup);

    if (state.farms.length) {
      const farmGroup = document.createElement("optgroup");
      farmGroup.label = state.lang === "ar" ? "المزارع المحفوظة (SQLite)" : "Saved Farms (SQLite)";
      for (const f of state.farms) {
        const opt = document.createElement("option");
        opt.value = "farm:" + f.id;
        opt.textContent = `${f.name} (${f.origin === "synthetic_demonstration" ? "Demo" : "Farm"})`;
        farmGroup.appendChild(opt);
      }
      sel.appendChild(farmGroup);
    }
    sel.value = state.sourceId;
  }

  function selectSource(sourceId) {
    state.sourceId = sourceId;
    state.unsavedFarmDraft = null;
    state.weatherMeta = null;
    state.simPlaybackOverride = null;
    state.vfsSyncedOverride = null;
    state.vfsPipelineResult = null;
    state.vfsStaleAnalysis = null;
    state.activeSnapshot = null;
    if (state.histSimAbort) {
      try {
        state.histSimAbort.abort();
      } catch (_) { }
      state.histSimAbort = null;
    }
    state.histSimSeq++;
    state.histSim = null;
    state.histSimBusy = false;
    state.histSimError = null;
    state.analysis = null; // Prevent stale previous-scenario KPIs while recalculating
    state.vfState = null;
    state.chatMessages = []; // Stale-context prevention
    if (PRESETS[sourceId]) {
      state.activeConfig = { ...PRESETS[sourceId] };
    } else if (sourceId.startsWith("farm:")) {
      const fid = sourceId.slice(5);
      const farm = state.farms.find((x) => x.id === fid);
      if (farm) {
        state.activeConfig = {
          id: farm.id,
          name: farm.name,
          origin: farm.origin || "measured",
          area_m2: Number(farm.area_m2 || 1000),
          tree_count: Number(farm.tree_count || 50),
          et0_mm_per_day: 6.0,
          kc: Number(farm.preferred_kc || 0.9),
          effective_rain_mm_per_day: 0.0,
          rain_origin: farm.origin === "synthetic_demonstration" ? "synthetic_demonstration" : "measured",
          efficiency_percent: Number(farm.preferred_efficiency_percent || 80.0),
          reported_irrigation_l_per_day: Number(farm.baseline_daily_liters || 8000),
          irrigation_method: farm.irrigation_method || "drip",
          salinity_kind: "ecw",
          ec_value_ds_m: 2.5,
          measured_at: null,
          drainage_evidence_confirmed: false,
          latitude: farm.latitude ?? 23.652,
          longitude: farm.longitude ?? 53.706,
          ece_alert_ds_m: Number(farm.ece_alert_ds_m || 5.0),
          ecw_alert_ds_m: Number(farm.ecw_alert_ds_m || 2.7),
          notes: farm.notes || "",
        };
      }
    }
    populateSourceSelector();
    updateStatusStrip();
    renderActiveView();
    refreshAnalysis();
  }

  function updateStatusStrip() {
    const strip = document.getElementById("status-strip");
    if (!strip) return;
    const opt = state.analysis?.v04_optimization || {};
    const prov = state.weatherMeta?.provenance;
    let freshPill = `<span class="pill pill-sim">${esc(tr("badge_sim"))}</span>`;
    if (state.isOffline) {
      freshPill = `<span class="pill pill-cached">● ${esc(tr("badge_offline_cached"))}</span>`;
    } else if (prov === "open_meteo_api") {
      freshPill = `<span class="pill pill-live">● ${esc(tr("badge_live"))}</span>`;
    } else if (prov === "open_meteo_cache") {
      freshPill = `<span class="pill pill-cached">● ${esc(tr("badge_cached"))}</span>`;
    } else if (!opt.is_synthetic_demo && state.activeConfig.origin !== "synthetic_demonstration") {
      freshPill = `<span class="pill pill-measured">● ${esc(tr("badge_measured"))}</span>`;
    }
    const bLvl = opt.baseline_assessment?.risk?.level || "insufficient_evidence";
    const riskLabel = tr(`risk_${bLvl}`);
    const isStaleVfs = Boolean(state.vfsStaleAnalysis);
    const isSimTelem = Boolean(state.vfsSyncedOverride || state.analysis?.input_provenance?.is_simulated_telemetry);
    const pills = [
      freshPill,
      `<span class="pill pill-${esc(bLvl)}">${esc(riskLabel)}</span>`,
      isStaleVfs
        ? `<span class="pill pill-high" id="status-vfs-stale-pill">⚠ ${
            state.lang === "ar" ? "آخر تحليل صالح — بيانات استشعار قديمة" : "Last valid analysis — outdated telemetry"
          }</span>`
        : isSimTelem
          ? `<span class="pill pill-telemetry">● ${state.lang === "ar" ? "بيانات استشعار محاكاة (SIMULATED TELEMETRY)" : "SIMULATED TELEMETRY (Prototype)"}</span>`
          : `<span class="pill pill-insufficient_evidence">${esc(tr("badge_future_iot"))}</span>`,
    ];
    strip.innerHTML = pills.join("");
  }

  function updateApiStatusDot() {
    const dot = document.getElementById("api-status-dot");
    if (!dot) return;
    if (state.apiConnectedVersion) {
      dot.classList.remove("offline");
      dot.textContent = `${tr("api_connected")} (v${state.apiConnectedVersion})`;
    } else if (state.apiOffline) {
      dot.classList.add("offline");
      dot.textContent = tr("api_offline");
    } else {
      dot.textContent = tr("api_connecting");
    }
  }

  function applyLanguage() {
    document.documentElement.lang = state.lang;
    document.documentElement.dir = state.lang === "ar" ? "rtl" : "ltr";
    localStorage.setItem("og_lang", state.lang);
    document.querySelectorAll("[data-lang-btn]").forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-lang-btn") === state.lang);
    });
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const k = el.getAttribute("data-i18n");
      if (k) el.textContent = tr(k);
    });
    updateApiStatusDot();
    updatePageTitle();
    populateSourceSelector();
    updateStatusStrip();
  }

  function updatePageTitle() {
    const el = document.getElementById("page-title");
    if (el) el.textContent = tr(`title_${state.page}`);
    document.querySelectorAll("[data-page]").forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-page") === state.page);
    });
  }

  function navigateTo(page) {
    if (state.simAnimHandle) {
      cancelAnimationFrame(state.simAnimHandle);
      state.simAnimHandle = null;
    }
    if (page !== "simulation" && state.vfsTimerHandle) {
      clearInterval(state.vfsTimerHandle);
      state.vfsTimerHandle = null;
    }
    const leavingPlayback = state.page === "simulation" && page !== "simulation" && state.simPlaybackOverride !== null;
    if (leavingPlayback) {
      state.simPlaybackOverride = null;
    }
    state.page = page;
    updatePageTitle();
    if (page === "simulation" && !state.vfsState) {
      loadVirtualStationState();
    }
    if (leavingPlayback) {
      renderActiveView();
      refreshAnalysis();
    } else if (page === "simulation" && !state.vfState) {
      renderActiveView();
      if (state.analysis) {
        refreshVirtualFarmLocalization();
      } else {
        refreshAnalysis();
      }
    } else {
      renderActiveView();
    }
    window.scrollTo({ top: 0, behavior: "auto" });
  }

  /* ===================== VIEW 1: HOME (Matches Uploaded Reference) ===================== */
  function renderHome(root) {
    const res = state.analysis;
    if (!res) {
      const stageKey = `loading_stage_${state.loadingStage || "connecting"}`;
      root.innerHTML = `<div class="card"><p class="muted">${esc(tr(stageKey))}</p></div>`;
      return;
    }
    const opt = res.v04_optimization || {};
    const crop = res.crop || {};
    const trees = Math.max(1, Number(state.activeSnapshot?.analysisRequest?.tree_count || state.activeConfig.tree_count || 50));
    const cropL = Number(crop.gross_volume_l_per_day || 0);
    const perPalmL = cropL / trees;
    const baseL = getEffectiveBaselineLiters();
    const isDemo = Boolean(opt.is_synthetic_demo);
    const isSimTelemActive = Boolean(state.vfsSyncedOverride);
    const isStaleVfs = Boolean(state.vfsStaleAnalysis);
    const recStatus = opt.recommendation_status || "none_feasible";
    const bestAlt = isStaleVfs ? null : opt.actionable_recommendation || opt.best_feasible_alternative;
    const bRisk = opt.baseline_assessment?.risk || {};
    const bLvl = bRisk.level || "insufficient_evidence";
    const topMeas = isStaleVfs ? null : opt.measurement_intelligence?.top_priority_measurement || null;

    let cautionTone = "";
    let cautionTitle = tr("caution_review_title");
    let cautionBody = tr("caution_review_body", {
      liters: bestAlt ? fmtNum(bestAlt.daily_liters) : fmtNum(cropL),
    });
    if (state.vfsStaleAnalysis) {
      const isArHome = state.lang === "ar";
      cautionTone = "tone-danger";
      cautionTitle = isArHome
        ? "آخر تحليل صالح — بيانات استشعار قديمة"
        : "Last valid analysis — outdated telemetry";
      cautionBody = isArHome
        ? "بيانات الاستشعار المحاكاة حالياً غير صالحة أو قديمة أو غير متصلة. التوصيات السابقة ليست حالية ولا ينبغي الاعتماد عليها؛ لن تُستعاد الحالة الحالية إلا بعد تحليل قياسات صالحة بنجاح."
        : "Simulated telemetry is currently invalid, stale, or disconnected. Previous recommendations are NOT current; current analysis status will be restored only after valid measurements are successfully analyzed.";
    } else if (recStatus === "actionable" && bestAlt) {
      cautionTone = "tone-success";
      cautionTitle = tr("caution_actionable_title", { liters: fmtNum(bestAlt.daily_liters) });
      cautionBody = tr("caution_actionable_body");
    } else if (bLvl === "high") {
      cautionTone = "tone-danger";
      cautionTitle = tr("caution_high_title");
      cautionBody = tr("caution_high_body");
    } else if (bLvl === "insufficient_evidence") {
      cautionTitle = tr("caution_insuff_title");
      cautionBody = tr("caution_insuff_body");
    }

    const currTag = isStaleVfs
      ? state.lang === "ar"
        ? "آخر تحليل صالح — بيانات استشعار قديمة"
        : "Last valid analysis — outdated telemetry"
      : isSimTelemActive
        ? state.lang === "ar"
          ? "بيانات استشعار محاكاة (SIMULATED TELEMETRY)"
          : "SIMULATED TELEMETRY"
        : isDemo
          ? tr("kpi_curr_tag_demo")
          : tr("kpi_curr_tag_real");
    const nextTitle = topMeas ? (state.lang === "ar" ? topMeas.title_ar : topMeas.title_en) : "";
    const nextPlain = topMeas ? (state.lang === "ar" ? topMeas.plain_ar : topMeas.plain_en) : "";

    root.innerHTML = `
      <div class="home-grid">
        <div class="home-col">
          <div class="hero-photo-card">
            <img src="/static/assets/liwa_palms_hero.jpg" alt="${esc(activePinLabel())}" />
            <div class="hero-pin">
              <span aria-hidden="true">📍</span>
              <span>${esc(activePinLabel())}</span>
            </div>
          </div>

          <div class="kpi-pair">
            <article class="kpi-tile sage">
              <div class="kpi-head">
                <div class="kpi-icon" aria-hidden="true">💧</div>
                <div>
                  <div class="kpi-title">${esc(tr("kpi_crop_title"))}</div>
                  <div class="kpi-sub">${esc(tr("kpi_crop_sub"))}</div>
                </div>
              </div>
              <div class="kpi-value-pill"><span class="ltr-num">${fmtNum(perPalmL, 0)} L/palm/day</span></div>
              <span class="kpi-tag">✨ ${esc(tr("kpi_crop_tag"))}</span>
            </article>

            <article class="kpi-tile water">
              <div class="kpi-head">
                <div class="kpi-icon" aria-hidden="true">🌴</div>
                <div>
                  <div class="kpi-title">${esc(tr("kpi_curr_title"))}</div>
                  <div class="kpi-sub">${esc(tr("kpi_curr_sub"))}</div>
                </div>
              </div>
              <div class="kpi-value-pill"><span class="ltr-num">${fmtNum(baseL, 0)} L/day</span></div>
              <span class="kpi-tag">🧭 ${esc(currTag)}</span>
            </article>
          </div>

          <div class="caution-banner ${cautionTone}" role="status">
            <span aria-hidden="true" style="font-size:1.35rem;line-height:1;">${cautionTone === "tone-success" ? "✅" : "⚠️"}</span>
            <div>
              <div>${esc(cautionTitle)}</div>
              <p>${esc(cautionBody)}</p>
            </div>
          </div>

          ${topMeas
        ? `<div class="card next-check-card" style="padding:14px 16px;">
                  <div style="font-weight:800;color:var(--forest);margin-bottom:4px;">🧭 ${esc(tr("next_check_title"))}: ${esc(nextTitle)}</div>
                  <p class="muted">${esc(nextPlain)}</p>
                </div>`
        : ""
      }

          <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
            <button type="button" class="btn btn-soft" id="btn-home-speak" data-tts-key="home_summary" data-tts-idle-label="🔊 ${esc(tr("voice_listen"))}" data-tts-state="idle" aria-pressed="false" style="flex:1 1 200px;">🔊 ${esc(tr("voice_listen"))}</button>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:8px;">
            <select id="home-voice-select" aria-label="${esc(tr("voice_select_label"))}" style="flex:1 1 180px;max-width:100%;min-height:40px;padding:6px 10px;border-radius:10px;border:1px solid var(--line);background:var(--surface);color:var(--ink);font:inherit;font-size:0.86rem;font-weight:600;">
              ${renderVoiceOptionsHtml()}
            </select>
            <button type="button" class="btn btn-outline" id="btn-home-voice-preview" data-tts-key="home_preview" data-tts-idle-label="🎧 ${esc(tr("voice_preview"))}" data-tts-state="idle" aria-pressed="false" style="flex:0 1 auto;min-height:40px;padding:6px 12px;font-size:0.84rem;">🎧 ${esc(tr("voice_preview"))}</button>
          </div>
          ${state.ttsStatus && state.ttsStatus.ready && !isSyntheticVoiceSource()
        ? `<label class="muted" style="display:flex;align-items:center;gap:8px;font-size:0.82rem;margin-top:6px;cursor:pointer;">
                   <input type="checkbox" id="chk-home-tts-consent" ${state.ttsExternalConsent ? "checked" : ""} />
                   <span>${esc(tr("voice_private_consent_label"))}</span>
                 </label>`
        : ""
      }
          <p class="voice-status-note" id="home-voice-status" hidden role="status" aria-live="polite"></p>

          <details class="og-details">
            <summary>💧 ${esc(tr("why_diff_title"))}</summary>
            <ul class="bullet-list">
              <li>${state.lang === "ar"
        ? `<strong>احتياج المحصول (${fmtNum(cropL)} لتر/يوم):</strong> المياه اللازمة للنخيل لتعويض الحرارة والبخر فقط.`
        : `<strong>Crop water need (${fmtNum(cropL)} L/day):</strong> water palms need for heat and transpiration alone (without extra salt rinsing).`
      }</li>
              <li>${state.lang === "ar"
        ? `<strong>الري الحالي / المرجعي (${fmtNum(baseL)} لتر/يوم):</strong> الكمية اليومية المطبقة حالياً في المزرعة.`
        : `<strong>Current irrigation / baseline (${fmtNum(baseL)} L/day):</strong> the daily volume currently applied to the farm.`
      }</li>
              <li>${bestAlt
        ? state.lang === "ar"
          ? `<strong>البديل الآمن للملوحة (${fmtNum(bestAlt.daily_liters)} لتر/يوم):</strong> يشمل مياه غسل إضافية لدفع الأملاح أسفل الجذور.`
          : `<strong>Salt-safe alternative (${fmtNum(bestAlt.daily_liters)} L/day):</strong> adds extra leaching water to rinse salts below the root zone.`
        : state.lang === "ar"
          ? `<strong>البديل الآمن للملوحة:</strong> لا يوجد خيار مؤكد ضمن الملوحة أو البيانات الحالية.`
          : `<strong>Salt-safe alternative:</strong> none confirmed under current salinity or evidence limits.`
      }</li>
      <li>${state.lang === "ar"
        ? "<strong>تقديرات يومية مقابل محاكاة 365 يوماً:</strong> أرقام هذه البطاقة تعكس طقس اليوم الحالي فقط (ET₀ اليومي)، بينما تختبر «مقارنة 2025 التاريخية» في صفحة المحاكاة جميع أيام الطقس المتغيرة على مدار 365 يوماً، وتستخدم حاسبة الضخ في التقارير ضرب فرق اليوم الواحد × 365 كفحص سريع."
        : "<strong>Single-day vs. 365-day figures:</strong> Daily figures above reflect today's single ET₀ value, whereas the 2025 Historical Comparison in Simulation evaluates all 365 varying seasonal weather days, and the Reports pumping estimator scales a single day by 365× as a quick screen."
      }</li>
            </ul>
          </details>

          <details class="og-details">
            <summary>🔎 ${esc(tr("why_review_low_title"))}</summary>
            <ul class="bullet-list">
              <li>${state.lang === "ar"
        ? "تقليل الري يقلل مياه غسل الأملاح وقد يرفع ملوحة الجذور تدريجياً."
        : "Reducing irrigation lowers salt flushing and can gradually raise root-zone salinity."
      }</li>
              <li>${state.lang === "ar"
        ? "النموذج لا يقيس مباشرة فحص التربة المخبري (ECe) أو الصرف تحت السطحي."
        : "The steady-state model cannot directly measure laboratory soil salinity (ECe) or subsurface drainage."
      }</li>
            </ul>
          </details>

          <details class="og-details">
            <summary>📖 ${esc(tr("glossary_title"))}</summary>
            <ul class="bullet-list">
              <li>${state.lang === "ar" ? "<strong>الري المرجعي:</strong> كمية المياه اليومية المطبقة حالياً." : "<strong>Baseline irrigation:</strong> the daily water amount currently applied on your farm."}</li>
              <li>${state.lang === "ar" ? "<strong>غسل الأملاح (Leaching):</strong> مياه إضافية لطرد الأملاح أسفل الجذور." : "<strong>Leaching:</strong> extra water added above crop demand to flush salts below the roots."}</li>
              <li>${state.lang === "ar" ? "<strong>ECw مقابل ECe:</strong> ملوحة مياه البئر تختلف عن فحص التربة المخبري ولا يُخلط بينهما." : "<strong>ECw vs. ECe:</strong> irrigation water salt and laboratory soil-paste salt are separate measurements and never mixed."}</li>
            </ul>
          </details>

          <details class="og-details">
            <summary>📊 ${esc(tr("tech_expand_title"))}</summary>
            <div class="metrics-4">
              <div class="mini-metric"><span>ETc</span><strong class="ltr-num">${fmtNum(crop.etc_mm_per_day, 2)} mm/d</strong></div>
              <div class="mini-metric"><span>${state.lang === "ar" ? "ملوحة المرجع المقدرة" : "Baseline ECe_ss"}</span><strong class="ltr-num">${bRisk.ece_projected_ds_m != null ? fmtNum(bRisk.ece_projected_ds_m, 2) + " dS/m" : "—"}</strong></div>
              <div class="mini-metric"><span>${state.lang === "ar" ? "نسبة الغسل S0" : "Baseline LF"}</span><strong class="ltr-num">${bRisk.lf != null ? fmtNum(bRisk.lf * 100, 1) + "%" : "—"}</strong></div>
              <div class="mini-metric"><span>${state.lang === "ar" ? "الاحتياج الكلي" : "Total crop demand"}</span><strong class="ltr-num">${fmtNum(cropL)} L/d</strong></div>
            </div>
          </details>
        </div>

        <div class="home-col">
          <section class="card" id="home-hist-2025-card" aria-label="${state.lang === "ar" ? "مقارنة العام التاريخي 2025 — الظفرة" : "2025 Annual Historical Comparison — Al Dhafra"}" style="border-color:#9fc5ad;background:#f4faf6;">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;margin-bottom:6px;">
              <h2 class="section-title" style="margin:0;font-size:1.05rem;">📅 ${state.lang === "ar" ? "مقارنة 2025 السنوية (ليوا، 365 يوماً)" : "2025 Full-Year Comparison (Liwa, 365 Days)"}</h2>
              <span class="pill pill-sim">${state.lang === "ar" ? "سيناريو تجريبي — ليس وفراً ميدانياً مقاساً" : "Synthetic benchmark · Not measured field savings"}</span>
            </div>
            <p class="muted" style="margin:0 0 8px;font-size:0.84rem;">${state.lang === "ar"
        ? "في سيناريو الري المفرط (طقس ليوا التاريخي 2025): المرجعي الثابت 4,380 م³/سنة، واحتياج المحصول فقط 2,690 م³/سنة لكنه يفشل في الملوحة 365/365 يوماً، بينما يخفض OasisGuard الواعي بعدم اليقين الري النمذجي إلى 3,441.8 م³/سنة (−21.42%) مع 0 أيام عجز مائي أو تجاوز ملوحة اسمي (بانتظار مراجعة المختص)."
        : "Synthetic Excess-Irrigation 2025 Liwa benchmark: Fixed baseline 4,380 m³/yr · Crop-only 2,690 m³/yr (365/365 nominal salt-failure days) · Uncertainty-aware OasisGuard 3,441.8 m³/yr (−21.42% modeled reduction, 0 nominal water or salt-failure days; specialist review required)."
      }</p>
            <div style="display:flex;flex-wrap:wrap;gap:8px;">
              <button type="button" class="btn btn-primary" id="btn-home-run-2025-excess" style="flex:1 1 190px;min-height:42px;font-size:0.84rem;">📊 ${state.lang === "ar" ? "شغّل مقارنة 2025 (الري المفرط)" : "Run 2025 Excess-Irrigation Comparison"}</button>
              <button type="button" class="btn btn-outline" id="btn-home-open-2025" style="flex:1 1 160px;min-height:42px;font-size:0.84rem;">🗓️ ${state.lang === "ar" ? "قارن 2025 للمزرعة الحالية" : "Compare 2025 for Active Farm"}</button>
            </div>
          </section>

          <section class="sim-card" aria-label="${esc(tr("sim_card_title"))}">
            <div class="sim-card-head">
              <span aria-hidden="true" style="font-size:1.4rem;">🧪</span>
              <div>
                <h2 class="sim-card-title">${esc(tr("sim_card_title"))}</h2>
                <div class="sim-card-sub">${esc(tr("sim_card_sub"))}</div>
              </div>
            </div>

            <div class="sim-visual-wrap">
              <img src="/static/assets/palm_drip_cutaway.jpg" alt="${esc(tr("sim_card_sub"))}" />
              <span class="sim-visual-chip">${esc(tr("sim_chip"))}</span>
            </div>

            <div class="btn-row">
              <button type="button" class="btn btn-soft" id="btn-home-curr">📅 ${esc(tr("btn_curr_sched"))}</button>
              <button type="button" class="btn btn-soft" id="btn-home-alt">🎚️ ${esc(tr("btn_test_alt"))}</button>
            </div>
            <button type="button" class="btn btn-primary btn-full" id="btn-home-compare">⚖️ ${esc(tr("btn_compare_irrig"))}</button>
          </section>

          <section class="ai-quick-card" aria-label="${esc(tr("ai_quick_title"))}">
            <div class="ai-quick-head">
              <span class="kpi-icon" style="width:36px;height:36px;background:var(--sage-card);border-radius:10px;" aria-hidden="true">✨</span>
              <span>${esc(tr("ai_quick_title"))}</span>
            </div>
            <form class="ai-input-bar" id="home-ai-form">
              <input type="text" id="home-ai-input" placeholder="${esc(tr("ai_quick_placeholder"))}" aria-label="${esc(tr("ai_quick_placeholder"))}" />
              <button type="button" class="icon-btn" id="home-mic-btn" title="Voice input" aria-label="Voice input">
                <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 10a7 7 0 0 0 14 0"/><path d="M12 17v5"/></svg>
              </button>
              <button type="submit" class="btn btn-primary" style="min-height:42px;padding:6px 14px;">${esc(tr("ai_send"))}</button>
            </form>
          </section>
        </div>
      </div>
    `;

    document.getElementById("btn-home-curr").onclick = () => {
      state.simAltMode = "s2_reference";
      navigateTo("simulation");
    };
    document.getElementById("btn-home-alt").onclick = () => {
      state.simAltMode = "best_feasible";
      navigateTo("simulation");
    };
    document.getElementById("btn-home-compare").onclick = () => {
      state.simAltMode = "robust_mc";
      navigateTo("simulation");
    };
    const run2025ExcessBtn = document.getElementById("btn-home-run-2025-excess");
    if (run2025ExcessBtn) {
      run2025ExcessBtn.onclick = () => {
        state.pendingHistSimFocus = true;
        state.pendingHistSimAutoRun = true;
        if (state.sourceId !== "demo:excess") {
          selectSource("demo:excess");
        }
        navigateTo("simulation");
      };
    }
    const open2025Btn = document.getElementById("btn-home-open-2025");
    if (open2025Btn) {
      open2025Btn.onclick = () => {
        state.pendingHistSimFocus = true;
        state.pendingHistSimAutoRun = true;
        navigateTo("simulation");
      };
    }

    const speakBtn = document.getElementById("btn-home-speak");
    const homeVoiceSel = document.getElementById("home-voice-select");
    const homePreviewBtn = document.getElementById("btn-home-voice-preview");
    const homeVoiceStatusEl = document.getElementById("home-voice-status");
    const consentHomeChk = document.getElementById("chk-home-tts-consent");
    if (homeVoiceSel) {
      homeVoiceSel.onchange = (e) => {
        setSelectedVoice(e.target.value);
      };
    }
    if (consentHomeChk) {
      consentHomeChk.onchange = (e) => {
        state.ttsExternalConsent = Boolean(e.target.checked);
      };
    }
    const hasAnyVoice = ("speechSynthesis" in window) || Boolean(state.ttsStatus && state.ttsStatus.ready);
    if (!hasAnyVoice) {
      speakBtn.disabled = true;
      speakBtn.dataset.ttsUnavailable = "true";
      if (homePreviewBtn) {
        homePreviewBtn.disabled = true;
        homePreviewBtn.dataset.ttsUnavailable = "true";
      }
      speakBtn.title = tr("voice_unavail");
    } else {
      if (homePreviewBtn) {
        homePreviewBtn.onclick = () => {
          previewSelectedVoice({
            lang: state.lang,
            statusEl: homeVoiceStatusEl,
            triggerBtn: homePreviewBtn,
            targetKey: "home_preview",
          });
        };
      }
      speakBtn.onclick = () => {
        const riskLabel = tr(`risk_${bRisk.level || "insufficient_evidence"}`);
        const script = state.vfsStaleAnalysis
          ? state.lang === "ar"
            ? `آخر تحليل صالح — بيانات استشعار قديمة. بيانات الاستشعار المحاكاة حالياً غير صالحة أو قديمة أو غير متصلة. آخر ري مرجعي محلل كان ${Math.round(baseL)} لتر يومياً، ولا تُعد التوصيات السابقة حالية؛ يرجى استعادة قياسات صالحة وإعادة التحليل أولاً.`
            : `Last valid analysis — outdated telemetry. Simulated telemetry is currently invalid, stale, or disconnected. The last analyzed baseline irrigation was ${Math.round(baseL)} litres per day. Previous irrigation guidance is withheld until valid measurements are successfully analyzed.`
          : buildHomeSpokenSummary({
              farmName: activeFarmName(),
              cropL,
              perPalmL,
              baseL,
              riskLabel,
              cautionTitle,
              topCheckTitle: nextTitle,
              lang: state.lang,
            });
        speakWithOptionalGemini({
          text: script,
          lang: state.lang,
          statusEl: homeVoiceStatusEl,
          triggerBtn: speakBtn,
          targetKey: "home_summary",
          contentKind: isSyntheticVoiceSource() ? "demo_summary" : "dynamic_answer",
        });
      };
    }
    syncTtsButtonsUI();

    wireVoiceDictation(document.getElementById("home-mic-btn"), document.getElementById("home-ai-input"));

    document.getElementById("home-ai-form").onsubmit = (e) => {
      e.preventDefault();
      const q = document.getElementById("home-ai-input").value.trim();
      if (!q) {
        navigateTo("assistant");
        return;
      }
      navigateTo("assistant");
      sendChatQuestion(q);
    };
  }

  /* ===================== VIEW 2: MY FARM (Config + Weather + SQLite CRUD) ===================== */
  function captureUnsavedFarmDraft() {
    const form = document.getElementById("farm-config-form");
    if (!form) return;
    const val = (id) => document.getElementById(id)?.value ?? "";
    state.unsavedFarmDraft = {
      sourceId: state.sourceId,
      area_m2: val("cfg-area"),
      tree_count: val("cfg-trees"),
      irrigation_method: val("cfg-method"),
      reported_irrigation_l_per_day: val("cfg-base"),
      et0_mm_per_day: val("cfg-et0"),
      kc: val("cfg-kc"),
      efficiency_percent: val("cfg-eff"),
      effective_rain_mm_per_day: val("cfg-rain"),
      rain_origin: val("cfg-rain-orig"),
      salinity_kind: val("cfg-salkind"),
      ec_value_ds_m: val("cfg-ec"),
      measured_at_raw: val("cfg-measured-at"),
      previous_ece_raw: val("cfg-prev-ece"),
      origin: val("cfg-origin"),
      drainage_evidence_confirmed: Boolean(document.getElementById("cfg-drainage")?.checked),
      latitude: val("w-lat"),
      longitude: val("w-lon"),
    };
  }

  function renderMyFarm(root) {
    const c = state.activeConfig;
    const d = state.unsavedFarmDraft && state.unsavedFarmDraft.sourceId === state.sourceId ? state.unsavedFarmDraft : null;
    const v = (key, fallback) => (d && d[key] !== undefined ? d[key] : fallback);
    const isAr = state.lang === "ar";
    const wDays = state.weatherMeta?.days || [];

    root.innerHTML = `
      <div class="section-stack">
        ${renderVfsStaleBanner(isAr)}
        ${state.vfsSyncedOverride
          ? `<div class="caution-banner" role="note" id="myfarm-sim-telem-note">
               <span aria-hidden="true">📡</span>
               <div><strong>${isAr ? "بيانات استشعار محاكاة نشطة حالياً (SIMULATED TELEMETRY)" : "Active SIMULATED TELEMETRY Snapshot"}:</strong> ${
                 isAr
                   ? "الحقول أدناه هي مدخلات المزرعة اليدوية القابلة للتعديل. الضغط على «تطبيق وحساب» سيفصل المحاكاة ويعيد التحليل بناءً على القيم اليدوية أدناه."
                   : "The fields below are editable manual farm inputs. Submitting this form will exit simulated telemetry and recalculate from your manual inputs."
               }</div>
             </div>`
          : ""
        }
        <div class="card">
          <h2 class="section-title">🌴 ${esc(tr("nav_my_farm"))}</h2>
          <p class="muted">${esc(tr("my_farm_onboard"))}</p>
          <form id="farm-config-form" novalidate style="margin-top:14px;">
            <div class="form-grid">
              <div class="field">
                <label for="cfg-area">${isAr ? "المساحة (م²)" : "Area (m²)"}</label>
                <input id="cfg-area" type="number" min="1" step="any" required value="${esc(v("area_m2", c.area_m2))}" />
              </div>
              <div class="field">
                <label for="cfg-trees">${isAr ? "عدد النخيل" : "Date palms"}</label>
                <input id="cfg-trees" type="number" min="1" step="1" required value="${esc(v("tree_count", c.tree_count))}" />
              </div>
              <div class="field">
                <label for="cfg-method">${isAr ? "طريقة الري" : "Irrigation method"}</label>
                <select id="cfg-method">
                  <option value="drip" ${v("irrigation_method", c.irrigation_method) === "drip" ? "selected" : ""}>${isAr ? "تنقيط (عالي التردد)" : "Drip (high-frequency)"}</option>
                  <option value="bubbler" ${v("irrigation_method", c.irrigation_method) === "bubbler" ? "selected" : ""}>${isAr ? "ببلر (موضعي)" : "Bubbler (localized)"}</option>
                  <option value="flood_basin" ${v("irrigation_method", c.irrigation_method) === "flood_basin" ? "selected" : ""}>${isAr ? "غمر / أحواض (تقليدي)" : "Flood / basin (conventional)"}</option>
                  <option value="sprinkler" ${v("irrigation_method", c.irrigation_method) === "sprinkler" ? "selected" : ""}>${isAr ? "رشاشات (تقليدي)" : "Sprinkler (conventional)"}</option>
                </select>
              </div>
              <div class="field">
                <label for="cfg-base">${isAr ? "الري الحالي / المرجعي (لتر/يوم)" : "Current baseline irrigation (L/day)"}</label>
                <input id="cfg-base" type="number" min="0" step="any" required value="${esc(v("reported_irrigation_l_per_day", c.reported_irrigation_l_per_day))}" />
              </div>
              <div class="field">
                <label for="cfg-et0">${isAr ? "البخر المرجعي ET₀ (مم/يوم)" : "Reference ET₀ (mm/day)"}</label>
                <input id="cfg-et0" type="number" min="0" max="30" step="any" required value="${esc(v("et0_mm_per_day", c.et0_mm_per_day))}" />
              </div>
              <div class="field">
                <label for="cfg-kc">${isAr ? "معامل المحصول Kc" : "Crop coefficient (Kc)"}</label>
                <input id="cfg-kc" type="number" min="0" max="2" step="any" required value="${esc(v("kc", c.kc))}" />
              </div>
              <div class="field">
                <label for="cfg-eff">${isAr ? "كفاءة الري (%)" : "Application efficiency (%)"}</label>
                <input id="cfg-eff" type="number" min="1" max="100" step="any" required value="${esc(v("efficiency_percent", c.efficiency_percent))}" />
              </div>
              <div class="field">
                <label for="cfg-rain">${isAr ? "الأمطار الفعالة (مم/يوم)" : "Effective rain (mm/day)"}</label>
                <input id="cfg-rain" type="number" min="0" step="any" required value="${esc(v("effective_rain_mm_per_day", c.effective_rain_mm_per_day))}" />
              </div>
              <div class="field">
                <label for="cfg-rain-orig">${isAr ? "مصدر الأمطار الفعالة" : "Effective rain source"}</label>
                <select id="cfg-rain-orig">
                  <option value="synthetic_demonstration" ${v("rain_origin", c.rain_origin) === "synthetic_demonstration" ? "selected" : ""}>${isAr ? "محاكاة افتراضية" : "Demo / synthetic"}</option>
                  <option value="measured" ${v("rain_origin", c.rain_origin) === "measured" ? "selected" : ""}>${isAr ? "قياس ميداني" : "Measured observation"}</option>
                  <option value="weather_model" ${v("rain_origin", c.rain_origin) === "weather_model" ? "selected" : ""}>${isAr ? "نموذج طقس" : "Weather model"}</option>
                </select>
              </div>
              <div class="field">
                <label for="cfg-salkind">${isAr ? "نوع قياس الملوحة (فصل صارم)" : "Salinity measurement kind (strict separation)"}</label>
                <select id="cfg-salkind">
                  <option value="ecw" ${v("salinity_kind", c.salinity_kind) === "ecw" ? "selected" : ""}>${isAr ? "ملوحة مياه الري ECw" : "Irrigation water ECw"}</option>
                  <option value="ece" ${v("salinity_kind", c.salinity_kind) === "ece" ? "selected" : ""}>${isAr ? "فحص تربة مخبري ECe" : "Lab saturated-paste soil ECe"}</option>
                  <option value="bulk_sensor" ${v("salinity_kind", c.salinity_kind) === "bulk_sensor" ? "selected" : ""}>${isAr ? "مستشعر خام EC_bulk" : "Raw bulk sensor EC"}</option>
                </select>
              </div>
              <div class="field">
                <label for="cfg-ec">${isAr ? "قراءة الملوحة (dS/m)" : "Salinity reading (dS/m)"}</label>
                <input id="cfg-ec" type="number" min="0" max="40" step="any" required value="${esc(v("ec_value_ds_m", c.ec_value_ds_m))}" />
              </div>
              <div class="field" id="cfg-date-wrap" ${v("salinity_kind", c.salinity_kind) === "ece" ? "" : "hidden"}>
                <label for="cfg-measured-at">${isAr ? "تاريخ فحص ECe المخبري (اختياري)" : "Lab ECe sampling date (optional)"}</label>
                <input id="cfg-measured-at" type="date" value="${esc(v("measured_at_raw", c.measured_at ? c.measured_at.slice(0, 10) : ""))}" />
              </div>
              <div class="field" id="cfg-prev-ece-wrap" ${v("salinity_kind", c.salinity_kind) === "ece" ? "" : "hidden"}>
                <label for="cfg-prev-ece">${isAr ? "قراءة ECe مخبرية سابقة (اختياري، dS/m)" : "Previous lab ECe reading (optional, dS/m)"}</label>
                <input id="cfg-prev-ece" type="number" min="0" max="40" step="any" placeholder="${isAr ? "يُترك فارغاً إذا لم يوجد" : "Leave blank if none"}" value="${esc(v("previous_ece_raw", c.previous_ece_ds_m != null ? c.previous_ece_ds_m : ""))}" />
              </div>
              <div class="field">
                <label for="cfg-origin">${isAr ? "نوع السجل" : "Input origin"}</label>
                <select id="cfg-origin">
                  <option value="synthetic_demonstration" ${v("origin", c.origin) === "synthetic_demonstration" ? "selected" : ""}>${isAr ? "بيانات محاكاة تجريبية" : "Demo input (synthetic)"}</option>
                  <option value="measured" ${v("origin", c.origin) !== "synthetic_demonstration" ? "selected" : ""}>${isAr ? "بيانات مزرعة حقيقية" : "Manual real-farm data"}</option>
                </select>
              </div>
              <div class="field" style="justify-content:center;">
                <label style="display:flex;align-items:center;gap:8px;cursor:pointer;">
                  <input id="cfg-drainage" type="checkbox" style="width:20px;min-height:20px;" ${v("drainage_evidence_confirmed", c.drainage_evidence_confirmed) ? "checked" : ""} />
                  <span>${isAr ? "تم تأكيد الصرف الميداني أسفل الجذور" : "Field subsurface drainage confirmed"}</span>
                </label>
              </div>
            </div>
            <div id="farm-validation-summary" class="form-validation-summary" hidden role="alert" aria-live="polite"></div>
            <div style="margin-top:16px;display:flex;flex-wrap:wrap;gap:10px;">
              <button type="submit" class="btn btn-primary">✓ ${esc(tr("apply_calc_btn"))}</button>
            </div>
          </form>
        </div>

        <div class="card">
          <h2 class="section-title">🌤️ ${isAr ? "الطقس والبخر المرجعي (Open-Meteo / هارجريفز)" : "Live Weather & Offline ET₀ Fallback"}</h2>
          <div class="form-grid" style="margin-bottom:12px;">
            <div class="field"><label for="w-lat">${isAr ? "خط العرض" : "Latitude"}</label><input id="w-lat" type="number" min="-90" max="90" step="any" value="${esc(v("latitude", c.latitude ?? 23.652))}" /></div>
            <div class="field"><label for="w-lon">${isAr ? "خط الطول" : "Longitude"}</label><input id="w-lon" type="number" min="-180" max="180" step="any" value="${esc(v("longitude", c.longitude ?? 53.706))}" /></div>
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:10px;">
            <button type="button" class="btn btn-primary" id="btn-fetch-om">🌐 ${esc(tr("weather_fetch_btn"))}</button>
            <button type="button" class="btn btn-soft" id="btn-fetch-hg">🌡️ ${esc(tr("weather_harg_btn"))}</button>
          </div>
          <p class="muted" id="weather-note" style="margin-top:10px;">${esc(formatWeatherNote(isAr))}</p>
          ${wDays.length
        ? `<div class="table-wrap" style="margin-top:10px;"><table class="og-table">
                  <thead><tr><th>${isAr ? "التاريخ" : "Date"}</th><th>ET₀ (mm/d)</th><th>Tmax (°C)</th><th>Tmin (°C)</th><th>${isAr ? "مطر النموذج (مم)" : "Model Rain (mm)"}</th></tr></thead>
                  <tbody>${wDays
          .map(
            (d) =>
              `<tr><td class="ltr-num">${esc(d.date)}</td><td class="ltr-num">${fmtNum(d.et0_fao_evapotranspiration_mm, 2)}</td><td class="ltr-num">${d.temperature_2m_max_c ?? "—"}</td><td class="ltr-num">${d.temperature_2m_min_c ?? "—"}</td><td class="ltr-num">${d.precipitation_sum_mm ?? "—"}</td></tr>`
          )
          .join("")}</tbody></table></div>`
        : ""
      }
        </div>

        <div class="card">
          <h2 class="section-title">💾 ${isAr ? "حفظ ملفات المزارع في SQLite" : "Saved Farm Profiles (SQLite)"}</h2>
          <form id="create-farm-form" style="margin-top:10px;">
            <div class="form-grid">
              <div class="field"><label for="nf-name">${isAr ? "اسم المزرعة" : "Farm name"}</label><input id="nf-name" type="text" required value="${isAr ? "كتلة نخيل الظفرة" : "My Al Dhafra Palm Block"}" /></div>
              <div class="field"><label for="nf-notes">${isAr ? "ملاحظات" : "Notes"}</label><input id="nf-notes" type="text" value="${isAr ? "تم الإنشاء من التطبيق" : "Created in OasisGuard responsive app"}" /></div>
            </div>
            <div style="margin-top:12px;display:flex;gap:10px;flex-wrap:wrap;">
              <button type="submit" class="btn btn-primary">+ ${esc(tr("create_farm_btn"))}</button>
            </div>
          </form>
          ${state.farms.length
        ? `<div class="table-wrap" style="margin-top:14px;"><table class="og-table">
                  <thead><tr><th>${isAr ? "الاسم" : "Name"}</th><th>m²</th><th>${isAr ? "النخيل" : "Palms"}</th><th>${isAr ? "الري المرجعي" : "Baseline"}</th><th>${isAr ? "المصدر" : "Origin"}</th><th></th></tr></thead>
                  <tbody>${state.farms
          .map(
            (f) => `<tr>
                        <td><strong>${esc(f.name)}</strong></td>
                        <td class="ltr-num">${fmtNum(f.area_m2)}</td>
                        <td class="ltr-num">${fmtNum(f.tree_count || 50)}</td>
                        <td class="ltr-num">${fmtNum(f.baseline_daily_liters || 8000)} L/d</td>
                        <td>${esc(f.origin)}</td>
                        <td>
                          <button type="button" class="btn btn-soft" data-load-farm="${esc(f.id)}" style="min-height:38px;padding:4px 10px;font-size:0.8rem;">${isAr ? "تحميل" : "Load"}</button>
                          ${f.id !== "demo-al-dhafra"
                ? `<button type="button" class="btn btn-danger" data-del-farm="${esc(f.id)}" style="min-height:38px;padding:4px 10px;font-size:0.8rem;">✕</button>`
                : ""
              }
                        </td>
                      </tr>`
          )
          .join("")}</tbody></table></div>`
        : ""
      }
        </div>
      </div>
    `;

    function setFieldFeedback(inputId, kind, msg) {
      const input = document.getElementById(inputId);
      if (!input) return;
      const field = input.closest(".field");
      const fbId = `${inputId}-feedback`;
      let fb = document.getElementById(fbId);
      if (field) {
        field.classList.remove("field-invalid", "field-warning");
      }
      input.removeAttribute("aria-invalid");
      input.removeAttribute("aria-describedby");
      if (!msg) {
        if (fb) fb.remove();
        return;
      }
      if (!fb && field) {
        fb = document.createElement("div");
        fb.id = fbId;
        field.appendChild(fb);
      }
      if (fb) {
        fb.className = `field-feedback ${kind === "error" ? "is-error" : "is-warning"}`;
        fb.setAttribute("role", kind === "error" ? "alert" : "status");
        fb.textContent = msg;
        input.setAttribute("aria-describedby", fbId);
      }
      if (field) {
        field.classList.add(kind === "error" ? "field-invalid" : "field-warning");
      }
      if (kind === "error") {
        input.setAttribute("aria-invalid", "true");
      }
    }

    function readNumField(inputId) {
      const raw = (document.getElementById(inputId)?.value ?? "").trim();
      if (raw === "") return { empty: true, raw, num: NaN };
      const num = Number(raw);
      return { empty: false, raw, num };
    }

    function validateFarmFormInputs() {
      const errors = [];
      const warnings = [];
      const record = (id, kind, msg) => {
        setFieldFeedback(id, kind, msg);
        if (kind === "error") errors.push({ id, msg });
        else if (kind === "warning") warnings.push({ id, msg });
      };
      const clear = (id) => setFieldFeedback(id, null, "");

      const area = readNumField("cfg-area");
      const trees = readNumField("cfg-trees");
      const base = readNumField("cfg-base");
      const et0 = readNumField("cfg-et0");
      const kc = readNumField("cfg-kc");
      const eff = readNumField("cfg-eff");
      const rain = readNumField("cfg-rain");
      const ec = readNumField("cfg-ec");
      const salKind = document.getElementById("cfg-salkind")?.value || "ecw";
      const prevEce = readNumField("cfg-prev-ece");

      // 1. Area (gt 0)
      if (area.empty || !Number.isFinite(area.num) || area.num <= 0) {
        record("cfg-area", "error", isAr ? "أدخل مساحة مزرعة صالحة أكبر من 0 م²." : "Enter a valid farm area greater than 0 m².");
      } else if (area.num < 100 || area.num > 500000) {
        record("cfg-area", "warning", isAr ? "قيمة غير معتادة لكنها مقبولة: يرجى التأكد من المساحة بالمتر المربع." : "Unusual but valid value: verify farm area in m².");
      } else {
        clear("cfg-area");
      }

      // 2. Date palms (integer gt 0)
      if (trees.empty || !Number.isFinite(trees.num) || trees.num <= 0 || !Number.isInteger(trees.num)) {
        record("cfg-trees", "error", isAr ? "أدخل عدداً صحيحاً للنخيل (1 على الأقل)." : "Enter a whole number of date palms (at least 1).");
      } else if (trees.num > 5000 || (Number.isFinite(area.num) && area.num > 0 && area.num / trees.num < 9)) {
        record("cfg-trees", "warning", isAr ? "قيمة غير معتادة لكنها مقبولة: كثافة أو عدد نخيل مرتفع." : "Unusual but valid value: high palm count or tight spacing.");
      } else {
        clear("cfg-trees");
      }

      // 3. Baseline irrigation (ge 0)
      if (base.empty || !Number.isFinite(base.num) || base.num < 0) {
        record("cfg-base", "error", isAr ? "يجب أن يكون الري الحالي صفراً أو قيمة موجبة (لتر/يوم)." : "Current irrigation must be 0 or greater (L/day).");
      } else if (base.num === 0 || (Number.isFinite(trees.num) && trees.num > 0 && base.num > trees.num * 500) || base.num > 500000) {
        record("cfg-base", "warning", isAr ? "قيمة غير معتادة لكنها مقبولة: راجع حجم الري اليومي باللتر." : "Unusual but valid value: double-check daily irrigation in liters.");
      } else {
        clear("cfg-base");
      }

      // 4. ET0 (0..30 mm/day)
      if (et0.empty || !Number.isFinite(et0.num) || et0.num < 0 || et0.num > 30) {
        record("cfg-et0", "error", isAr ? "يجب أن يكون ET₀ بين 0 و 30 مم/يوم." : "Reference ET₀ must be between 0 and 30 mm/day.");
      } else if (et0.num < 1 || et0.num > 15) {
        record("cfg-et0", "warning", isAr ? "قيمة ET₀ غير معتادة لكنها مقبولة للتحليل." : "Unusual ET₀ value, but valid for analysis.");
      } else {
        clear("cfg-et0");
      }

      // 5. Kc (0..2)
      if (kc.empty || !Number.isFinite(kc.num) || kc.num < 0 || kc.num > 2) {
        record("cfg-kc", "error", isAr ? "يجب أن يكون معامل المحصول Kc بين 0 و 2." : "Crop coefficient Kc must be between 0 and 2.");
      } else if (kc.num < 0.5 || kc.num > 1.3) {
        record("cfg-kc", "warning", isAr ? "معامل Kc غير معتاد لنخيل التمر لكنه مقبول." : "Unusual Kc for date palms, but valid.");
      } else {
        clear("cfg-kc");
      }

      // 6. Application efficiency (>0..100%)
      if (eff.empty || !Number.isFinite(eff.num) || eff.num <= 0 || eff.num > 100) {
        record("cfg-eff", "error", isAr ? "يجب أن تكون كفاءة الري أكبر من 0% وحتى 100%." : "Application efficiency must be greater than 0% and at most 100%.");
      } else if (eff.num < 40) {
        record("cfg-eff", "warning", isAr ? "كفاءة ري منخفضة بشكل غير معتاد لكنها صالحة للحساب." : "Unusually low efficiency, but valid for calculation.");
      } else {
        clear("cfg-eff");
      }

      // 7. Effective rain (>= 0)
      if (rain.empty || !Number.isFinite(rain.num) || rain.num < 0) {
        record("cfg-rain", "error", isAr ? "يجب أن تكون الأمطار الفعالة صفراً أو قيمة موجبة." : "Effective rain must be 0 or greater.");
      } else if (rain.num > 50) {
        record("cfg-rain", "warning", isAr ? "أمطار يومية مرتفعة بشكل غير معتاد لكنها صالحة." : "Unusually high daily rainfall, but valid.");
      } else {
        clear("cfg-rain");
      }

      // 8. Salinity reading (0..40 dS/m)
      if (ec.empty || !Number.isFinite(ec.num) || ec.num < 0 || ec.num > 40) {
        record("cfg-ec", "error", isAr ? "يجب أن تكون قراءة الملوحة بين 0 و 40 dS/m." : "Salinity reading must be between 0 and 40 dS/m.");
      } else if (ec.num > 15) {
        record("cfg-ec", "warning", isAr ? "ملوحة مرتفعة جداً (صالحة للحساب وقد تفعّل قفل الأمان)." : "Extreme salinity (valid for calculation; may trigger safety lockout).");
      } else {
        clear("cfg-ec");
      }

      // 9. Optional previous lab ECe (0..40 dS/m when ECe selected)
      if (salKind === "ece" && !prevEce.empty) {
        if (!Number.isFinite(prevEce.num) || prevEce.num < 0 || prevEce.num > 40) {
          record("cfg-prev-ece", "error", isAr ? "يجب أن تكون قراءة ECe السابقة بين 0 و 40 dS/m." : "Previous lab ECe must be between 0 and 40 dS/m.");
        } else {
          clear("cfg-prev-ece");
        }
      } else {
        clear("cfg-prev-ece");
      }

      const summaryEl = document.getElementById("farm-validation-summary");
      if (summaryEl) {
        if (errors.length) {
          summaryEl.className = "form-validation-summary is-error";
          summaryEl.textContent = isAr
            ? `يرجى تصحيح ${errors.length} حقل/حقول محددة أدناه. تم الاحتفاظ بالبيانات المدخلة.`
            : `Please fix ${errors.length} highlighted field(s) above. Your entered values have been retained.`;
          summaryEl.hidden = false;
        } else if (warnings.length) {
          summaryEl.className = "form-validation-summary is-warning";
          summaryEl.textContent = isAr
            ? `توجد ${warnings.length} قيمة غير معتادة لكنها صالحة — يمكنك المتابعة في الحساب أو مراجعتها.`
            : `${warnings.length} unusual but valid value(s) detected — you may still calculate or review them.`;
          summaryEl.hidden = false;
        } else {
          summaryEl.hidden = true;
          summaryEl.textContent = "";
        }
      }

      return { valid: errors.length === 0, errors, warnings };
    }

    function validateWeatherCoords() {
      const lat = readNumField("w-lat");
      const lon = readNumField("w-lon");
      let ok = true;
      if (lat.empty || !Number.isFinite(lat.num) || lat.num < -90 || lat.num > 90) {
        setFieldFeedback("w-lat", "error", isAr ? "يجب أن يكون خط العرض بين -90 و 90." : "Latitude must be between -90 and 90.");
        ok = false;
      } else {
        setFieldFeedback("w-lat", null, "");
      }
      if (lon.empty || !Number.isFinite(lon.num) || lon.num < -180 || lon.num > 180) {
        setFieldFeedback("w-lon", "error", isAr ? "يجب أن يكون خط الطول بين -180 و 180." : "Longitude must be between -180 and 180.");
        ok = false;
      } else {
        setFieldFeedback("w-lon", null, "");
      }
      return ok;
    }

    document.getElementById("cfg-salkind").onchange = (e) => {
      const isEce = e.target.value === "ece";
      document.getElementById("cfg-date-wrap").hidden = !isEce;
      const prevWrap = document.getElementById("cfg-prev-ece-wrap");
      if (prevWrap) prevWrap.hidden = !isEce;
      captureUnsavedFarmDraft();
      validateFarmFormInputs();
    };

    const farmFormEl = document.getElementById("farm-config-form");
    const syncDraftAndValidate = () => {
      captureUnsavedFarmDraft();
      validateFarmFormInputs();
    };
    farmFormEl.addEventListener("input", syncDraftAndValidate);
    farmFormEl.addEventListener("change", syncDraftAndValidate);
    document.getElementById("w-lat")?.addEventListener("input", () => { captureUnsavedFarmDraft(); validateWeatherCoords(); });
    document.getElementById("w-lon")?.addEventListener("input", () => { captureUnsavedFarmDraft(); validateWeatherCoords(); });
    validateFarmFormInputs();
    if (d) validateWeatherCoords();

    document.getElementById("farm-config-form").onsubmit = (e) => {
      e.preventDefault();
      captureUnsavedFarmDraft();
      setLoading(true, "validating");
      const check = validateFarmFormInputs();
      if (!check.valid) {
        setLoading(false);
        const firstBad = document.getElementById(check.errors[0].id);
        if (firstBad) firstBad.focus();
        return;
      }
      state.unsavedFarmDraft = null;
      const dateStr = document.getElementById("cfg-measured-at").value;
      const prevEceRaw = (document.getElementById("cfg-prev-ece")?.value || "").trim();
      state.activeConfig = {
        ...state.activeConfig,
        area_m2: Number(document.getElementById("cfg-area").value),
        tree_count: Number(document.getElementById("cfg-trees").value),
        irrigation_method: document.getElementById("cfg-method").value,
        reported_irrigation_l_per_day: Number(document.getElementById("cfg-base").value),
        et0_mm_per_day: Number(document.getElementById("cfg-et0").value),
        kc: Number(document.getElementById("cfg-kc").value),
        efficiency_percent: Number(document.getElementById("cfg-eff").value),
        effective_rain_mm_per_day: Number(document.getElementById("cfg-rain").value),
        rain_origin: document.getElementById("cfg-rain-orig").value,
        salinity_kind: document.getElementById("cfg-salkind").value,
        ec_value_ds_m: Number(document.getElementById("cfg-ec").value),
        measured_at: dateStr ? `${dateStr}T00:00:00Z` : null,
        previous_ece_ds_m: prevEceRaw !== "" ? Number(prevEceRaw) : null,
        origin: document.getElementById("cfg-origin").value,
        drainage_evidence_confirmed: document.getElementById("cfg-drainage").checked,
      };
      state.vfsSyncedOverride = null;
      state.vfsPipelineResult = null;
      state.vfsStaleAnalysis = null;
      state.histSim = null;
      refreshAnalysis();
    };

    document.getElementById("btn-fetch-om").onclick = async () => {
      if (!validateWeatherCoords()) return;
      setLoading(true, "connecting");
      setError(null);
      try {
        const lat = Number(document.getElementById("w-lat").value);
        const lon = Number(document.getElementById("w-lon").value);
        const w = await apiJson(`/weather/resolve?latitude=${lat}&longitude=${lon}&forecast_days=3&mode=auto`);
        state.weatherMeta = w;
        state.activeConfig.latitude = lat;
        state.activeConfig.longitude = lon;
        if (w.days && w.days[0]) {
          state.activeConfig.et0_mm_per_day = Number(w.days[0].et0_fao_evapotranspiration_mm);
        }
        if (state.unsavedFarmDraft && state.unsavedFarmDraft.sourceId === state.sourceId) {
          state.unsavedFarmDraft.et0_mm_per_day = String(state.activeConfig.et0_mm_per_day);
          state.unsavedFarmDraft.latitude = String(lat);
          state.unsavedFarmDraft.longitude = String(lon);
        }
        state.vfsSyncedOverride = null;
        state.vfsStaleAnalysis = null;
        state.histSim = null;
        await refreshAnalysis();
      } catch (err) {
        setError(err.message);
        setLoading(false);
      }
    };

    document.getElementById("btn-fetch-hg").onclick = async () => {
      if (!validateWeatherCoords()) return;
      setLoading(true, "connecting");
      setError(null);
      try {
        const lat = Number(document.getElementById("w-lat").value);
        const lon = Number(document.getElementById("w-lon").value);
        const w = await apiJson(`/weather/resolve?latitude=${lat}&longitude=${lon}&mode=hargreaves&tmax_c=39&tmin_c=25`);
        state.weatherMeta = w;
        if (w.days && w.days[0]) {
          state.activeConfig.et0_mm_per_day = Number(w.days[0].et0_fao_evapotranspiration_mm);
        }
        state.vfsSyncedOverride = null;
        state.vfsStaleAnalysis = null;
        state.histSim = null;
        await refreshAnalysis();
      } catch (err) {
        setError(err.message);
        setLoading(false);
      }
    };

    document.getElementById("create-farm-form").onsubmit = async (e) => {
      e.preventDefault();
      setLoading(true);
      setError(null);
      try {
        const created = await apiJson("/farms", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            name: document.getElementById("nf-name").value.trim(),
            notes: document.getElementById("nf-notes").value.trim(),
            origin: "measured",
            area_m2: Number(state.activeConfig.area_m2 || 1000),
            tree_count: Number(state.activeConfig.tree_count || 50),
            irrigation_method: state.activeConfig.irrigation_method || "drip",
            preferred_kc: Number(state.activeConfig.kc || 0.9),
            preferred_efficiency_percent: Number(state.activeConfig.efficiency_percent || 80),
            baseline_daily_liters: Number(state.activeConfig.reported_irrigation_l_per_day || 8000),
            latitude: Number(state.activeConfig.latitude ?? 23.652),
            longitude: Number(state.activeConfig.longitude ?? 53.706),
            ece_alert_ds_m: 4.0,
            ecw_alert_ds_m: 2.7,
          }),
        });
        await loadFarms();
        selectSource("farm:" + created.id);
      } catch (err) {
        setError(err.message);
        setLoading(false);
      }
    };

    root.querySelectorAll("[data-load-farm]").forEach((btn) => {
      btn.onclick = () => selectSource("farm:" + btn.getAttribute("data-load-farm"));
    });
    root.querySelectorAll("[data-del-farm]").forEach((btn) => {
      btn.onclick = async () => {
        try {
          await apiFetch("/farms/" + btn.getAttribute("data-del-farm"), { method: "DELETE" });
          await loadFarms();
          selectSource("demo:normal");
        } catch (err) {
          setError(err.message);
        }
      };
    });
  }

  /* ===================== VIEW 3: INTERACTIVE VIRTUAL FARM SIMULATION ===================== */
  function renderSimulation(root) {
    const vf = state.vfState;
    const c = state.activeConfig;
    const isAr = state.lang === "ar";
    if (!vf) {
      root.innerHTML = `<div class="card"><p class="muted">${esc(tr("loading_msg"))}</p></div>`;
      return;
    }
    const panels = [vf.baseline, vf.alternative].filter(Boolean);
    const hist = vf.historical_weather;
    const playDays = hist?.days || state.weatherMeta?.days || [];

    root.innerHTML = `
      <div class="section-stack">
        <div class="caution-banner" role="note">
          <span aria-hidden="true">ℹ️</span>
          <div>${esc(tr("sim_disclaimer"))}</div>
        </div>

        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:10px;">
            <h2 class="section-title" style="margin:0;">🎛️ ${esc(tr("sim_controls_title"))}</h2>
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
              <button type="button" class="btn btn-soft" data-sim-preset="demo:normal" style="min-height:40px;">${isAr ? "ظروف عادية" : "Normal"}</button>
              <button type="button" class="btn btn-soft" data-sim-preset="demo:excess" style="min-height:40px;">${isAr ? "ري مفرط" : "Excess"}</button>
              <button type="button" class="btn btn-soft" data-sim-preset="demo:high_salinity" style="min-height:40px;">${isAr ? "ملوحة عالية" : "High salinity"}</button>
              <button type="button" class="btn btn-outline" id="btn-sim-toggle" style="min-height:40px;">⏯ ${esc(tr("sim_pause"))}</button>
            </div>
          </div>

          <div class="form-grid">
            <div class="field">
              <label for="sim-base">${isAr ? "كمية الري (لتر/يوم)" : "Irrigation volume (L/day)"}: <strong class="ltr-num" id="val-sim-base">${fmtNum(c.reported_irrigation_l_per_day)}</strong></label>
              <input id="sim-base" type="range" min="1000" max="22000" step="250" value="${esc(c.reported_irrigation_l_per_day)}" />
            </div>
            <div class="field">
              <label for="sim-ecw">${isAr ? "ملوحة المياه ECw (dS/m)" : "Water ECw (dS/m)"}: <strong class="ltr-num" id="val-sim-ecw">${fmtNum(c.ec_value_ds_m, 1)}</strong></label>
              <input id="sim-ecw" type="range" min="0.2" max="14.0" step="0.1" value="${esc(c.ec_value_ds_m)}" />
            </div>
            <div class="field">
              <label for="sim-et0">${isAr ? "الطقس ET₀ (مم/يوم)" : "Weather ET₀ (mm/day)"}: <strong class="ltr-num" id="val-sim-et0">${fmtNum(c.et0_mm_per_day, 2)}</strong></label>
              <input id="sim-et0" type="range" min="1.0" max="14.0" step="0.05" value="${esc(c.et0_mm_per_day)}" />
              <div class="chip-row" style="margin-top:6px;gap:6px;" role="group" aria-label="${isAr ? "مواسم الظفرة السريعة (متوسطات ليوا 2025)" : "Al Dhafra seasonal ET₀ presets (2025 Liwa ERA5 means)"}">
                <button type="button" class="btn btn-soft" data-season-et0="4.05" style="min-height:40px;min-width:44px;padding:6px 10px;font-size:0.78rem;">❄️ ${isAr ? "شتاء 4.05" : "Winter 4.05"}</button>
                <button type="button" class="btn btn-soft" data-season-et0="8.26" style="min-height:40px;min-width:44px;padding:6px 10px;font-size:0.78rem;">🌱 ${isAr ? "ربيع 8.26" : "Spring 8.26"}</button>
                <button type="button" class="btn btn-soft" data-season-et0="9.35" style="min-height:40px;min-width:44px;padding:6px 10px;font-size:0.78rem;">☀️ ${isAr ? "صيف 9.35" : "Summer 9.35"}</button>
                <button type="button" class="btn btn-soft" data-season-et0="6.10" style="min-height:40px;min-width:44px;padding:6px 10px;font-size:0.78rem;">🍂 ${isAr ? "خريف 6.10" : "Autumn 6.10"}</button>
              </div>
            </div>
            <div class="field">
              <label for="sim-trees">${isAr ? "عدد النخيل" : "Palm count"}: <strong class="ltr-num" id="val-sim-trees">${fmtNum(c.tree_count)}</strong></label>
              <input id="sim-trees" type="range" min="5" max="250" step="5" value="${esc(c.tree_count)}" />
            </div>
            <div class="field">
              <label for="sim-eff">${isAr ? "كفاءة الري (%)" : "Efficiency (%)"}: <strong class="ltr-num" id="val-sim-eff">${fmtNum(c.efficiency_percent)}%</strong></label>
              <input id="sim-eff" type="range" min="50" max="98" step="1" value="${esc(c.efficiency_percent)}" />
            </div>
            <div class="field">
              <label for="sim-alt-mode">${esc(tr("sim_compare_label"))}</label>
              <select id="sim-alt-mode">
                <option value="robust_mc" ${state.simAltMode === "robust_mc" ? "selected" : ""}>${esc(tr("sim_mode_robust"))}</option>
                <option value="best_feasible" ${state.simAltMode === "best_feasible" ? "selected" : ""}>${esc(tr("sim_mode_feasible"))}</option>
                <option value="s2_reference" ${state.simAltMode === "s2_reference" ? "selected" : ""}>${esc(tr("sim_mode_s2"))}</option>
              </select>
            </div>
          </div>

          <details class="og-details" style="margin-top:12px;" ${state.simPlaybackOverride ? "open" : ""}>
            <summary>🗓️ ${esc(tr("sim_playback_title"))}</summary>
            ${playDays.length
        ? `<p class="muted">${esc(
          hist
            ? tr("sim_playback_hist", { range: hist.date_range, attr: hist.attribution })
            : tr("sim_playback_live", { n: playDays.length })
        )}</p>
                  ${state.simPlaybackOverride
          ? `<div class="caution-banner" style="margin-top:8px;padding:10px 12px;font-size:0.84rem;">
                           <span aria-hidden="true">📅</span>
                           <div style="flex:1;">
                             <strong>${isAr ? "وضع إعادة تشغيل الطقس التاريخي مفعّل" : "Historical Weather Reanalysis Playback Active"}:</strong>
                             <span class="ltr-num">${esc(state.simPlaybackOverride.date)} · ET₀ = ${fmtNum(state.simPlaybackOverride.et0_mm_per_day, 2)} mm/day</span>
                             <p style="margin:2px 0 0;">${isAr ? "لا يتم تعديل إعدادات مزرعتك المحفوظة أو قراءاتها أثناء العرض التاريخي." : "Weather-model reanalysis playback only — your saved farm configuration and measurements are not modified."}</p>
                           </div>
                           <button type="button" class="btn btn-outline" id="btn-exit-playback" style="min-height:38px;padding:4px 10px;font-size:0.8rem;">${isAr ? "إنهاء العرض" : "Exit playback"}</button>
                         </div>`
          : ""
        }
                  <div class="field" style="margin-top:8px;">
                    <label for="sim-day-slider">${esc(playDays[Math.min(state.simPlaybackIdx, playDays.length - 1)].date)} · ET₀ = ${playDays[Math.min(state.simPlaybackIdx, playDays.length - 1)].et0_fao_evapotranspiration_mm} mm/d</label>
                    <input id="sim-day-slider" type="range" min="0" max="${playDays.length - 1}" step="1" value="${Math.min(state.simPlaybackIdx, playDays.length - 1)}" />
                  </div>`
        : `<p class="muted">${esc(tr("sim_playback_none"))}</p>`
      }
          </details>
        </div>

        ${renderVfsStaleBanner(isAr)}

        <div class="dual-sim-grid">
          ${panels
        .map(
          (p, i) => `
            <article class="sim-canvas-card">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;">
                <strong>${esc(p.title)}</strong>
                <span class="pill pill-${esc(p.risk_level)}">${esc(tr("risk_" + p.risk_level))}</span>
              </div>
              <canvas id="sim-canvas-${i}" class="sim-canvas"></canvas>
              <div class="chip-row">
                <span class="chip">💧 <span class="ltr-num">${fmtNum(p.daily_liters)} L/d</span></span>
                <span class="chip">🌴 <span class="ltr-num">${fmtNum(p.per_palm_liters)} L/palm</span></span>
                <span class="chip">🧂 ECe_ss: <span class="ltr-num">${p.modeled_ece_ss_ds_m != null ? fmtNum(p.modeled_ece_ss_ds_m, 2) + " dS/m" : "—"}</span></span>
                <span class="chip">⬇️ LF: <span class="ltr-num">${p.lf != null ? fmtNum(p.lf * 100, 1) + "%" : "—"}</span></span>
                <span class="chip">🎲 MC: <span class="ltr-num">${p.mc_satisfaction_pct != null ? fmtNum(p.mc_satisfaction_pct, 0) + "%" : "—"}</span></span>
              </div>
            </article>`
        )
        .join("")}
        </div>

        <div class="card">
          <h3 class="section-title">${isAr ? "مقارنة علمية جنباً إلى جنب" : "Side-by-Side Scientific Comparison"}</h3>
          <div class="table-wrap">
            <table class="og-table">
              <thead>
                <tr>
                  <th>${isAr ? "الخيار" : "Option"}</th>
                  <th>L/day</th>
                  <th>L/palm</th>
                  <th>LF</th>
                  <th>${isAr ? "ECe_ss الحتمي (dS/m)" : "Nominal ECe_ss (dS/m)"}</th>
                  <th>${isAr ? "وسيط MC p50 (dS/m)" : "MC p50 ECe (dS/m)"}</th>
                  <th>${isAr ? "الاستيفاء المفترض" : "Assumed Sat. (%)"}</th>
                  <th>${isAr ? "مراجعة" : "Review"}</th>
                </tr>
              </thead>
              <tbody>
                ${panels
        .map(
          (p) => {
            const nomEce = p.nominal_ece_ss_ds_m != null ? p.nominal_ece_ss_ds_m : p.modeled_ece_ss_ds_m;
            const mcP50 = p.mc_ece_p50_ds_m != null ? p.mc_ece_p50_ds_m : p.mc_ece_p50;
            return `<tr>
                      <td><strong>${esc(p.title)}</strong></td>
                      <td class="ltr-num">${fmtNum(p.daily_liters, 1)}</td>
                      <td class="ltr-num">${fmtNum(p.per_palm_liters, 1)}</td>
                      <td class="ltr-num">${p.lf != null ? fmtNum(p.lf * 100, 1) + "%" : "—"}</td>
                      <td class="ltr-num">${nomEce != null ? fmtNum(nomEce, 2) : "—"}</td>
                      <td class="ltr-num">${mcP50 != null ? fmtNum(mcP50, 2) : "—"}</td>
                      <td class="ltr-num">${p.mc_satisfaction_pct != null ? fmtNum(p.mc_satisfaction_pct, 1) + "%" : "—"}</td>
                      <td>${p.expert_review_required ? "⚠️" : "✓"}</td>
                    </tr>`;
          }
        )
        .join("")}
              </tbody>
            </table>
          </div>
          <p class="muted" style="margin-top:8px;font-size:0.81rem;">${isAr
        ? "ملاحظة منهجية: العمود الحتمي (Nominal ECe_ss) يحسب معادلة FAO-29 (40-30-20-10) مباشرة عند المدخلات الاسمية، بينما يعرض وسيط مونت كارلو (MC p50) الوسيط الإحصائي عبر سحوبات عدم اليقين غير المتماثلة."
        : "Methodological note: Nominal ECe_ss evaluates the deterministic FAO-29 (40-30-20-10) equation at nominal inputs, whereas MC p50 ECe reports the sample median across asymmetric Monte Carlo uncertainty draws."
      }</p>
          <details class="og-details" id="savings-figures-note" style="margin-top:8px;">
            <summary>ℹ️ ${isAr ? "لماذا تختلف أرقام التوفير والبدائل النمذجية بين الشاشات؟" : "Why do the modeled savings figures differ across views?"}</summary>
            <ul class="bullet-list">
              <li>${isAr
        ? "<strong>أفضل بديل يومي ممكن (Best-Feasible):</strong> حساب حتمي ليوم واحد عند ET₀ الحالي فقط دون هامش أمان لعدم اليقين."
        : "<strong>Daily Best-Feasible Alternative:</strong> Deterministic single-day FAO-29 check at today's constant ET₀ with no Monte Carlo uncertainty buffer."
      }</li>
              <li>${isAr
        ? "<strong>البديل اليومي الواعي بعدم اليقين (Uncertainty-Aware Robust):</strong> يضيف هامش أمان ليوم واحد عبر سحوبات مونت كارلو (توزيعات افتراضية غير معايرة) لتحقيق هدف الاستيفاء المفترض، لذلك يكون عادةً أعلى قليلاً في الحجم اليومي من البديل الحتمي."
        : "<strong>Daily Uncertainty-Aware Robust Alternative:</strong> Single-day option buffered across assumed Monte Carlo draws to meet the configured satisfaction target (therefore typically slightly higher L/day than deterministic Best-Feasible)."
      }</li>
              <li>${isAr
        ? "<strong>حاسبة الضخ السنوية في التقارير (365×اليوم):</strong> تضرب فرق اليوم الواحد الحالي في 365 بافتراض ثبات طقس اليوم طوال العام — وهي فحص اقتصادي سريع وليست محاكاة طقس موسمي."
        : "<strong>Reports Annualized Daily Pumping Estimator (365×day):</strong> Multiplies today's single-day modeled delta by 365 assuming constant weather — a quick pumping screen, NOT a seasonal weather simulation."
      }</li>
              <li>${isAr
        ? "<strong>محاكاة 2025 التاريخية الكاملة (365 يوماً):</strong> تحسب كل يوم على حدة عبر تغيّرات طقس ليوا الفعلية شتاءً وربيعاً وصيفاً وخريفاً (2,540.6 مم سنوياً)، مثل انخفاض الري المفرط النمذجي من 4,380 إلى 3,441.8 م³/سنة (−21.42%)، وهي تقديرات نمذجية وليست وفورات ميدانية مقاسة."
        : "<strong>Full-Year 2025 Historical Weather Simulation (365 days):</strong> Re-solves every day across varying Liwa winter–summer ERA5 ET₀ (2,540.6 mm/yr), e.g., 4,380 → 3,441.8 m³/yr (−21.42% modeled reduction in synthetic Excess Irrigation) — modeled potential, not field-measured savings."
      }</li>
            </ul>
          </details>
        </div>

        <div class="card" id="hist-sim-panel">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:8px;">
            <div>
              <h3 class="section-title" style="margin:0;">📅 ${isAr ? "مقارنة العام التاريخي والمواسم — ليوا، الظفرة (2025)" : "2025 Al Dhafra Historical Annual & Seasonal Comparison"}</h3>
              <p class="muted">${isAr ? "تقييم السياسات الثلاث على نفس سجل الطقس التاريخي (Open-Meteo ERA5، CC BY 4.0) — فحص إرشادي فقط مع مراجعة المختص." : "Compares Fixed Baseline, Crop-Only, and Uncertainty-Aware policies across identical 2025 Liwa ERA5 weather (CC BY 4.0) — advisory screening only."}</p>
            </div>
            <button type="button" class="btn btn-primary" id="btn-run-hist-sim" style="min-height:44px;" ${state.histSimBusy ? "disabled" : ""}>
              ${state.histSimBusy ? (isAr ? "جارٍ تشغيل 365 يوماً…" : "Running 365-day simulation…") : (isAr ? "تشغيل مقارنة 2025 الكاملة" : "Run full 2025 comparison")}
            </button>
          </div>
          ${renderHistoricalComparisonBody(isAr)}
        </div>

        ${renderVirtualFieldStationPanel(isAr)}
      </div>
    `;

    root.querySelectorAll("[data-sim-preset]").forEach((btn) => {
      btn.onclick = () => selectSource(btn.getAttribute("data-sim-preset"));
    });
    document.getElementById("btn-sim-toggle").onclick = () => {
      state.simPlaying = !state.simPlaying;
    };

    const bindRange = (id, key, labelId, suffix = "", frac = 0) => {
      const inp = document.getElementById(id);
      const lbl = document.getElementById(labelId);
      if (!inp) return;
      inp.oninput = () => {
        if (lbl) lbl.textContent = fmtNum(inp.value, frac) + suffix;
      };
      inp.onchange = () => {
        state.activeConfig[key] = Number(inp.value);
        if (key === "ec_value_ds_m") state.activeConfig.salinity_kind = "ecw";
        if (key === "et0_mm_per_day") state.simPlaybackOverride = null;
        state.vfsSyncedOverride = null;
        state.vfsPipelineResult = null;
        state.vfsStaleAnalysis = null;
        state.histSim = null;
        refreshAnalysis();
      };
    };
    bindRange("sim-base", "reported_irrigation_l_per_day", "val-sim-base");
    bindRange("sim-ecw", "ec_value_ds_m", "val-sim-ecw", "", 1);
    bindRange("sim-et0", "et0_mm_per_day", "val-sim-et0", "", 2);
    bindRange("sim-trees", "tree_count", "val-sim-trees");
    bindRange("sim-eff", "efficiency_percent", "val-sim-eff", "%");

    root.querySelectorAll("[data-season-et0]").forEach((btn) => {
      btn.onclick = () => {
        const val = Number(btn.getAttribute("data-season-et0"));
        if (!Number.isFinite(val) || val <= 0) return;
        state.activeConfig.et0_mm_per_day = val;
        state.simPlaybackOverride = null;
        state.vfsSyncedOverride = null;
        state.vfsPipelineResult = null;
        state.vfsStaleAnalysis = null;
        state.histSim = null;
        refreshAnalysis();
      };
    });

    document.getElementById("sim-alt-mode").onchange = (e) => {
      state.simAltMode = e.target.value;
      refreshAnalysis();
    };

    const exitPlayBtn = document.getElementById("btn-exit-playback");
    if (exitPlayBtn) {
      exitPlayBtn.onclick = () => {
        state.simPlaybackOverride = null;
        refreshAnalysis();
      };
    }

    const daySlider = document.getElementById("sim-day-slider");
    if (daySlider) {
      daySlider.onchange = () => {
        state.simPlaybackIdx = Number(daySlider.value);
        const dayObj = playDays[state.simPlaybackIdx];
        if (dayObj && dayObj.et0_fao_evapotranspiration_mm != null) {
          // P1 #7: Store isolated playback override with historical reanalysis provenance; never mutate activeConfig!
          state.simPlaybackOverride = {
            date: dayObj.date,
            et0_mm_per_day: Number(dayObj.et0_fao_evapotranspiration_mm),
            tmax_c: dayObj.temperature_2m_max_c ?? null,
            tmin_c: dayObj.temperature_2m_min_c ?? null,
            source: hist ? hist.source : "open-meteo",
            provenance: hist ? hist.provenance : "open_meteo_api",
            attribution: hist ? hist.attribution : "Weather data by Open-Meteo.com (CC BY 4.0)",
          };
          refreshAnalysis();
        }
      };
    }

    const histBtn = document.getElementById("btn-run-hist-sim");
    if (histBtn) {
      histBtn.onclick = () => runHistoricalComparison();
    }

    wireVirtualFieldStationEvents(root);
    startSimulationCanvasLoop(vf, panels);

    if (state.pendingHistSimFocus) {
      state.pendingHistSimFocus = false;
      requestAnimationFrame(() => {
        const panel = document.getElementById("hist-sim-panel");
        if (panel && typeof panel.scrollIntoView === "function") {
          panel.scrollIntoView({ behavior: "smooth", block: "start" });
        }
      });
    }
    if (state.pendingHistSimAutoRun && !state.histSim && !state.histSimBusy) {
      state.pendingHistSimAutoRun = false;
      runHistoricalComparison();
    } else if (state.pendingHistSimAutoRun) {
      state.pendingHistSimAutoRun = false;
    }
  }

  /* ===================== PHASE 9: VIRTUAL FIELD STATION (ESP32 PROTOTYPE) ===================== */
  function renderVfsStaleBanner(isAr) {
    if (!state.vfsStaleAnalysis) return "";
    const ts = state.vfsStaleAnalysis.timestamp;
    const heading = isAr
      ? "آخر تحليل صالح — بيانات استشعار قديمة"
      : "Last valid analysis — outdated telemetry";
    const detail = isAr
      ? "بيانات الاستشعار المحاكاة حالياً غير صالحة أو قديمة أو غير متصلة. التحليل والتوصيات السابقة المعروضة للاطلاع فقط وليست حالية؛ لن تُستعاد حالة التحليل الحالية إلا بعد تحليل قياسات صالحة بنجاح."
      : "Simulated telemetry is currently invalid, stale, or disconnected. Previous analysis and recommendations are retained for reference only and are NOT current; current analysis status is restored only after valid measurements are successfully analyzed.";
    return `
      <div class="caution-banner tone-danger" id="vfs-stale-analysis-banner" role="alert">
        <span aria-hidden="true">⚠️</span>
        <div>
          <strong>${esc(heading)}</strong>${ts ? ` <span class="ltr-num" style="font-size:0.8rem;">(${esc(ts)})</span>` : ""}
          <p style="margin:4px 0 0;">${esc(detail)}</p>
        </div>
      </div>`;
  }

  function vfsHeaders() {
    return {
      "Content-Type": "application/json",
      "X-OasisGuard-Station-Session": state.stationSessionId,
    };
  }

  function stopVfsTimer() {
    if (state.vfsTimerHandle) {
      clearInterval(state.vfsTimerHandle);
      state.vfsTimerHandle = null;
    }
  }

  function syncVfsTimer() {
    stopVfsTimer();
    if (state.page === "simulation" && state.vfsState && state.vfsState.running) {
      state.vfsTimerHandle = setInterval(() => {
        if (state.page !== "simulation" || !state.vfsState || !state.vfsState.running || state.vfsBusy) {
          return;
        }
        controlVirtualStation("step");
      }, 2400);
    }
  }

  async function loadVirtualStationState() {
    try {
      const resp = await apiJson("/iot/virtual-station/state", {
        method: "GET",
        headers: { "X-OasisGuard-Station-Session": state.stationSessionId },
      });
      state.vfsState = resp;
      state.vfsError = null;
      syncVfsTimer();
      if (state.page === "simulation") renderActiveView();
    } catch (err) {
      state.vfsError = err.message;
      if (state.vfsSyncedOverride || state.analysis?.input_provenance?.is_simulated_telemetry || state.vfsStaleAnalysis) {
        state.vfsStaleAnalysis = {
          reason: "disconnected",
          timestamp: state.vfsSyncedOverride?.timestamp || state.vfsStaleAnalysis?.timestamp || null,
          issues: [err.message || "Disconnected"],
        };
        state.vfsSyncedOverride = null;
        updateStatusStrip();
      }
      if (state.page === "simulation") renderActiveView();
    }
  }

  async function controlVirtualStation(action, scenario = null) {
    state.vfsBusy = true;
    state.vfsError = null;
    try {
      const body = { action };
      if (scenario) body.scenario = scenario;
      const resp = await apiJson("/iot/virtual-station/control", {
        method: "POST",
        headers: vfsHeaders(),
        body: JSON.stringify(body),
      });
      state.vfsState = resp;
      if (action === "reset" || action === "set_scenario") {
        state.vfsPipelineResult = null;
      }
      // If user has telemetry synced to the pipeline, re-validate & re-analyze on every step/scenario change
      if (state.vfsSyncedOverride) {
        state.vfsBusy = false;
        await runVirtualStationPipeline(true);
      } else {
        state.vfsBusy = false;
        syncVfsTimer();
        if (state.page === "simulation") renderActiveView();
      }
    } catch (err) {
      state.vfsBusy = false;
      state.vfsError = err.message;
      if (state.vfsSyncedOverride || state.analysis?.input_provenance?.is_simulated_telemetry || state.vfsStaleAnalysis) {
        state.vfsStaleAnalysis = {
          reason: "disconnected",
          timestamp: state.vfsSyncedOverride?.timestamp || state.vfsStaleAnalysis?.timestamp || null,
          issues: [err.message || "Disconnected"],
        };
        state.vfsSyncedOverride = null;
        updateStatusStrip();
      }
      stopVfsTimer();
      if (state.page === "simulation") renderActiveView();
    } finally {
      state.vfsBusy = false;
    }
  }

  async function runVirtualStationPipeline(silent = false) {
    if (!state.vfsState || !state.vfsState.latest) return;
    const c = state.activeConfig;
    const isDemo = c.origin === "synthetic_demonstration";
    const et0Origin =
      state.weatherMeta && (state.weatherMeta.provenance === "open_meteo_api" || state.weatherMeta.provenance === "open_meteo_cache")
        ? "weather_model"
        : isDemo
          ? "synthetic_demonstration"
          : "measured";
    const baseOrigin = isDemo ? "synthetic_demonstration" : "measured";

    if (!silent) state.vfsBusy = true;
    state.vfsError = null;
    try {
      const resp = await apiJson("/iot/virtual-station/analyze", {
        method: "POST",
        headers: vfsHeaders(),
        body: JSON.stringify({
          area_m2: Math.max(1, Number(c.area_m2 || 1000)),
          tree_count: Math.max(1, Math.round(Number(c.tree_count || 50))),
          et0_mm_per_day: Math.max(0, Number(c.et0_mm_per_day ?? 6.0)),
          et0_origin: et0Origin,
          kc: Math.max(0, Number(c.kc ?? 0.9)),
          kc_origin: baseOrigin,
          efficiency_percent: Math.min(100, Math.max(1, Number(c.efficiency_percent ?? 85))),
          effective_rain_mm_per_day: Math.max(0, Number(c.effective_rain_mm_per_day ?? 0)),
          rain_origin: c.rain_origin || baseOrigin,
          irrigation_method: c.irrigation_method || "drip",
          ecw_alert_ds_m: Number(c.ecw_alert_ds_m || 2.7),
          drainage_evidence_confirmed: Boolean(c.drainage_evidence_confirmed),
          uncertainty: {
            enabled: true,
            n_samples: Number(state.mcSamples || 1000),
            seed: 42,
            min_satisfaction_fraction: Number((state.mcTargetPct || 85) / 100),
          },
        }),
      });
      state.vfsPipelineResult = resp;
      if (resp.pipeline_status === "analyzed_simulated_telemetry" && resp.analysis && resp.mapped_inputs) {
        state.vfsStaleAnalysis = null;
        state.vfsSyncedOverride = {
          reported_irrigation_l_per_day: resp.mapped_inputs.reported_irrigation_l_per_day,
          ecw_ds_m: resp.mapped_inputs.salinity_value_ds_m,
          timestamp: resp.telemetry?.timestamp || null,
          scenario: resp.telemetry?.scenario || "normal",
          step: resp.telemetry?.step ?? 0,
          bulk_ec25_ds_m: resp.mapped_inputs.bulk_soil_ec_ds_m_observed ?? null,
        };
        state.analysis = resp.analysis;
        state.histSim = null;
        state.activeSnapshot = {
          analysisRequest: resp.analysis_request || buildAnalysisPayload(),
          analysis: resp.analysis,
          origin: "simulated_telemetry",
          capturedAt: new Date().toISOString(),
        };
        // Also refresh Virtual Farm visual state using the exact same synced simulated telemetry
        const vfRes = await apiJson(
          `/virtual-farm/state?alternative_mode=${encodeURIComponent(state.simAltMode)}&lang=${state.lang}&farm_name=${encodeURIComponent(activeFarmName())}`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(getEffectiveAnalysisPayload()),
          }
        );
        state.vfState = vfRes;
      } else {
        // Invalid, stale, or faulted telemetry MUST NOT override the scientific engine;
        // clearly mark any retained analysis as outdated until valid measurements are analyzed.
        if (state.vfsSyncedOverride || state.analysis?.input_provenance?.is_simulated_telemetry || state.vfsStaleAnalysis) {
          state.vfsStaleAnalysis = {
            reason: resp.validation?.stale_data ? "stale" : "invalid",
            timestamp: state.vfsSyncedOverride?.timestamp || state.vfsStaleAnalysis?.timestamp || null,
            issues: resp.validation?.issues || [],
          };
        }
        state.vfsSyncedOverride = null;
      }
      if (!silent) state.vfsBusy = false;
      updateStatusStrip();
      syncVfsTimer();
      if (state.page === "simulation") renderActiveView();
    } catch (err) {
      if (!silent) state.vfsBusy = false;
      state.vfsError = err.message;
      if (state.vfsSyncedOverride || state.analysis?.input_provenance?.is_simulated_telemetry || state.vfsStaleAnalysis) {
        state.vfsStaleAnalysis = {
          reason: "disconnected",
          timestamp: state.vfsSyncedOverride?.timestamp || state.vfsStaleAnalysis?.timestamp || null,
          issues: [err.message || "Disconnected"],
        };
        state.vfsSyncedOverride = null;
        updateStatusStrip();
      }
      if (state.page === "simulation") renderActiveView();
    } finally {
      if (!silent) state.vfsBusy = false;
    }
  }

  function buildHardwareConceptSvg(frame, isAr) {
    const health = frame?.device_health || {};
    const sensors = health.sensors || {};
    const overall = health.overall_health || "healthy";
    const nodeColor = overall === "fault" ? "#8f1d18" : overall === "degraded" ? "#92400e" : "#12372a";
    const statusFill = overall === "fault" ? "#fde8e8" : overall === "degraded" ? "#fce9bc" : "#dcfce7";
    const pipeColor = sensors.water_flow === "fault" ? "#b91c1c" : "#1d6fa5";
    const probeColor =
      sensors.soil_moisture === "fault" || sensors.bulk_soil_ec === "fault"
        ? "#b91c1c"
        : sensors.bulk_soil_ec === "warning"
          ? "#b45309"
          : "#15803d";

    const tSolar = isAr ? "لوح شمسي + بطارية LiFePO4" : "Solar Panel + LiFePO4 Battery";
    const tEsp = isAr ? "وحدة ESP32-S3 (صندوق IP65)" : "ESP32-S3 Enclosure (IP65)";
    const tReadOnly = isAr ? "قراءة فقط · لا تحكم بالصمامات" : "READ-ONLY · NO VALVE ACTUATION";
    const tPipe = isAr ? "حساسات خط الري (ECw + التدفق)" : "Irrigation Pipe Sensors (ECw + Flow)";
    const tSoil = isAr ? "مجسات التربة (رطوبة + حرارة + EC ظاهري)" : "Soil Probes (Moisture · Temp · Bulk EC)";
    const tBulkWarn = isAr ? "EC الظاهري ≠ ECe المخبري" : "Bulk EC ≠ Lab ECe (Uncalibrated)";
    const tProto = isAr ? "نموذج محاكاة برمجي — ليس جهازاً فعلياً" : "SIMULATED PROTOTYPE CONCEPT — NO PHYSICAL HARDWARE";

    return `
      <svg class="vfs-diagram-svg" viewBox="0 0 760 310" role="img" aria-label="${esc(
      isAr
        ? "مخطط مفهومي للمحطة الحقلية الافتراضية ESP32 مع اللوح الشمسي ومجسات التربة وحساسات أنبوب الري"
        : "Virtual Field Station hardware concept diagram showing solar panel, ESP32 enclosure, soil probes, and irrigation-pipe sensors"
    )}">
        <rect x="0" y="0" width="760" height="310" fill="#fbfdfb"/>
        <!-- Sky & Soil Layers -->
        <rect x="0" y="198" width="760" height="112" fill="#efe6d5"/>
        <line x1="0" y1="198" x2="760" y2="198" stroke="#b99c6b" stroke-width="2"/>
        <rect x="0" y="236" width="760" height="74" fill="#e5d6bc" opacity="0.7"/>

        <!-- Top Honesty Banner -->
        <rect x="14" y="10" width="732" height="26" rx="6" fill="#ede9fe" stroke="#c4b5fd"/>
        <text x="380" y="27" text-anchor="middle" font-size="11.5" font-weight="700" fill="#4c1d95">${esc(tProto)}</text>

        <!-- Solar Panel -->
        <g transform="translate(36, 54)">
          <polygon points="10,44 132,12 162,48 40,80" fill="#1e3a5f" stroke="#12372a" stroke-width="2"/>
          <line x1="50" y1="33" x2="80" y2="69" stroke="#93c5fd" stroke-width="1.2"/>
          <line x1="91" y1="22" x2="121" y2="58" stroke="#93c5fd" stroke-width="1.2"/>
          <line x1="25" y1="62" x2="147" y2="30" stroke="#93c5fd" stroke-width="1.2"/>
          <rect x="80" y="72" width="12" height="72" fill="#64748b"/>
          <text x="86" y="96" text-anchor="middle" font-size="11" font-weight="700" fill="#123226">${esc(tSolar)}</text>
          <text x="86" y="112" text-anchor="middle" font-size="10.5" fill="#334155">${fmtNum(health.solar_charge_w ?? 0, 1)} W · ${fmtNum(health.battery_v ?? 0, 2)} V</text>
        </g>

        <!-- Power Wire Solar -> ESP32 -->
        <path d="M 190 92 L 266 92" stroke="#d97706" stroke-width="3" stroke-dasharray="5,3" fill="none"/>

        <!-- ESP32-S3 IP65 Enclosure -->
        <g transform="translate(268, 52)">
          <rect x="0" y="0" width="218" height="118" rx="12" fill="#ffffff" stroke="${nodeColor}" stroke-width="2.5"/>
          <rect x="0" y="0" width="218" height="28" rx="10" fill="${nodeColor}"/>
          <text x="109" y="18" text-anchor="middle" font-size="11.5" font-weight="700" fill="#ffffff">${esc(tEsp)}</text>
          <!-- Antenna -->
          <line x1="196" y1="0" x2="196" y2="-16" stroke="#334155" stroke-width="3"/>
          <circle cx="196" cy="-18" r="4" fill="${nodeColor}"/>
          <!-- Inner PCB chip -->
          <rect x="16" y="38" width="76" height="44" rx="5" fill="#1b4d3a"/>
          <text x="54" y="57" text-anchor="middle" font-size="10" font-weight="700" fill="#ffffff">ESP32-S3</text>
          <text x="54" y="72" text-anchor="middle" font-size="9" fill="#d3e4cc">v0.8.4-sim</text>
          <!-- Telemetry Status Pill inside enclosure -->
          <rect x="102" y="38" width="102" height="44" rx="6" fill="${statusFill}" stroke="${nodeColor}" stroke-width="1"/>
          <text x="153" y="56" text-anchor="middle" font-size="9.5" font-weight="700" fill="${nodeColor}">${esc(String(overall).toUpperCase())}</text>
          <text x="153" y="72" text-anchor="middle" font-size="9.5" fill="#334155">RSSI ${esc(String(health.rssi_dbm ?? "—"))} dBm</text>
          <!-- Read-only guardrail badge -->
          <rect x="12" y="90" width="194" height="20" rx="5" fill="#fef3c7" stroke="#e5bb63"/>
          <text x="109" y="104" text-anchor="middle" font-size="9.5" font-weight="700" fill="#6a4406">${esc(tReadOnly)}</text>
        </g>

        <!-- Signal Wire ESP32 -> Pipe Sensors -->
        <path d="M 486 110 L 542 110 L 542 152" stroke="#144d75" stroke-width="2.5" fill="none"/>

        <!-- Irrigation Pipe & Inline Sensors -->
        <g transform="translate(504, 140)">
          <rect x="0" y="20" width="236" height="20" rx="10" fill="${pipeColor}"/>
          <polygon points="214,30 202,24 202,36" fill="#ffffff"/>
          <!-- Inline Water ECw Probe -->
          <rect x="34" y="4" width="66" height="46" rx="6" fill="#e7f2fb" stroke="#144d75" stroke-width="1.8"/>
          <text x="67" y="21" text-anchor="middle" font-size="9.5" font-weight="700" fill="#144d75">ECw Probe</text>
          <text x="67" y="37" text-anchor="middle" font-size="10" font-weight="700" fill="#123226">${frame?.irrigation_water_ec25_ds_m != null ? fmtNum(frame.irrigation_water_ec25_ds_m, 2) + " dS/m" : "FAULT"}</text>
          <!-- Inline Flow Meter -->
          <rect x="122" y="4" width="76" height="46" rx="6" fill="#e7f2fb" stroke="#144d75" stroke-width="1.8"/>
          <text x="160" y="21" text-anchor="middle" font-size="9.5" font-weight="700" fill="#144d75">Flow Meter</text>
          <text x="160" y="37" text-anchor="middle" font-size="10" font-weight="700" fill="#123226">${frame?.water_flow_l_min != null ? fmtNum(frame.water_flow_l_min, 1) + " L/m" : "FAULT"}</text>
          <text x="118" y="-4" text-anchor="middle" font-size="11" font-weight="700" fill="#144d75">${esc(tPipe)}</text>
        </g>

        <!-- Signal Wire ESP32 -> Soil Probes -->
        <path d="M 377 170 L 377 210" stroke="${probeColor}" stroke-width="2.5" fill="none"/>

        <!-- Multi-Depth Soil Probes (Root Zone) -->
        <g transform="translate(200, 206)">
          <!-- Probe rods -->
          <rect x="86" y="0" width="8" height="62" rx="3" fill="${probeColor}"/>
          <rect x="172" y="0" width="8" height="78" rx="3" fill="${probeColor}"/>
          <rect x="258" y="0" width="8" height="54" rx="3" fill="${probeColor}"/>
          <!-- Soil callout box -->
          <rect x="12" y="16" width="350" height="76" rx="10" fill="#ffffff" fill-opacity="0.94" stroke="${probeColor}" stroke-width="1.8"/>
          <text x="187" y="35" text-anchor="middle" font-size="11" font-weight="700" fill="#123226">${esc(tSoil)}</text>
          <text x="187" y="54" text-anchor="middle" font-size="10.5" fill="#123226">
            Moisture: ${fmtNum(frame?.soil_moisture_pct ?? 0, 1)}% · Temp: ${fmtNum(frame?.soil_temperature_c ?? 0, 1)} °C · Bulk EC: ${frame?.bulk_soil_ec25_ds_m != null ? fmtNum(frame.bulk_soil_ec25_ds_m, 2) + " dS/m" : "FAULT"}
          </text>
          <rect x="46" y="64" width="282" height="20" rx="5" fill="#fde8e8" stroke="#eba8a8"/>
          <text x="187" y="78" text-anchor="middle" font-size="9.8" font-weight="700" fill="#8f1d18">${esc(tBulkWarn)}</text>
        </g>
      </svg>`;
  }

  function buildVfsTrendChartsHtml(history, isAr) {
    const pts = Array.isArray(history) && history.length ? history : [];
    if (!pts.length) return "";
    const W = 360, H = 155, padL = 38, padR = 14, padT = 18, padB = 26;
    const xPos = (i) =>
      pts.length === 1 ? padL + (W - padL - padR) / 2 : padL + (i / (pts.length - 1)) * (W - padL - padR);

    const buildPolyline = (getter, maxVal, color) => {
      const coords = [];
      pts.forEach((f, i) => {
        const v = getter(f);
        if (typeof v === "number" && Number.isFinite(v) && v >= 0 && v <= maxVal * 1.5) {
          const clamped = Math.min(maxVal, Math.max(0, v));
          const y = H - padB - (clamped / Math.max(1, maxVal)) * (H - padT - padB);
          coords.push(`${xPos(i).toFixed(1)},${y.toFixed(1)}`);
        }
      });
      if (!coords.length) return "";
      const dots = coords
        .map((pt) => {
          const [cx, cy] = pt.split(",");
          return `<circle cx="${cx}" cy="${cy}" r="3.2" fill="${color}"/>`;
        })
        .join("");
      return `<polyline fill="none" stroke="${color}" stroke-width="2.4" points="${coords.join(" ")}"/>${dots}`;
    };

    const chart1 = `
      <div class="vfs-chart-box">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:6px;flex-wrap:wrap;">
          <strong style="font-size:0.84rem;">${isAr ? "اتجاه رطوبة التربة (%) وتدفق المياه (لتر/د)" : "Soil Moisture (%) & Water Flow (L/min)"}</strong>
          <span style="font-size:0.74rem;color:var(--ink-muted);">
            <span style="color:#15803d;font-weight:700;">● ${isAr ? "رطوبة" : "Moisture"}</span> ·
            <span style="color:#144d75;font-weight:700;">● ${isAr ? "تدفق" : "Flow"}</span>
          </span>
        </div>
        <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(isAr ? "مخطط تاريخ رطوبة التربة وتدفق المياه" : "Simulated soil moisture and water flow history chart")}">
          <line x1="${padL}" y1="${padT}" x2="${padL}" y2="${H - padB}" stroke="#cbd5e1"/>
          <line x1="${padL}" y1="${H - padB}" x2="${W - padR}" y2="${H - padB}" stroke="#cbd5e1"/>
          <text x="${padL - 5}" y="${padT + 4}" text-anchor="end" font-size="9.5" fill="#475569">60</text>
          <text x="${padL - 5}" y="${(padT + H - padB) / 2 + 3}" text-anchor="end" font-size="9.5" fill="#475569">30</text>
          <text x="${padL - 5}" y="${H - padB + 3}" text-anchor="end" font-size="9.5" fill="#475569">0</text>
          ${buildPolyline((f) => f.soil_moisture_pct, 60, "#15803d")}
          ${buildPolyline((f) => f.water_flow_l_min, 60, "#144d75")}
          <text x="${W / 2}" y="${H - 6}" text-anchor="middle" font-size="9.5" fill="#475569">${esc(
      isAr ? `الخطوات المحاكاة (${pts.length} قراءة)` : `Simulated Telemetry Steps (${pts.length} frames)`
    )}</text>
        </svg>
      </div>`;

    const chart2 = `
      <div class="vfs-chart-box">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:6px;flex-wrap:wrap;">
          <strong style="font-size:0.84rem;">${isAr ? "اتجاه ملوحة المياه ECw مقابل EC الظاهري للتربة (dS/m)" : "Water ECw vs. Bulk Soil EC (dS/m)"}</strong>
          <span style="font-size:0.74rem;color:var(--ink-muted);">
            <span style="color:#b45309;font-weight:700;">● ECw</span> ·
            <span style="color:#6d28d9;font-weight:700;">● ${isAr ? "EC ظاهري (غير معاير)" : "Bulk EC (not ECe)"}</span>
          </span>
        </div>
        <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(isAr ? "مخطط تاريخ ملوحة المياه والموصلية الظاهرية للتربة" : "Simulated irrigation water ECw and bulk soil EC history chart")}">
          <line x1="${padL}" y1="${padT}" x2="${padL}" y2="${H - padB}" stroke="#cbd5e1"/>
          <line x1="${padL}" y1="${H - padB}" x2="${W - padR}" y2="${H - padB}" stroke="#cbd5e1"/>
          <text x="${padL - 5}" y="${padT + 4}" text-anchor="end" font-size="9.5" fill="#475569">12</text>
          <text x="${padL - 5}" y="${(padT + H - padB) / 2 + 3}" text-anchor="end" font-size="9.5" fill="#475569">6</text>
          <text x="${padL - 5}" y="${H - padB + 3}" text-anchor="end" font-size="9.5" fill="#475569">0</text>
          ${buildPolyline((f) => f.irrigation_water_ec25_ds_m, 12, "#b45309")}
          ${buildPolyline((f) => f.bulk_soil_ec25_ds_m, 12, "#6d28d9")}
          <text x="${W / 2}" y="${H - 6}" text-anchor="middle" font-size="9.5" fill="#475569">${esc(
      isAr ? "ECw يُرسل للمحرك · EC الظاهري للمراقبة فقط" : "ECw feeds pipeline · Bulk EC is uncalibrated"
    )}</text>
        </svg>
      </div>`;

    return `<div class="vfs-charts-grid">${chart1}${chart2}</div>`;
  }

  function renderVirtualFieldStationPanel(isAr) {
    const vfs = state.vfsState;
    if (!vfs) {
      return `
        <section class="card vfs-panel" id="virtual-field-station-panel" aria-labelledby="vfs-heading">
          <h3 class="section-title" id="vfs-heading">📡 ${isAr ? "المحطة الحقلية الافتراضية (نموذج ESP32)" : "Virtual Field Station (ESP32 Hardware Prototype)"}</h3>
          <p class="muted">${esc(state.vfsError || (isAr ? "جارٍ تحميل محاكي الاستشعار الحتمي…" : "Loading deterministic ESP32 telemetry simulator…"))}</p>
        </section>`;
    }

    const f = vfs.latest || {};
    const health = f.device_health || {};
    const sensors = health.sensors || {};
    const val = f.validation || {};
    const isBlocked = !val.valid_for_pipeline;
    const isStaleAnalysis = Boolean(state.vfsStaleAnalysis);
    const isSynced = Boolean(state.vfsSyncedOverride) && !isStaleAnalysis;
    const scenarios = [
      { id: "normal", en: "Normal Conditions", ar: "ظروف عادية" },
      { id: "excess_irrigation", en: "Excess Irrigation", ar: "ري مفرط" },
      { id: "high_salinity", en: "High Salinity", ar: "ملوحة عالية" },
      { id: "sensor_failure", en: "Sensor Failure", ar: "عطل الحساسات" },
    ];

    const connLabels = {
      connected_simulated: isAr ? "متصل (محاكاة)" : "Connected (Simulated)",
      degraded_simulated: isAr ? "اتصال ضعيف (محاكاة)" : "Degraded Link (Simulated)",
      stale_simulated: isAr ? "بيانات قديمة (محاكاة)" : "Stale Telemetry (Simulated)",
      offline_simulated: isAr ? "غير متصل (محاكاة)" : "Offline (Simulated)",
      sensor_fault_simulated: isAr ? "عطل حساس (محاكاة)" : "Sensor Fault (Simulated)",
    };

    const probeNames = {
      soil_moisture: isAr ? "رطوبة التربة" : "Soil Moisture",
      soil_temperature: isAr ? "حرارة التربة" : "Soil Temp",
      bulk_soil_ec: isAr ? "EC الظاهري" : "Bulk Soil EC",
      irrigation_water_ec: isAr ? "ملوحة المياه ECw" : "Water ECw",
      water_flow: isAr ? "مقياس التدفق" : "Flow Meter",
    };

    const metricCardClass = (probeKey) => {
      const st = sensors[probeKey];
      if (st === "fault") return "vfs-metric-card is-fault";
      if (st === "warning" || st === "stale") return "vfs-metric-card is-warn";
      return "vfs-metric-card";
    };

    const pipeRes = state.vfsPipelineResult;

    return `
      <section class="card vfs-panel" id="virtual-field-station-panel" aria-labelledby="vfs-heading">
        <div class="vfs-header">
          <div>
            <h3 class="section-title" id="vfs-heading" style="margin:0;">
              📡 ${isAr ? "المحطة الحقلية الافتراضية — نموذج تكامل ESP32" : "Virtual Field Station — ESP32 Hardware Integration Prototype"}
            </h3>
            <p class="muted" style="margin:4px 0 0;">
              ${esc(
      isAr
        ? "نموذج محاكاة حتمي يوضح تكامل الحساسات المستقبلية مع محرك FastAPI العلمي المعتمد دون بناء جهاز فعلي أو تفعيل أي صمامات أو مضخات."
        : "Deterministic hardware simulation prototype demonstrating future sensor integration with the validated FastAPI engine — not a physically constructed device and no pump/valve actuation."
    )}
            </p>
          </div>
          <div class="vfs-badge-row">
            <span class="pill pill-telemetry" id="vfs-sim-badge">● SIMULATED TELEMETRY</span>
            <span class="pill ${isBlocked ? "pill-high" : "pill-low"}" id="vfs-conn-badge">${esc(
      connLabels[f.connection_status] || f.connection_status
    )}</span>
          </div>
        </div>

        <div class="vfs-controls-bar" role="region" aria-label="${esc(isAr ? "تحكم المحطة الحقلية الافتراضية" : "Virtual Field Station controls")}">
          <div class="vfs-scenario-group" role="group" aria-label="${esc(isAr ? "سيناريوهات الحساسات" : "Telemetry scenarios")}">
            ${scenarios
        .map(
          (s) => `
              <button type="button"
                class="vfs-scenario-btn ${vfs.scenario === s.id ? "active" : ""}"
                data-vfs-scenario="${s.id}"
                aria-pressed="${vfs.scenario === s.id ? "true" : "false"}">
                ${esc(isAr ? s.ar : s.en)}
              </button>`
        )
        .join("")}
          </div>
          <div class="vfs-playback-group" role="group" aria-label="${esc(isAr ? "التشغيل والإيقاف وإعادة الضبط" : "Start, pause, step, and reset controls")}">
            <button type="button" class="btn btn-primary" id="btn-vfs-start" style="min-height:42px;" ${vfs.running ? "disabled" : ""}>
              ▶ ${isAr ? "بدء" : "Start"}
            </button>
            <button type="button" class="btn btn-outline" id="btn-vfs-pause" style="min-height:42px;" ${!vfs.running ? "disabled" : ""}>
              ⏸ ${isAr ? "إيقاف مؤقت" : "Pause"}
            </button>
            <button type="button" class="btn btn-soft" id="btn-vfs-step" style="min-height:42px;">
              ⏭ ${isAr ? "خطوة +15 د" : "Step +15m"}
            </button>
            <button type="button" class="btn btn-outline" id="btn-vfs-reset" style="min-height:42px;">
              ↺ ${isAr ? "إعادة ضبط" : "Reset"}
            </button>
          </div>
        </div>

        <div class="vfs-main-grid">
          <div class="vfs-diagram-card">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;">
              <strong style="font-size:0.86rem;">${isAr ? "التصميم المفهومي للعتاد (نموذج محاكاة فقط)" : "Hardware Concept Architecture (Simulated Prototype)"}</strong>
              <span class="ltr-num muted" style="font-size:0.76rem;">${esc(f.station_id || "esp32-s3-sim")} · Step ${esc(String(vfs.step ?? 0))} · ${esc(f.timestamp || "")}</span>
            </div>
            ${buildHardwareConceptSvg(f, isAr)}
          </div>

          <div class="vfs-telemetry-grid" role="region" aria-label="${esc(isAr ? "بطاقات قراءات الاستشعار المحاكاة" : "Simulated telemetry cards")}">
            <div class="${metricCardClass("soil_moisture")}">
              <div class="vfs-metric-label"><span>🌱 ${isAr ? "رطوبة التربة" : "Soil Moisture"}</span><span>SIM</span></div>
              <div class="vfs-metric-val ltr-num" id="vfs-val-moisture">${fmtNum(f.soil_moisture_pct, 1)}%</div>
              <div class="vfs-metric-sub">${isAr ? "رطوبة حجمية (30–90 سم)" : "Volumetric root-zone moisture"}</div>
            </div>
            <div class="${metricCardClass("soil_temperature")}">
              <div class="vfs-metric-label"><span>🌡️ ${isAr ? "حرارة التربة" : "Soil Temperature"}</span><span>SIM</span></div>
              <div class="vfs-metric-val ltr-num" id="vfs-val-soil-temp">${fmtNum(f.soil_temperature_c, 1)} °C</div>
              <div class="vfs-metric-sub">${isAr ? "لتصحيح الموصلية عند 25°م" : "Used for EC25 temp correction"}</div>
            </div>
            <div class="${metricCardClass("bulk_soil_ec")}">
              <div class="vfs-metric-label"><span>🧂 ${isAr ? "EC الظاهري للتربة" : "Bulk Soil EC (25°C)"}</span><span>bulk_sensor</span></div>
              <div class="vfs-metric-val ltr-num" id="vfs-val-bulk-ec">${f.bulk_soil_ec25_ds_m != null ? `${fmtNum(f.bulk_soil_ec25_ds_m, 2)} dS/m` : isAr ? "قراءة غير صالحة" : "INVALID"
      }</div>
              <div class="vfs-metric-sub" style="color:var(--red-ink);font-weight:700;">
                ${isAr ? "ليس ECe مخبرياً · يتطلب معايرة ميدانية" : "NOT Lab ECe · Calibration required"}
              </div>
            </div>
            <div class="${metricCardClass("irrigation_water_ec")}">
              <div class="vfs-metric-label"><span>💧 ${isAr ? "ملوحة مياه الري ECw" : "Irrigation Water ECw"}</span><span>ecw</span></div>
              <div class="vfs-metric-val ltr-num" id="vfs-val-water-ec">${f.irrigation_water_ec25_ds_m != null ? `${fmtNum(f.irrigation_water_ec25_ds_m, 2)} dS/m` : isAr ? "قراءة غير صالحة" : "INVALID"
      }</div>
              <div class="vfs-metric-sub ltr-num">${f.irrigation_water_ec_us_cm != null ? `${fmtNum(f.irrigation_water_ec_us_cm, 0)} µS/cm (EC25)` : "—"
      }</div>
            </div>
            <div class="${metricCardClass("water_flow")}">
              <div class="vfs-metric-label"><span>🚰 ${isAr ? "تدفق المياه" : "Water Flow Rate"}</span><span>SIM</span></div>
              <div class="vfs-metric-val ltr-num" id="vfs-val-flow">${f.water_flow_l_min != null ? `${fmtNum(f.water_flow_l_min, 2)} L/min` : "INVALID"
      }</div>
              <div class="vfs-metric-sub ltr-num">${f.water_flow_m3_hr != null ? `${fmtNum(f.water_flow_m3_hr, 3)} m³/hr` : "—"}</div>
            </div>
            <div class="${metricCardClass("water_flow")}">
              <div class="vfs-metric-label"><span>🪣 ${isAr ? "حجم الري اليومي" : "Delivered Volume"}</span><span>SIM</span></div>
              <div class="vfs-metric-val ltr-num" id="vfs-val-volume">${f.delivered_irrigation_volume_l != null ? `${fmtNum(f.delivered_irrigation_volume_l, 0)} L/day` : "INVALID"
      }</div>
              <div class="vfs-metric-sub ltr-num">${f.water_flow_l_min != null
        ? `${fmtNum(f.water_flow_l_min, 2)} L/min × 60 × ${f.daily_irrigation_runtime_hours} h/day`
        : (isAr ? `تشغيل ${f.daily_irrigation_runtime_hours} س/يوم` : `${f.daily_irrigation_runtime_hours} h/day drip runtime`)
      }</div>
            </div>
          </div>
        </div>

        <div class="vfs-health-strip" role="status" aria-live="polite">
          <strong>${isAr ? "صحة الحساسات المحاكاة:" : "Simulated Sensor Health:"}</strong>
          <span class="ltr-num">🔋 ${fmtNum(health.battery_v ?? 0, 2)}V</span>
          <span class="ltr-num">☀️ ${fmtNum(health.solar_charge_w ?? 0, 1)}W</span>
          <span class="ltr-num">📶 ${esc(String(health.rssi_dbm ?? "—"))} dBm</span>
          <span class="ltr-num">⏱ ${isAr ? `عمر القراءة ${f.age_seconds ?? 0} ث` : `Age ${f.age_seconds ?? 0}s`}</span>
          ${Object.entries(sensors)
        .map(
          ([k, st]) =>
            `<span class="vfs-probe-pill vfs-probe-${esc(st)}">${esc(probeNames[k] || k)}: ${esc(String(st).toUpperCase())}</span>`
        )
        .join("")}
        </div>

        ${buildVfsTrendChartsHtml(vfs.history, isAr)}

        <div class="vfs-pipeline-box ${isBlocked || isStaleAnalysis ? "is-blocked" : ""}" id="vfs-pipeline-status">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;">
            <div>
              <strong>
                ${isBlocked
        ? isAr
          ? isStaleAnalysis
            ? "🛡️ آخر تحليل صالح — بيانات استشعار قديمة (تم حجب القراءة غير الصالحة)"
            : "🛡️ تم حجب القراءة غير الصالحة عن محرك التحليل العلمي"
          : isStaleAnalysis
            ? "🛡️ Last valid analysis — outdated telemetry (invalid/stale reading blocked)"
            : "🛡️ Invalid / Stale Telemetry Safely Blocked from Analysis Pipeline"
        : isStaleAnalysis
          ? isAr
            ? "⚠️ آخر تحليل صالح — بيانات استشعار قديمة (أعد التحليل بالقياسات الصالحة لاستعادة الحالة الحالية)"
            : "⚠️ Last valid analysis — outdated telemetry (analyze valid measurements to restore current status)"
          : isSynced
            ? isAr
              ? "✅ القراءات المحاكاة الصالحة متصلة بمحرك التحليل العلمي (SIMULATED TELEMETRY)"
              : "✅ Valid Simulated Telemetry Connected to FastAPI Analysis Pipeline (SIMULATED TELEMETRY)"
            : isAr
              ? "🔗 ربط القراءات المحاكاة الصالحة بمحرك التحليل العلمي الحالي"
              : "🔗 Connect Valid Simulated Telemetry to Existing FastAPI Analysis Pipeline"
      }
              </strong>
              <p class="muted" style="margin:4px 0 0;font-size:0.83rem;">
                ${esc(
        isBlocked
          ? (val.issues || []).join(" ")
          : isStaleAnalysis
            ? isAr
              ? "التوصيات السابقة محتفظ بها للاطلاع فقط وليست حالية. اضغط «تحليل البيانات المحاكاة عبر المحرك» لتحليل القياسات الصالحة الحالية."
              : "Previous recommendations are retained for reference only and are NOT current. Click Analyze Simulated Telemetry to restore current analysis status with valid measurements."
            : isAr
              ? "يتم تمرير ملوحة مياه الري (ECw) وحجم الري اليومي فقط بوسم SIMULATED TELEMETRY. لا تُستخدم الموصلية الظاهرية للتربة كـ ECe مخبري أبداً، وتبقى كافة ضوابط مراجعة المختص وعدم اليقين فعّالة."
              : "Forwards ONLY valid irrigation-water ECw (EC25) and delivered volume (L/day) tagged as SIMULATED TELEMETRY. Bulk soil EC is NEVER treated as laboratory ECe, and all specialist-review & uncertainty guardrails remain intact."
      )}
              </p>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
              <button type="button" class="btn btn-primary" id="btn-vfs-analyze" style="min-height:42px;" ${state.vfsBusy ? "disabled" : ""}>
                ${isAr ? "تحليل البيانات المحاكاة عبر المحرك" : "Analyze Simulated Telemetry"}
              </button>
              ${isSynced || isStaleAnalysis
        ? `<button type="button" class="btn btn-outline" id="btn-vfs-disconnect" style="min-height:42px;">${isAr ? "فصل المحاكاة" : "Exit Simulated Telemetry"
        }</button>`
        : ""
      }
            </div>
          </div>
          ${pipeRes && pipeRes.pipeline_status === "analyzed_simulated_telemetry" && pipeRes.analysis
        ? `<div class="chip-row" style="margin-top:4px;">
                   <span class="chip">🏷️ SIMULATED TELEMETRY</span>
                   <span class="chip">💧 ECw → Engine: <span class="ltr-num">${fmtNum(pipeRes.mapped_inputs?.salinity_value_ds_m, 2)} dS/m</span></span>
                   <span class="chip">🪣 Applied → Engine: <span class="ltr-num">${fmtNum(pipeRes.mapped_inputs?.reported_irrigation_l_per_day, 0)} L/day</span></span>
                   <span class="chip">🧪 Bulk EC as Lab ECe: <strong>No (Blocked)</strong></span>
                   <span class="chip">⚖️ Status: <strong>${esc(pipeRes.analysis.v04_optimization?.recommendation_status || "—")}</strong></span>
                 </div>`
        : ""
      }
          ${state.vfsError ? `<p style="color:var(--red-ink);margin:0;font-size:0.82rem;">${esc(state.vfsError)}</p>` : ""}
        </div>
      </section>`;
  }

  function wireVirtualFieldStationEvents(root) {
    if (!state.vfsState) {
      loadVirtualStationState();
      return;
    }
    root.querySelectorAll("[data-vfs-scenario]").forEach((btn) => {
      btn.onclick = () => {
        const scen = btn.getAttribute("data-vfs-scenario");
        if (scen) controlVirtualStation("set_scenario", scen);
      };
    });
    const startBtn = document.getElementById("btn-vfs-start");
    if (startBtn) startBtn.onclick = () => controlVirtualStation("start");
    const pauseBtn = document.getElementById("btn-vfs-pause");
    if (pauseBtn) pauseBtn.onclick = () => controlVirtualStation("pause");
    const stepBtn = document.getElementById("btn-vfs-step");
    if (stepBtn) stepBtn.onclick = () => controlVirtualStation("step");
    const resetBtn = document.getElementById("btn-vfs-reset");
    if (resetBtn) resetBtn.onclick = () => controlVirtualStation("reset");
    const analyzeBtn = document.getElementById("btn-vfs-analyze");
    if (analyzeBtn) analyzeBtn.onclick = () => runVirtualStationPipeline(false);
    const disconnectBtn = document.getElementById("btn-vfs-disconnect");
    if (disconnectBtn) {
      disconnectBtn.onclick = () => {
        state.vfsSyncedOverride = null;
        state.vfsPipelineResult = null;
        state.vfsStaleAnalysis = null;
        updateStatusStrip();
        refreshAnalysis();
      };
    }
    syncVfsTimer();
  }

  function renderHistoricalComparisonBody(isAr) {
    if (state.histSimError) {
      return `<p class="muted" style="color:var(--red-ink);">${esc(state.histSimError)}</p>`;
    }
    const h = state.histSim;
    if (!h) {
      return `
        <p class="muted">${isAr ? "اضغط الزر أعلاه لتشغيل مقارنة السياسات الثلاث على كامل 365 يوماً من طقس ليوا التاريخي (2025) باستخدام معلمات المزرعة الحالية." : "Click above to compare Fixed Baseline, Crop-Only, and Uncertainty-Aware policies across all 365 verified days of 2025 Liwa weather using the current farm parameters."}</p>
        <div class="caution-banner" id="hist-sim-benchmark-preview" role="note" style="margin-top:8px;">
          <span aria-hidden="true">📊</span>
          <div>${isAr
        ? "<strong>مرجع سيناريو الري المفرط التجريبي (2025):</strong> الثابت <strong>4,380 م³/سنة</strong> · احتياج المحصول فقط <strong>2,690 م³/سنة</strong> مع <strong>365 يوم تجاوز ملوحة اسمي</strong> · OasisGuard الواعي بعدم اليقين <strong>3,441.8 م³/سنة</strong> (<strong>−21.42%</strong> انخفاض نمذجي، <strong>0</strong> أيام عجز مائي أو تجاوز ملوحة اسمي — نتائج محاكاة تجريبية وليست وفورات ميدانية مقاسة، وتتطلب مراجعة مختص)."
        : "<strong>Synthetic Excess-Irrigation 2025 benchmark:</strong> Fixed baseline <strong>4,380 m³/yr</strong> · Crop-only <strong>2,690 m³/yr</strong> with <strong>365 nominal modeled salt-failure days</strong> · Uncertainty-aware OasisGuard <strong>3,441.8 m³/yr</strong> (<strong>21.42% modeled reduction</strong>, <strong>0</strong> nominal water-demand or salt-failure days — synthetic screening result, not measured field savings; specialist review required)."
      }</div>
        </div>
      `;
    }
    const ws = h.weather_summary || {};
    const pols = h.policies || {};
    const s0p = pols.fixed_baseline || {};
    const s1p = pols.crop_only || {};
    const up = pols.uncertainty_aware || {};
    const s0Vol = s0p.annual_volume_m3 != null ? fmtNum(s0p.annual_volume_m3, 1) : "—";
    const s1Vol = s1p.annual_volume_m3 != null ? fmtNum(s1p.annual_volume_m3, 1) : "—";
    const s1SaltFails = fmtNum(s1p.nominal_salinity_exceedance_days ?? s1p.salinity_exceedance_days ?? 0);
    const uInfeas = (up.infeasible_days || 0) > 0;
    const uVol = !uInfeas && up.annual_volume_m3 != null ? fmtNum(up.annual_volume_m3, 1) : null;
    const uDiffPct = !uInfeas && up.water_difference_vs_baseline_pct != null ? fmtNum(Math.abs(up.water_difference_vs_baseline_pct), 2) : null;
    const uDiffSign = !uInfeas && up.water_difference_vs_baseline_pct > 0 ? "−" : "+";
    const uWaterFails = fmtNum(up.nominal_water_demand_failure_days ?? up.water_demand_failure_days ?? 0);
    const uSaltFails = fmtNum(up.nominal_salinity_exceedance_days ?? up.salinity_exceedance_days ?? 0);
    const isSynthHist = h.provenance?.farm_parameters?.origin === "synthetic_demonstration";
    const rows = [
      { key: "fixed_baseline", name: isAr ? "الري المرجعي الثابت (S0)" : "Fixed Baseline (S0)", p: pols.fixed_baseline },
      { key: "crop_only", name: isAr ? "احتياج المحصول فقط (S1)" : "Crop-Only (S1, LF=0)", p: pols.crop_only },
      { key: "uncertainty_aware", name: isAr ? "البديل القوي بعدم اليقين (المرحلة ب)" : "Uncertainty-Aware (Phase B)", p: pols.uncertainty_aware },
    ];
    const seasonNames = isAr
      ? { winter: "الشتاء", spring: "الربيع", summer: "الصيف", autumn: "الخريف" }
      : { winter: "Winter", spring: "Spring", summer: "Summer", autumn: "Autumn" };

    return `
      <div class="caution-banner" id="hist-sim-takeaway" role="note" style="margin-bottom:10px;background:#eef7f1;border-color:#9fc5ad;color:var(--forest);">
        <span aria-hidden="true">🎯</span>
        <div>
          <strong>${isAr ? "ملخص مقارنة 365 يوماً (مقابل خفض الري للمحصول فقط):" : "365-Day Policy Takeaway (Why Crop-Only Alone Fails Salt Safety):"}</strong>
          <ul class="bullet-list" style="margin:6px 0 4px;">
            <li>${isAr
        ? `<strong>المرجعي الثابت (S0):</strong> <span class="ltr-num">${s0Vol} m³/yr</span>.`
        : `<strong>Fixed Baseline (S0):</strong> <span class="ltr-num">${s0Vol} m³/year</span>.`
      }</li>
            <li>${isAr
        ? `<strong>احتياج المحصول فقط (S1، دون غسل أملاح):</strong> <span class="ltr-num">${s1Vol} m³/yr</span>، لكنه يسجّل <strong><span class="ltr-num">${s1SaltFails}</span> يوماً من تجاوز الملوحة الاسمي</strong> خلال العام.`
        : `<strong>Crop-Only (S1, LF=0):</strong> <span class="ltr-num">${s1Vol} m³/year</span>, but suffers <strong><span class="ltr-num">${s1SaltFails}</span> nominal modeled salt-failure days</strong>.`
      }</li>
            <li>${uVol != null
        ? isAr
          ? `<strong>OasisGuard الواعي بعدم اليقين (المرحلة ب):</strong> <span class="ltr-num">${uVol} m³/yr</span> (<strong><span class="ltr-num">${uDiffSign}${uDiffPct}%</span></strong> مقابل الثابت) مع <strong><span class="ltr-num">${uWaterFails}</span> أيام عجز مائي</strong> و<strong><span class="ltr-num">${uSaltFails}</span> أيام تجاوز ملوحة اسمي</strong>.`
          : `<strong>Uncertainty-Aware OasisGuard (Phase B):</strong> <span class="ltr-num">${uVol} m³/year</span> (<strong><span class="ltr-num">${uDiffSign}${uDiffPct}%</span></strong> modeled difference vs. fixed baseline) with <strong><span class="ltr-num">${uWaterFails}</span> nominal water-demand</strong> and <strong><span class="ltr-num">${uSaltFails}</span> nominal salt-failure days</strong>.`
        : isAr
          ? `<strong>OasisGuard الواعي بعدم اليقين (المرحلة ب):</strong> محجوب بسبب عدم قابلية التحقق ضمن ملوحة المياه الحالية (${up.infeasible_days} يوماً غير ممكن).`
          : `<strong>Uncertainty-Aware OasisGuard (Phase B):</strong> Withheld due to high salinity infeasibility (${up.infeasible_days} infeasible days).`
      }</li>
          </ul>
          <span style="font-size:0.8rem;">${isAr
        ? `${isSynthHist ? "معلمات مزرعة تجريبية افتراضية" : "معلمات مزرعة مدخلة"} · توزيعات عدم يقين مفترضة غير معايرة · نتائج محاكاة إرشادية وليست وفورات ميدانية مقاسة وتتطلب مراجعة مختص.`
        : `${isSynthHist ? "Synthetic demonstration farm parameters" : "User-entered farm parameters"} · Assumed uncalibrated uncertainty distributions · Modeled screening result (NOT field-measured savings); specialist review required.`
      }</span>
        </div>
      </div>
      <div class="chip-row" style="margin-bottom:10px;">
        <span class="chip">🌍 ${esc(h.location_name || "Al Dhafra")} (${esc(h.date_start)} .. ${esc(h.date_end)})</span>
        <span class="chip">🌦️ ${isAr ? "إعادة تحليل طقس" : "Weather reanalysis"}: ${esc(ws.evaluated_days)}d · ET₀ ${fmtNum(ws.annual_et0_mm, 1)} mm</span>
        <span class="chip">🧪 ${h.provenance?.farm_parameters?.origin === "synthetic_demonstration" ? (isAr ? "معلمات تجريبية" : "Synthetic farm params") : (isAr ? "معلمات مدخلة" : "User farm params")}</span>
        <span class="chip">⚠️ ${isAr ? "إرشادي فقط — مراجعة المختص مطلوبة" : "Advisory only — specialist review required"}</span>
      </div>

      <div class="table-wrap">
        <table class="og-table">
          <thead>
            <tr>
              <th>${isAr ? "السياسة" : "Policy"}</th>
              <th>${isAr ? "الحجم السنوي (م³)" : "Annual (m³)"}</th>
              <th>${isAr ? "لكل نخلة (م³)" : "Per palm (m³)"}</th>
              <th>${isAr ? "الفرق عن المرجع" : "Diff vs. S0"}</th>
              <th>${isAr ? "عجز مائي اسمي (أيام)" : "Nominal Water Fail (d)"}</th>
              <th>${isAr ? "تجاوز ملوحة اسمي (أيام)" : "Nominal Salt Fail (d)"}</th>
              <th>${isAr ? "متوسط استيفاء MC المفترض" : "Shared-MC Assumed Sat."}</th>
            </tr>
          </thead>
          <tbody>
            ${rows
        .map(({ name, p }) => {
          if (!p) return "";
          const infeas = p.infeasible_days > 0;
          const volStr = infeas
            ? (isAr ? `محجوب (${p.infeasible_days} يوم غير ممكن)` : `Withheld (${p.infeasible_days}d infeasible)`)
            : p.annual_volume_m3 != null
              ? fmtNum(p.annual_volume_m3, 1)
              : "—";
          const diffStr = infeas
            ? (isAr ? "غير محسوب" : "Withheld")
            : p.water_difference_vs_baseline_pct != null
              ? `${p.water_difference_vs_baseline_pct > 0 ? "-" : "+"}${fmtNum(Math.abs(p.water_difference_vs_baseline_pct), 2)}%`
              : "—";
          const satStr = p.mean_assumed_satisfaction_fraction != null
            ? `${fmtNum(p.mean_assumed_satisfaction_fraction * 100, 1)}%`
            : "—";
          return `<tr>
                  <td><strong>${esc(name)}</strong></td>
                  <td class="ltr-num">${esc(volStr)}</td>
                  <td class="ltr-num">${p.per_palm_annual_m3 != null ? fmtNum(p.per_palm_annual_m3, 2) : "—"}</td>
                  <td class="ltr-num">${esc(diffStr)}</td>
                  <td class="ltr-num">${fmtNum(p.nominal_water_demand_failure_days ?? p.water_demand_failure_days)}</td>
                  <td class="ltr-num">${fmtNum(p.nominal_salinity_exceedance_days ?? p.salinity_exceedance_days)}</td>
                  <td class="ltr-num">${esc(satStr)}</td>
                </tr>`;
        })
        .join("")}
          </tbody>
        </table>
      </div>

      <div class="table-wrap" style="margin-top:12px;">
        <table class="og-table">
          <thead>
            <tr>
              <th>${isAr ? "الموسم" : "Season"}</th>
              <th>${isAr ? "متوسط ET₀ (مم/يوم)" : "Mean ET₀ (mm/d)"}</th>
              <th>S0 (m³)</th>
              <th>S1 (m³)</th>
              <th>${isAr ? "البديل القوي (م³)" : "Uncertainty-Aware (m³)"}</th>
            </tr>
          </thead>
          <tbody>
            ${["winter", "spring", "summer", "autumn"]
        .map((sk) => {
          const sw = ws.seasonal?.[sk] || {};
          const s0s = pols.fixed_baseline?.seasonal?.[sk] || {};
          const s1s = pols.crop_only?.seasonal?.[sk] || {};
          const rs = pols.uncertainty_aware?.seasonal?.[sk] || {};
          return `<tr>
                  <td><strong>${esc(seasonNames[sk])}</strong></td>
                  <td class="ltr-num">${sw.mean_et0_mm != null ? fmtNum(sw.mean_et0_mm, 2) : "—"}</td>
                  <td class="ltr-num">${s0s.volume_m3 != null ? fmtNum(s0s.volume_m3, 1) : "—"}</td>
                  <td class="ltr-num">${s1s.volume_m3 != null ? fmtNum(s1s.volume_m3, 1) : "—"}</td>
                  <td class="ltr-num">${rs.volume_m3 != null ? fmtNum(rs.volume_m3, 1) : (isAr ? "محجوب" : "Withheld")}</td>
                </tr>`;
        })
        .join("")}
          </tbody>
        </table>
      </div>

      <p class="muted" id="hist-sim-scientific-limitation" style="margin-top:10px;">
        <strong>${isAr ? "تنبيه علمي:" : "Scientific limitation:"}</strong>
        ${esc(
          isAr
            ? "تُعد قيم ECe_ss اليومية النمذجية تقديرات فحص مستقلة لحالة التوازن المستقر وفق FAO-29 لكل يوم حسب الطلب المناخي، ويجب عدم تفسيرها أبداً كمسار ديناميكي أو عابر معتمد لملوحة تربة منطقة الجذور (لا يتم في هذا الفحص محاكاة تخزين الأملاح في التربة أو تشتتها أو موازنة الكتلة متعددة الأيام). تفترض أحجام الغسل وجود صرف تحت سطحي غير معاق أسفل منطقة جذور النخيل؛ ولا ينمذج النظام قدرة الصرف الخاصة بالموقع أو مخاطر الطبقات الصماء وتغدق التربة أو منسوب المياه المعلق أو المصير البيئي اللاحق لمياه الصرف المالحة المغسولة، ما يتطلب تحققاً هيدروجيولوجياً وزراعياً محلياً."
            : `${h.disclosures?.steady_state_disclaimer || ""} ${h.disclosures?.drainage_and_salt_fate_limitation || ""}`.trim()
        )}
      </p>
    `;
  }

  async function runHistoricalComparison() {
    if (state.histSimBusy) return;
    if (state.histSimAbort) {
      try {
        state.histSimAbort.abort();
      } catch (_) { }
    }
    const hReqId = ++state.histSimSeq;
    const hAbort = typeof AbortController !== "undefined" ? new AbortController() : null;
    state.histSimAbort = hAbort;
    state.histSimBusy = true;
    state.histSimError = null;
    renderActiveView();
    try {
      const c = state.activeConfig;
      const res = await apiJson("/historical/simulate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        timeoutMs: 45000,
        signal: hAbort ? hAbort.signal : undefined,
        body: JSON.stringify({
          area_m2: Math.max(1, Number(c.area_m2 || 1000)),
          tree_count: Math.max(1, Math.round(Number(c.tree_count || 50))),
          kc: Math.max(0, Number(c.kc ?? 0.9)),
          effective_rain_mm_per_day: Math.max(0, Number(c.effective_rain_mm_per_day ?? 0)),
          efficiency_percent: Math.min(100, Math.max(1, Number(c.efficiency_percent ?? 85))),
          baseline_daily_liters: Math.max(0, Number(c.reported_irrigation_l_per_day ?? 8000)),
          ecw_ds_m: Math.max(0, Number(c.ec_value_ds_m ?? 2.5)),
          irrigation_method: c.irrigation_method || "drip",
          farm_parameters_origin: c.origin === "synthetic_demonstration" ? "synthetic_demonstration" : "measured",
          drainage_evidence_confirmed: Boolean(c.drainage_evidence_confirmed),
          has_recent_lab_ece: Boolean(c.salinity_kind === "ece" && c.measured_at),
          mc_samples: 400,
          seed: 42,
          min_satisfaction_fraction: Number((state.mcTargetPct || 85) / 100),
          include_daily_timeline: false,
          include_visual_farm_frames: false,
        }),
      });
      if (hReqId !== state.histSimSeq) return;
      state.histSim = res;
    } catch (err) {
      if (err && err.isSuperseded) return;
      if (hReqId !== state.histSimSeq) return;
      state.histSimError = err.message;
    } finally {
      if (hReqId === state.histSimSeq) {
        state.histSimAbort = null;
        state.histSimBusy = false;
        renderActiveView();
      }
    }
  }

  function startSimulationCanvasLoop(vf, panels) {
    if (state.simAnimHandle) cancelAnimationFrame(state.simAnimHandle);
    let tick = 0;

    function layerFill(status, i) {
      if (status === "high") return ["#FCA5A5", "#F87171", "#EF4444", "#DC2626"][i] + "55";
      if (status === "moderate") return ["#FDE68A", "#FCD34D", "#FBBF24", "#F59E0B"][i] + "55";
      if (status === "low") return ["#D1FAE5", "#A7F3D0", "#6EE7B7", "#34D399"][i] + "48";
      return "#CBD5E166";
    }

    function drawPalm(ctx, x, groundY, riskLevel) {
      const trunkH = 48;
      ctx.strokeStyle = "#7C4D2B";
      ctx.lineWidth = 5;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(x, groundY);
      ctx.quadraticCurveTo(x + 3, groundY - trunkH * 0.5, x, groundY - trunkH);
      ctx.stroke();

      const cy = groundY - trunkH;
      ctx.strokeStyle = riskLevel === "high" ? "#9A8F3A" : riskLevel === "moderate" ? "#5B8A3C" : "#1F7A4C";
      ctx.lineWidth = 2.6;
      [-2.5, -2.0, -1.5, -1.0, -0.5, -0.15].forEach((a) => {
        const len = 25;
        ctx.beginPath();
        ctx.moveTo(x, cy);
        ctx.quadraticCurveTo(x + Math.cos(a) * len * 0.55, cy + Math.sin(a) * len * 0.8 - 5, x + Math.cos(a) * len, cy + Math.sin(a) * len + 5);
        ctx.stroke();
      });
    }

    function drawOne(canvas, panel) {
      const dpr = Math.min(window.devicePixelRatio || 1, 2.5);
      const w = Math.max(240, canvas.clientWidth || 360);
      const h = Math.max(260, canvas.clientHeight || 290);
      const targetW = Math.round(w * dpr);
      const targetH = Math.round(h * dpr);
      if (canvas.width !== targetW) canvas.width = targetW;
      if (canvas.height !== targetH) canvas.height = targetH;
      const ctx = canvas.getContext("2d");
      ctx.save();
      ctx.scale(dpr, dpr);
      ctx.clearRect(0, 0, w, h);

      const groundY = Math.round(h * 0.34);
      const soilBot = Math.round(h * 0.83);
      const soilH = soilBot - groundY;

      const sky = ctx.createLinearGradient(0, 0, 0, groundY);
      sky.addColorStop(0, "#D6EEFF");
      sky.addColorStop(1, "#F4FAFF");
      ctx.fillStyle = sky;
      ctx.fillRect(0, 0, w, groundY);

      ctx.fillStyle = "#FBBF24";
      ctx.beginPath();
      ctx.arc(w - 24, 24, Math.min(18, 9 + (vf.et0_mm_per_day || 6) * 0.8), 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = "#E9D8B8";
      ctx.fillRect(0, groundY, w, soilH);

      const layers = panel.layers || [];
      const lh = soilH / 4;
      layers.forEach((lay, idx) => {
        const ly = groundY + idx * lh;
        ctx.fillStyle = layerFill(lay.status, idx);
        ctx.fillRect(0, ly, w, lh);
        ctx.strokeStyle = "rgba(92,70,45,0.22)";
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(0, ly);
        ctx.lineTo(w, ly);
        ctx.stroke();
        ctx.fillStyle = "#1E293B";
        ctx.font = "600 10px sans-serif";
        const eTxt = lay.ece_mid_ds_m != null ? `${lay.ece_mid_ds_m} dS/m` : "—";
        ctx.fillText(`${lay.quarter_id} (${lay.uptake_pct}%) · ${eTxt}`, 8, ly + 14);
      });

      ctx.fillStyle = "#D6C5A5";
      ctx.fillRect(0, soilBot, w, h - soilBot);
      ctx.fillStyle = "#1E293B";
      ctx.font = "600 10px sans-serif";
      ctx.fillText(
        panel.lf && panel.lf > 0 ? `Conceptual leaching (LF=${(panel.lf * 100).toFixed(1)}%)` : "Zero modeled drainage (LF=0%)",
        8,
        Math.min(h - 9, soilBot + 17)
      );

      const count = Math.max(2, Math.min(5, Math.round(Math.log2((vf.tree_count || 50) + 1)) - 1));
      const padX = 44;
      const stepX = count > 1 ? (w - 2 * padX) / (count - 1) : 0;
      const xs = [];
      for (let i = 0; i < count; i++) {
        const px = count === 1 ? w / 2 : padX + i * stepX;
        xs.push(px);
        drawPalm(ctx, px, groundY, panel.risk_level);
      }

      ctx.strokeStyle = "#1E293B";
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(16, groundY - 2);
      ctx.lineTo(w - 16, groundY - 2);
      ctx.stroke();

      const volRatio = Math.max(0.25, Math.min(2.0, (panel.daily_liters || 0) / Math.max(1, vf.baseline.daily_liters || 8000)));
      const hasDrain = (panel.lf || 0) > 0.001;
      const ecwVal = vf.ecw_ds_m || 0;

      xs.forEach((px, pIdx) => {
        ctx.fillStyle = "#0284C7";
        ctx.beginPath();
        ctx.arc(px, groundY - 2, 3.6, 0, Math.PI * 2);
        ctx.fill();

        const drops = Math.max(2, Math.min(6, Math.round(3 * volRatio)));
        for (let d = 0; d < drops; d++) {
          const ph = ((tick * 0.016 * volRatio) + d / drops + pIdx * 0.17) % 1;
          const dy = groundY + 4 + ph * (hasDrain ? h - groundY - 6 : soilH * 0.8);
          const dx = px + Math.sin(ph * 6 + d) * 7;
          ctx.fillStyle = dy > soilBot ? "#10B981" : "#0284C7";
          ctx.beginPath();
          ctx.arc(dx, dy, 2.6, 0, Math.PI * 2);
          ctx.fill();
        }

        const salts = Math.max(0, Math.min(8, Math.round(ecwVal * 0.85)));
        for (let s = 0; s < salts; s++) {
          const sp = ((tick * (hasDrain ? 0.008 : 0.0025)) + s / Math.max(1, salts) + pIdx * 0.21) % 1;
          const sy = hasDrain
            ? groundY + 10 + sp * (h - groundY - 16)
            : groundY + soilH * 0.5 + Math.sin(sp * Math.PI * 2 + s) * (soilH * 0.28);
          const sx = px + ((s % 2 === 0 ? 1 : -1) * (5 + (s * 3.1) % 13));
          ctx.fillStyle = panel.risk_level === "high" ? "#DC2626" : "#D97706";
          ctx.fillRect(sx - 2, sy - 2, 4, 4);
        }
      });

      ctx.restore();
    }

    function step() {
      if (state.page !== "simulation") return;
      if (state.simPlaying) tick += 1;
      panels.forEach((p, idx) => {
        const el = document.getElementById(`sim-canvas-${idx}`);
        if (el) drawOne(el, p);
      });
      state.simAnimHandle = requestAnimationFrame(step);
    }
    state.simAnimHandle = requestAnimationFrame(step);
  }

  /* ===================== VIEW 4: CONTEXT-AWARE AI ASSISTANT ===================== */
  function renderAssistant(root) {
    const isAr = state.lang === "ar";
    const cp = state.copilotStatus || { api_key_configured: false, provider: "gemini", model: "gemini-2.5-flash" };
    const quickQs = isAr
      ? [
        "كم يحتاج النخيل من المياه اليوم؟",
        "هل مستوى الملوحة آمن للنخيل حالياً؟",
        "هل يمكنني تقليل كمية المياه بأمان في هذه المزرعة؟",
        "ما أهم فحص ميداني يجب أن أبدأ به؟",
      ]
      : [
        "How much water do my date palms need today?",
        "Is the salt level safe for my palms right now?",
        "Can I safely use less water on this farm?",
        "What is the most helpful measurement to check next?",
      ];

    const formatProviderBadge = (m) => {
      if (m.role !== "assistant") return "";
      const isLive = m.mode_used === "llm";
      const isNetOffline = m.fallback_category === "network_offline" || Boolean(m.network_offline);
      const badgeLabel = isLive
        ? isAr
          ? "المساعد الذكي متصل"
          : "AI Online"
        : isNetOffline
          ? isAr
            ? "لا يوجد اتصال بالإنترنت"
            : "No Internet Connection"
          : isAr
            ? "الإرشاد غير المتصل"
            : "Offline Guidance";
      const badgeClass = isLive ? "is-live" : isNetOffline ? "is-offline-net" : "is-fallback";
      const statusSub = !isLive && !isNetOffline
        ? isAr
          ? "خدمة الذكاء الاصطناعي غير متاحة — تم استخدام الإرشاد الحتمي"
          : "AI service unavailable — using deterministic guidance"
        : "";
      return `<div class="chat-provider-bar" data-answer-mode="${esc(m.mode_used || "offline_deterministic_fallback")}" data-fallback-cat="${esc(m.fallback_category || "")}">
        <span class="chat-provider-badge ${badgeClass}"><span class="status-dot-inline" aria-hidden="true"></span>${esc(badgeLabel)}</span>
        ${statusSub ? `<span class="chat-provider-sub">${esc(statusSub)}</span>` : ""}
      </div>`;
    };

    const formatTechDetails = (m) => {
      if (m.role !== "assistant") return "";
      const isLive = m.mode_used === "llm";
      const isNetOffline = m.fallback_category === "network_offline" || Boolean(m.network_offline);
      const catLabels = isAr
        ? {
          quota_exceeded: "تجاوز حصة مزود الذكاء الاصطناعي",
          timeout: "انتهت مهلة استجابة المزود",
          authentication_error: "مفتاح أو مصادقة المزود غير متاحة",
          provider_error: "خطأ مؤقت من مزود الذكاء الاصطناعي",
          guardrail_rejection: "تحويل احتياطي لحماية الضوابط",
          offline_only_requested: "تم طلب الوضع الحتمي غير المتصل",
          network_offline: "الجهاز غير متصل بالإنترنت",
          client_error: "تعذر الوصول إلى الخادم",
        }
        : {
          quota_exceeded: "AI provider quota exceeded",
          timeout: "AI provider request timed out",
          authentication_error: "AI credentials unavailable",
          provider_error: "Temporary AI provider error",
          guardrail_rejection: "Guardrail fallback triggered",
          offline_only_requested: "Deterministic offline mode requested",
          network_offline: "Device has no internet connection",
          client_error: "Backend connection error",
        };
      const rows = [];
      const providerVal = isLive
        ? `${m.provider || "gemini"}${m.model ? ` (${m.model})` : ""}`
        : isAr
          ? `المحرك الحتمي الاحتياطي${m.provider ? ` (المزود المهيّأ: ${m.provider})` : ""}`
          : `Deterministic fallback${m.provider ? ` (configured: ${m.provider})` : ""}`;
      rows.push(`<div><strong>${isAr ? "المزود" : "Provider"}:</strong> <span class="ltr-num">${esc(providerVal)}</span></div>`);
      rows.push(
        `<div><strong>${isAr ? "الاتصال" : "Connectivity"}:</strong> ${esc(
          isNetOffline
            ? isAr
              ? "الجهاز غير متصل بالإنترنت"
              : "Internet disconnected"
            : isLive
              ? isAr
                ? "متصل بالإنترنت وخدمة الذكاء الاصطناعي متاحة"
                : "Internet connected · AI service available"
              : isAr
                ? "متصل بالإنترنت · خدمة الذكاء الاصطناعي غير متاحة حالياً"
                : "Internet connected · AI service unavailable"
        )}</div>`
      );
      if (!isLive && m.fallback_category) {
        const reasonTxt = catLabels[m.fallback_category] || m.fallback_category;
        rows.push(`<div><strong>${isAr ? "سبب التحويل الاحتياطي" : "Fallback reason"}:</strong> ${esc(reasonTxt)}</div>`);
      }
      if (m.latency_ms != null) {
        rows.push(`<div><strong>${isAr ? "زمن الاستجابة" : "Latency"}:</strong> <span class="ltr-num">${Math.round(Number(m.latency_ms))} ms</span></div>`);
      }
      if (m.correlation_id) {
        rows.push(`<div><strong>${isAr ? "معرّف التتبع" : "Correlation ID"}:</strong> <span class="ltr-num">#${esc(m.correlation_id)}</span></div>`);
      }
      return `<details class="chat-tech-details">
        <summary>${isAr ? "تفاصيل فنية" : "Technical details"}</summary>
        <div class="chat-tech-body">${rows.join("")}</div>
      </details>`;
    };

    const headerStatusClass = state.isOffline
      ? "is-offline-net"
      : cp.api_key_configured
        ? "is-live"
        : "is-fallback";
    const headerStatusLabel = state.isOffline
      ? isAr
        ? "لا يوجد اتصال بالإنترنت"
        : "No Internet Connection"
      : cp.api_key_configured
        ? isAr
          ? "المساعد الذكي متصل"
          : "AI Online"
        : isAr
          ? "الإرشاد غير المتصل"
          : "Offline Guidance";
    const headerStatusTitle = state.isOffline
      ? isAr
        ? "الجهاز غير متصل بالإنترنت حالياً"
        : "Your device is offline"
      : cp.api_key_configured
        ? isAr
          ? "خدمة الذكاء الاصطناعي متاحة مع تحويل تلقائي للإرشاد الحتمي عند الحاجة"
          : "Live AI available with automatic deterministic fallback"
        : isAr
          ? "متصل بالإنترنت، لكن خدمة الذكاء الاصطناعي غير مهيّأة — يتم استخدام الإرشاد الحتمي"
          : "Internet connected, AI service unconfigured — using deterministic guidance";

    root.innerHTML = `
      <div class="section-stack">
        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:10px;">
            <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
              <span id="ai-status-pill" class="chat-provider-badge ${headerStatusClass}" title="${esc(headerStatusTitle)}">
                <span class="status-dot-inline" aria-hidden="true"></span>${esc(headerStatusLabel)}
              </span>
              <select id="ai-audience-sel" aria-label="Response style" style="min-height:40px;padding:6px 10px;border-radius:10px;border:1px solid var(--line);font:inherit;font-weight:700;">
                <option value="farmer" ${state.chatAudience === "farmer" ? "selected" : ""}>${esc(tr("ai_audience_farmer"))}</option>
                <option value="expert" ${state.chatAudience === "expert" ? "selected" : ""}>${esc(tr("ai_audience_expert"))}</option>
              </select>
              <select id="chat-voice-select" aria-label="${esc(tr("voice_select_label"))}" style="min-height:40px;max-width:100%;padding:6px 10px;border-radius:10px;border:1px solid var(--line);background:var(--surface);color:var(--ink);font:inherit;font-size:0.86rem;font-weight:600;">
                ${renderVoiceOptionsHtml()}
              </select>
              <button type="button" class="btn btn-outline" id="btn-chat-voice-preview" data-tts-key="chat_preview" data-tts-idle-label="🎧 ${esc(tr("voice_preview"))}" data-tts-state="idle" aria-pressed="false" style="min-height:40px;padding:6px 12px;font-size:0.84rem;">🎧 ${esc(tr("voice_preview"))}</button>
            </div>
            <button type="button" class="btn btn-outline" id="btn-ai-clear" style="min-height:40px;">${esc(tr("ai_clear_btn"))}</button>
          </div>

          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:8px;margin-bottom:14px;">
            ${quickQs
        .map((q) => `<button type="button" class="btn btn-soft" data-quick-q="${esc(q)}" style="justify-content:flex-start;text-align:start;font-size:0.86rem;">${esc(q)}</button>`)
        .join("")}
          </div>

          <div class="chat-thread" id="chat-thread" aria-live="polite">
            ${state.chatMessages.length
        ? state.chatMessages
          .map(
            (m, idx) =>
              `<div class="chat-bubble ${esc(m.role)}">
                          ${formatProviderBadge(m)}
                          <div class="${m.role === "assistant" ? "chat-md" : ""}">${m.role === "assistant" ? renderSafeMarkdown(m.content) : esc(m.content)}</div>
                          ${m.role === "assistant"
                ? `<div style="margin-top:8px;display:flex;gap:6px;flex-wrap:wrap;">
                                   <button type="button" class="btn btn-soft" data-speak-msg="${idx}" data-tts-key="chat_msg:${idx}" data-tts-idle-label="🔊 ${isAr ? "استمع" : "Listen"}" data-tts-state="idle" aria-pressed="false" style="min-height:36px;padding:4px 10px;font-size:0.78rem;">🔊 ${isAr ? "استمع" : "Listen"}</button>
                                 </div>
                                 ${formatTechDetails(m)}`
                : ""
              }
                        </div>`
          )
          .join("")
        : `<p class="muted">${isAr ? "ابدأ بطرح سؤال عن ري النخيل أو الملوحة أو بدائل الترشيد لمزرعتك النشطة." : "Ask a question about today's palm water demand, salt risk, or irrigation options for your active farm."}</p>`
      }
          </div>

          <form class="ai-input-bar" id="chat-form" style="margin-top:12px;">
            <input type="text" id="chat-input" placeholder="${esc(tr("ai_quick_placeholder"))}" aria-label="${esc(tr("ai_quick_placeholder"))}" ${state.chatBusy ? "disabled" : ""} />
            <button type="button" class="icon-btn" id="chat-mic-btn" title="Voice input" aria-label="Voice input">
              <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 10a7 7 0 0 0 14 0"/><path d="M12 17v5"/></svg>
            </button>
            <button type="submit" class="btn btn-primary" style="min-height:42px;padding:6px 16px;" ${state.chatBusy ? "disabled" : ""}>${state.chatBusy ? "…" : esc(tr("ai_send"))}</button>
          </form>
          <p class="voice-status-note" id="chat-voice-status" ${state.voiceNotice ? "" : "hidden"} role="status" aria-live="polite">${esc(state.voiceNotice)}</p>
          ${state.ttsStatus && state.ttsStatus.ready && !isSyntheticVoiceSource()
        ? `<label class="muted" style="display:flex;align-items:center;gap:8px;font-size:0.82rem;margin-top:6px;cursor:pointer;">
                   <input type="checkbox" id="chk-chat-tts-consent" ${state.ttsExternalConsent ? "checked" : ""} />
                   <span>${esc(tr("voice_private_consent_label"))}</span>
                 </label>`
        : ""
      }
        </div>
      </div>
    `;

    document.getElementById("ai-audience-sel").onchange = (e) => {
      state.chatAudience = e.target.value;
    };
    document.getElementById("btn-ai-clear").onclick = () => {
      state.chatMessages = [];
      state.voiceNotice = "";
      renderActiveView();
    };
    root.querySelectorAll("[data-quick-q]").forEach((btn) => {
      btn.onclick = () => sendChatQuestion(btn.getAttribute("data-quick-q"));
    });
    const voiceStatusEl = document.getElementById("chat-voice-status");
    const chatVoiceSel = document.getElementById("chat-voice-select");
    const chatPreviewBtn = document.getElementById("btn-chat-voice-preview");
    if (chatVoiceSel) {
      chatVoiceSel.onchange = (e) => {
        setSelectedVoice(e.target.value);
      };
    }
    if (chatPreviewBtn) {
      chatPreviewBtn.onclick = () => {
        previewSelectedVoice({
          lang: state.lang,
          statusEl: voiceStatusEl,
          triggerBtn: chatPreviewBtn,
          targetKey: "chat_preview",
        });
      };
    }
    const consentChatChk = document.getElementById("chk-chat-tts-consent");
    if (consentChatChk) {
      consentChatChk.onchange = (e) => {
        state.ttsExternalConsent = Boolean(e.target.checked);
      };
    }
    root.querySelectorAll("[data-speak-msg]").forEach((btn) => {
      btn.onclick = () => {
        const idx = Number(btn.getAttribute("data-speak-msg"));
        const msg = state.chatMessages[idx];
        if (!msg) return;
        const summary = msg.spoken_summary
          ? expandScientificTextForSpeech(msg.spoken_summary, state.lang)
          : buildAssistantSpeechSummary(msg.content, state.lang);
        speakWithOptionalGemini({
          text: summary,
          lang: state.lang,
          statusEl: voiceStatusEl,
          triggerBtn: btn,
          targetKey: `chat_msg:${idx}`,
          contentKind: "dynamic_answer",
          replayKey: `chat:${idx}`,
        });
      };
    });
    syncTtsButtonsUI();
    wireVoiceDictation(document.getElementById("chat-mic-btn"), document.getElementById("chat-input"), voiceStatusEl);
    document.getElementById("chat-form").onsubmit = (e) => {
      e.preventDefault();
      const q = document.getElementById("chat-input").value.trim();
      if (q) sendChatQuestion(q);
    };
  }

  async function sendChatQuestion(question) {
    if (state.chatBusy) return;
    state.chatBusy = true;
    const history = state.chatMessages.slice(-8).map((m) => ({ role: m.role, content: m.content }));
    state.chatMessages.push({ role: "user", content: question });
    renderActiveView();

    try {
      const opt = state.analysis?.v04_optimization || {};
      const bRisk = opt.baseline_assessment?.risk || {};
      const resp = await apiJson("/copilot/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        timeoutMs: 32000,
        body: JSON.stringify({
          question,
          lang: state.lang,
          audience: state.chatAudience,
          analysis: getEffectiveAnalysisPayload(),
          farm_profile: {
            name: activeFarmName(),
            origin: getEffectiveOrigin(),
          },
          weather_meta: state.weatherMeta || { provenance: state.activeConfig.origin },
          dashboard_context: {
            workspace: state.chatAudience === "farmer" ? "Farm Dashboard" : "Advanced Analytics",
            active_page: state.page,
            source_mode:
              state.vfsSyncedOverride || state.vfsStaleAnalysis
                ? "simulated_telemetry"
                : state.sourceId.startsWith("demo:")
                  ? "synthetic"
                  : "saved_farm",
            active_scenario: activeFarmName(),
            virtual_station_active: Boolean(state.vfsSyncedOverride || state.vfsStaleAnalysis),
            telemetry_stale: Boolean(state.vfsStaleAnalysis),
            telemetry_stale_info: state.vfsStaleAnalysis || null,
            virtual_station: state.vfsSyncedOverride || state.vfsStaleAnalysis ? state.vfsState?.latest || null : null,
            salinity_indicator: {
              level: bRisk.level || "insufficient_evidence",
              modeled_baseline_ece_ds_m: bRisk.ece_projected_ds_m ?? null,
            },
          },
          history,
        }),
      });
      state.chatMessages.push({
        role: "assistant",
        content: resp.reply,
        spoken_summary: resp.spoken_summary || null,
        mode_used: resp.mode_used || "offline_deterministic_fallback",
        provider: resp.provider || "gemini",
        model: resp.model || null,
        fallback_category: resp.fallback_category || null,
        fallback_reason: resp.fallback_reason || null,
        correlation_id: resp.correlation_id || null,
        latency_ms: resp.latency_ms ?? null,
      });
    } catch (err) {
      state.chatMessages.push({
        role: "assistant",
        content: `${tr("api_offline")} (${err.message})`,
        mode_used: "offline_deterministic_fallback",
        fallback_category: state.isOffline ? "network_offline" : "client_error",
        network_offline: Boolean(state.isOffline),
      });
    } finally {
      state.chatBusy = false;
      renderActiveView();
      const thread = document.getElementById("chat-thread");
      if (thread) thread.scrollTop = thread.scrollHeight;
    }
  }

  function wireVoiceDictation(btn, inputEl, statusEl) {
    if (!btn || !inputEl) return;
    const showVoiceNote = (msg) => {
      state.voiceNotice = msg;
      if (statusEl) {
        statusEl.textContent = msg;
        statusEl.hidden = !msg;
      }
    };
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) {
      btn.style.opacity = "0.55";
      btn.title = tr("voice_mic_unavail");
      btn.onclick = () => {
        showVoiceNote(tr("voice_mic_unavail"));
        inputEl.focus();
      };
      return;
    }
    btn.onclick = () => {
      showVoiceNote("");
      try {
        const rec = new SR();
        rec.lang = state.lang === "ar" ? "ar-AE" : "en-US";
        rec.interimResults = false;
        btn.classList.add("listening");
        rec.onresult = (ev) => {
          const transcript = ev.results?.[0]?.[0]?.transcript || "";
          if (transcript) {
            inputEl.value = transcript;
            inputEl.focus();
          }
        };
        rec.onend = () => btn.classList.remove("listening");
        rec.onerror = (ev) => {
          btn.classList.remove("listening");
          const code = (ev && ev.error) || "";
          if (code === "not-allowed" || code === "service-not-allowed") {
            showVoiceNote(tr("voice_mic_denied"));
          } else if (code === "no-speech") {
            showVoiceNote(tr("voice_mic_nospeech"));
          } else if (code === "network") {
            showVoiceNote(tr("voice_mic_network"));
          } else {
            showVoiceNote(tr("voice_mic_unavail"));
          }
          inputEl.focus();
        };
        rec.start();
      } catch (_) {
        btn.classList.remove("listening");
        showVoiceNote(tr("voice_mic_unavail"));
        inputEl.focus();
      }
    };
  }

  /* ===================== VIEW 5: REPORTS & ANONYMOUS FEEDBACK ===================== */
  function buildPlainTextFieldSummary(isAr) {
    const res = state.analysis || {};
    const opt = res.v04_optimization || {};
    const crop = res.crop || {};
    const c = state.activeConfig || {};
    const baseL = Number(c.reported_irrigation_l_per_day || 0);
    const trees = Math.max(1, Number(c.tree_count || 50));
    const cropGrossL = Number(crop.gross_volume_l_per_day || 0);
    const bestAlt = opt.actionable_recommendation || opt.best_feasible_alternative;
    const riskLvl = opt.baseline_assessment?.risk?.level || "insufficient_evidence";
    const miTop = (opt.measurement_intelligence?.rankings || [])[0];
    if (isAr) {
      return [
        `🌴 ملخص OasisGuard AI الحتمي (${activeFarmName()})`,
        `• احتياج المحصول فقط (ETc/Ea): ${fmtNum(cropGrossL, 0)} لتر/يوم (${fmtNum(cropGrossL / trees, 1)} لتر/نخلة)`,
        `• الري الحالي المسجل: ${fmtNum(baseL, 0)} لتر/يوم (${fmtNum(baseL / trees, 1)} لتر/نخلة)`,
        bestAlt
          ? `• البديل النمذجي الآمن للملوحة: ${fmtNum(bestAlt.daily_liters, 0)} لتر/يوم (غسل ${fmtNum((bestAlt.leaching_fraction || 0) * 100, 1)}%)`
          : `• البديل النمذجي: محتجز لمراجعة المختص ومخاطر الملوحة`,
        `• خطر الملوحة النمذجي الحالي: ${tr("risk_" + riskLvl)}`,
        miTop ? `• أهم فحص ميداني مقترح: ${miTop.parameter_label_ar || miTop.parameter}` : "",
        state.vfsStaleAnalysis ? "⚠️ تنبيه: بيانات الاستشعار المحاكاة قديمة — الأرقام للاطلاع فقط وليست توصية حالية." : "",
        "⚠️ إرشاد لدعم القرار فقط (FAO-56/FAO-29) — يتطلب فحص ECe المخبري ومراجعة مهندس زراعي قبل تعديل الري.",
      ]
        .filter(Boolean)
        .join("\n");
    }
    return [
      `🌴 OasisGuard AI Field Briefing (${activeFarmName()})`,
      `• Crop-only demand (ETc/Ea): ${fmtNum(cropGrossL, 0)} L/day (${fmtNum(cropGrossL / trees, 1)} L/palm)`,
      `• Current baseline irrigation: ${fmtNum(baseL, 0)} L/day (${fmtNum(baseL / trees, 1)} L/palm)`,
      bestAlt
        ? `• Modeled salt-safe candidate: ${fmtNum(bestAlt.daily_liters, 0)} L/day (LF ${fmtNum((bestAlt.leaching_fraction || 0) * 100, 1)}%)`
        : `• Modeled reduction candidate: Withheld (high salt risk or missing evidence)`,
      `• Current modeled salt risk: ${tr("risk_" + riskLvl)}`,
      miTop ? `• Top next field check: ${miTop.parameter_label || miTop.parameter}` : "",
      state.vfsStaleAnalysis ? "⚠️ Warning: Outdated simulated telemetry — retained reference snapshot only (not current)." : "",
      "⚠️ Advisory decision-support screening only (FAO-56/FAO-29) — confirm dated lab soil ECe, subsurface drainage, and specialist review before field changes.",
    ]
      .filter(Boolean)
      .join("\n");
  }

  function renderReports(root) {
    const isAr = state.lang === "ar";
    const isSimTelem = Boolean(state.vfsSyncedOverride || state.analysis?.input_provenance?.is_simulated_telemetry);
    const opt = state.analysis?.v04_optimization || {};
    const mcAlt = opt.monte_carlo_uncertainty?.min_water_robust_alternative;
    const feasAlt = mcAlt || opt.actionable_recommendation || opt.best_feasible_alternative;
    const baseDailyL = Number(state.activeConfig?.reported_irrigation_l_per_day || 0);
    const altDailyL = feasAlt && !state.vfsStaleAnalysis ? Number(feasAlt.daily_liters || 0) : null;
    const dailySavedM3 = altDailyL != null ? (baseDailyL - altDailyL) / 1000.0 : null;
    const annualSavedM3 = dailySavedM3 != null ? dailySavedM3 * 365.0 : null;
    const kwhPerM3 = Number(state.pumpKwhPerM3 ?? 0.45);
    const aedPerKwh = Number(state.elecTariffAedPerKwh ?? 0.30);
    const annualDeltaKwh = annualSavedM3 != null ? annualSavedM3 * kwhPerM3 : null;
    const annualDeltaAed = annualDeltaKwh != null ? annualDeltaKwh * aedPerKwh : null;

    root.innerHTML = `
      <div class="section-stack">
        ${renderVfsStaleBanner(isAr)}
        ${isSimTelem && !state.vfsStaleAnalysis
        ? `<div class="caution-banner" role="note">
                 <span aria-hidden="true">📡</span>
                 <div><strong>${isAr ? "بيانات استشعار محاكاة (SIMULATED TELEMETRY)" : "SIMULATED TELEMETRY Active"}:</strong> ${isAr
          ? "التقارير المصدّرة حالياً تتضمن بيانات نموذج المحطة الحقلية الافتراضية (ESP32) وليست قياسات حساسات حقيقية."
          : "Exported reports currently reflect Virtual Field Station ESP32 simulated telemetry — NOT physical field sensor measurements."
        }</div>
               </div>`
        : ""
      }
        <div class="card">
          <h2 class="section-title">📄 ${esc(tr("nav_reports"))}</h2>
          <p class="muted">${esc(tr("reports_intro"))}</p>
          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px;margin-top:14px;">
            <button type="button" class="btn btn-primary" data-dl="farmer:html">⬇ ${esc(tr("dl_farmer_html"))}</button>
            <button type="button" class="btn btn-soft" data-dl="farmer:md">⬇ ${esc(tr("dl_farmer_md"))}</button>
            <button type="button" class="btn btn-outline" data-dl="expert:html">⬇ ${esc(tr("dl_tech_html"))}</button>
            <button type="button" class="btn btn-outline" data-dl="expert:json">⬇ ${esc(tr("dl_tech_json"))}</button>
            <button type="button" class="btn btn-outline" data-dl="expert:csv">⬇ ${esc(tr("dl_tech_csv"))}</button>
            <button type="button" class="btn btn-soft" id="btn-copy-field-summary">📋 ${isAr ? "نسخ ملخص واتساب / SMS للمشرف" : "Copy WhatsApp / SMS Field Summary"}</button>
          </div>
          <p class="muted" id="report-hash-note" style="margin-top:10px;" role="status" aria-live="polite"></p>
        </div>

        <div class="card" id="pumping-cost-estimator">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
            <h3 class="section-title" style="margin:0;">⚡ ${isAr ? "حاسبة تقديرية لاستهلاك طاقة الضخ وتكلفة المياه" : "Modeled Water & Pumping Energy / Cost Estimator"}</h3>
            <span class="pill pill-moderate">${isAr ? "تقدير اقتصادي افتراضي — ليس وفراً ميدانياً محققاً" : "User-entered economic estimate — not verified field savings"}</span>
          </div>
          <p class="muted" style="margin-top:6px;">${isAr
        ? "أدخل معامل طاقة مضخة البئر وتعرفة الكهرباء المحلية لتقدير فرق الضخ السنوي بين الجدول الحالي والبديل النمذجي الآمن للملوحة (للفحص الاسترشادي فقط)."
        : "Enter your local well-pump specific energy and electricity tariff to screen modeled annual pumping differences between baseline irrigation and the salt-safe candidate."
      }</p>
          <div class="form-grid" style="margin-top:10px;">
            <div class="field">
              <label for="inp-pump-kwh">${isAr ? "طاقة الضخ لكل متر مكعب (kWh / m³)" : "Pump specific energy (kWh / m³)"}</label>
              <input id="inp-pump-kwh" type="number" min="0.05" max="5.0" step="0.05" value="${esc(kwhPerM3)}" />
            </div>
            <div class="field">
              <label for="inp-elec-aed">${isAr ? "تعرفة الكهرباء (درهم / kWh)" : "Electricity tariff (AED / kWh)"}</label>
              <input id="inp-elec-aed" type="number" min="0.01" max="3.0" step="0.01" value="${esc(aedPerKwh)}" />
            </div>
          </div>
          ${annualSavedM3 != null
        ? `<div class="form-grid" style="margin-top:12px;">
                 <div class="mini-metric">
                   <span>${isAr ? "فرق المياه النمذجي السنوي (365×اليوم)" : "Modeled Annual Water Delta (365×day)"}</span>
                   <strong class="ltr-num">${annualSavedM3 >= 0 ? "−" : "+"}${fmtNum(Math.abs(annualSavedM3), 1)} m³/yr</strong>
                 </div>
                 <div class="mini-metric">
                   <span>${isAr ? "فرق طاقة الضخ التقديري" : "Estimated Pumping Energy Delta"}</span>
                   <strong class="ltr-num">${annualDeltaKwh >= 0 ? "−" : "+"}${fmtNum(Math.abs(annualDeltaKwh), 0)} kWh/yr</strong>
                 </div>
                 <div class="mini-metric">
                   <span>${isAr ? "الأثر المالي السنوي التقديري" : "Estimated Annual Electricity Delta"}</span>
                   <strong class="ltr-num">${annualDeltaAed >= 0 ? "−" : "+"}${fmtNum(Math.abs(annualDeltaAed), 0)} AED/yr</strong>
                 </div>
               </div>
               <p class="muted" id="pumping-basis-note" style="margin-top:8px;font-size:0.81rem;">${isAr
        ? "توضيح الحساب: هذه الحاسبة تضرب فرق اليوم الواحد النشط حالياً في 365 بافتراض ثبات طقس اليوم طوال العام (فحص سريع)، ولذلك تختلف عن محاكاة 2025 التاريخية ذات 365 يوماً من الطقس الموسمي المتغير في صفحة المحاكاة."
        : "Calculation basis: This estimator multiplies today's active single-day modeled delta by 365 assuming constant daily weather (365×day pumping screen). It is distinct from the 365-day seasonal historical weather simulation on the Simulation page."
      }</p>`
        : `<p class="muted" style="margin-top:10px;">${isAr
          ? "لا يُعرض تقدير وفر الضخ حالياً لأن تخفيض المياه محتجز بسبب مخاطر الملوحة أو نقص بيانات التربة/الصرف."
          : "Pumping reduction estimate is withheld because no salt-safe water reduction candidate is currently feasible under active guardrails."
        }</p>`
      }
        </div>

        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
            <h3 class="section-title" style="margin:0;">📱 ${esc(tr("pwa_guide_title"))}</h3>
            ${isStandaloneMode() ? `<span class="pill pill-live">✓ ${esc(tr("pwa_installed_badge"))}</span>` : ""}
          </div>
          <div class="form-grid" style="margin-top:10px;">
            <div class="mini-metric">
              <span>${isAr ? "أندرويد (Google Chrome)" : "Android (Google Chrome)"}</span>
              <p class="muted" style="margin-top:6px;">${isAr
        ? "1) افتح التطبيق عبر Chrome. 2) اضغط قائمة (⋮) ثم «تثبيت التطبيق / الإضافة إلى الشاشة الرئيسية». 3) أكّد التثبيت لفتحه بملء الشاشة."
        : "1) Open OasisGuard AI in Chrome over HTTPS. 2) Tap Menu (⋮) → Install app / Add to Home screen. 3) Confirm Install for standalone full-screen mode."
      }</p>
            </div>
            <div class="mini-metric">
              <span>${isAr ? "آيفون / آيباد (iOS Safari)" : "iPhone / iPad (iOS Safari)"}</span>
              <p class="muted" style="margin-top:6px;">${isAr
        ? "1) افتح التطبيق عبر Safari. 2) اضغط زر المشاركة (↑) أسفل الشاشة. 3) اختر «الإضافة إلى الشاشة الرئيسية» ثم «إضافة»."
        : "1) Open OasisGuard AI in Safari over HTTPS. 2) Tap Share (↑) at the bottom. 3) Tap Add to Home Screen → Add."
      }</p>
            </div>
          </div>
          ${state.deferredInstallPrompt
        ? `<div style="margin-top:12px;"><button type="button" class="btn btn-primary" id="btn-reports-install-pwa">📲 ${esc(tr("install_pwa_btn"))}</button></div>`
        : ""
      }
          <p class="muted" style="margin-top:10px;">${isAr
        ? "ملاحظة العمل دون إنترنت: يتم تخزين واجهة التطبيق والأيقونات فقط مؤقتاً؛ لا تُخزن أي مفاتيح API أو بيانات سرية، وتتطلب الحسابات المباشرة اتصالاً بالخادم."
        : "Offline note: only the static app shell and icons are cached locally; no API keys or credentials are ever cached, and live calculations require server connectivity."
      }</p>
        </div>
      </div>
    `;

    const repInstBtn = document.getElementById("btn-reports-install-pwa");
    if (repInstBtn && state.deferredInstallPrompt) {
      repInstBtn.onclick = async () => {
        state.deferredInstallPrompt.prompt();
        await state.deferredInstallPrompt.userChoice;
        state.deferredInstallPrompt = null;
        renderActiveView();
      };
    }

    const copyBtn = document.getElementById("btn-copy-field-summary");
    if (copyBtn) {
      copyBtn.onclick = async () => {
        const summaryText = buildPlainTextFieldSummary(isAr);
        const note = document.getElementById("report-hash-note");
        try {
          if (navigator.clipboard && navigator.clipboard.writeText) {
            await navigator.clipboard.writeText(summaryText);
          }
          if (note) {
            note.textContent = isAr
              ? "✓ تم نسخ ملخص المزرعة النصي (جاهز للمشاركة عبر واتساب أو SMS)."
              : "✓ Field summary copied to clipboard (ready to paste into WhatsApp or SMS).";
          }
        } catch (_) {
          if (note) note.textContent = summaryText;
        }
      };
    }

    const bindCostInput = (id, key) => {
      const el = document.getElementById(id);
      if (!el) return;
      el.onchange = () => {
        const v = Number(el.value);
        if (Number.isFinite(v) && v > 0) {
          state[key] = v;
          renderReports(root);
        }
      };
    };
    bindCostInput("inp-pump-kwh", "pumpKwhPerM3");
    bindCostInput("inp-elec-aed", "elecTariffAedPerKwh");

    root.querySelectorAll("[data-dl]").forEach((btn) => {
      btn.onclick = async () => {
        const [style, fmt] = btn.getAttribute("data-dl").split(":");
        setLoading(true);
        setError(null);
        try {
          const resp = await apiFetch("/reports/export", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              analysis: getEffectiveAnalysisPayload(),
              farm_profile: {
                name: activeFarmName(),
                origin: getEffectiveOrigin(),
              },
              weather_meta: state.weatherMeta,
              lang: state.lang,
              fmt,
              style,
              telemetry_stale: Boolean(state.vfsStaleAnalysis),
              telemetry_stale_note: state.vfsStaleAnalysis
                ? state.lang === "ar"
                  ? "آخر تحليل صالح — بيانات استشعار قديمة: بيانات الاستشعار المحاكاة حالياً غير صالحة أو قديمة أو غير متصلة؛ التوصيات السابقة ليست حالية."
                  : "Last valid analysis — outdated telemetry: simulated telemetry is currently invalid, stale, or disconnected; previous recommendations are NOT current."
                : null,
            }),
          });
          const hash = resp.headers.get("X-OasisGuard-Input-Hash") || "";
          const blob = await resp.blob();
          const url = URL.createObjectURL(blob);
          const a = document.createElement("a");
          a.href = url;
          a.download = `oasisguard_${style}_${state.lang}.${fmt}`;
          a.click();
          URL.revokeObjectURL(url);
          const note = document.getElementById("report-hash-note");
          if (note && hash) note.textContent = `SHA-256 input hash: ${hash.slice(0, 24)}…`;
        } catch (err) {
          setError(err.message);
        } finally {
          setLoading(false);
        }
      };
    });
  }

  /* ===================== VIEW 6: ADVANCED ANALYTICS (Scientific Engine + B + C) ===================== */
  function buildFrontierSvg(opt, isAr = false) {
    const frontier = opt.frontier || [];
    if (!frontier.length) {
      return `<p class="muted">${
        isAr
          ? "منحنى المقايضة غير متاح دون ملوحة مياه الري (ECw) واحتياج صافٍ موجب."
          : "Frontier unavailable without irrigation-water ECw and positive net demand."
      }</p>`;
    }
    const W = 680, H = 260, padL = 52, padR = 20, padT = 20, padB = 38;
    const xs = frontier.map((p) => p.daily_liters);
    const ys = frontier.map((p) => p.modeled_ece_ss || 0);
    const minX = Math.min(...xs) * 0.95;
    const maxX = Math.max(...xs) * 1.03;
    const maxY = Math.max(...ys, 8.0) * 1.12;
    const sx = (v) => padL + ((v - minX) / Math.max(1, maxX - minX)) * (W - padL - padR);
    const sy = (v) => H - padB - (Math.min(v, maxY) / maxY) * (H - padT - padB);

    const pts = frontier.map((p) => `${sx(p.daily_liters).toFixed(1)},${sy(p.modeled_ece_ss || 0).toFixed(1)}`).join(" ");
    const y4 = sy(4.0).toFixed(1);
    const y68 = sy(6.8).toFixed(1);

    return `
      <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${isAr ? "منحنى مقايضة المياه والملوحة" : "Water-Salinity Trade-Off Frontier"}">
        <rect x="${padL}" y="${y4}" width="${W - padL - padR}" height="${H - padB - Number(y4)}" fill="#DCFCE7" opacity="0.45"/>
        <rect x="${padL}" y="${y68}" width="${W - padL - padR}" height="${Number(y4) - Number(y68)}" fill="#FEF3C7" opacity="0.45"/>
        <rect x="${padL}" y="${padT}" width="${W - padL - padR}" height="${Number(y68) - padT}" fill="#FEE2E2" opacity="0.3"/>
        <line x1="${padL}" y1="${y4}" x2="${W - padR}" y2="${y4}" stroke="#15803D" stroke-dasharray="5,4" stroke-width="1.4"/>
        <line x1="${padL}" y1="${y68}" x2="${W - padR}" y2="${y68}" stroke="#B91C1C" stroke-dasharray="3,3" stroke-width="1.4"/>
        <polyline fill="none" stroke="#12372A" stroke-width="2.8" points="${pts}"/>
        ${frontier
        .map(
          (p) =>
            `<circle cx="${sx(p.daily_liters).toFixed(1)}" cy="${sy(p.modeled_ece_ss || 0).toFixed(1)}" r="4" fill="${p.feasible ? "#16A34A" : "#94A3B8"}"/>`
        )
        .join("")}
        <text x="${padL + 6}" y="${Number(y4) - 4}" font-size="11" fill="#166534" font-weight="700">ECe_t = 4.0 dS/m</text>
        <text x="${padL + 6}" y="${Number(y68) - 4}" font-size="11" fill="#991B1B" font-weight="700">ECe_90 = 6.8 dS/m</text>
        <text x="${W / 2}" y="${H - 8}" text-anchor="middle" font-size="11" fill="#334155">${isAr ? "مياه الري المطبقة (لتر/يوم)" : "Applied irrigation water (L/day)"}</text>
        <text x="14" y="${H / 2}" transform="rotate(-90 14 ${H / 2})" text-anchor="middle" font-size="11" fill="#334155">${isAr ? "ملوحة التربة النموذجية ECe_ss (dS/m)" : "Modeled ECe_ss (dS/m)"}</text>
      </svg>`;
  }

  function renderAnalytics(root) {
    const res = state.analysis;
    if (!res) {
      const stageKey = `loading_stage_${state.loadingStage || "connecting"}`;
      root.innerHTML = `<div class="card"><p class="muted">${esc(tr(stageKey))}</p></div>`;
      return;
    }
    const isAr = state.lang === "ar";
    const opt = res.v04_optimization || {};
    const comps = opt.comparisons || [];
    const baseA = opt.baseline_assessment || {};
    const refL = opt.reference_leaching;
    const ypRows = opt.yield_potential_comparisons || [];
    const mc = opt.monte_carlo_uncertainty || {};
    const mi = opt.measurement_intelligence || {};
    const fc = state.forecastStatus || { model_trained: false, predictions_served: false };
    const iot = state.iotContract || { connected: false, readings_stored: false, note: "" };

    root.innerHTML = `
      <div class="section-stack">
        ${renderVfsStaleBanner(isAr)}
        <div class="card">
          <h2 class="section-title">📈 ${esc(tr("analytics_frontier"))}</h2>
          <div class="chart-box">${buildFrontierSvg(opt, isAr)}</div>
          <div class="table-wrap" style="margin-top:14px;">
            <table class="og-table">
              <thead><tr><th>${isAr ? "الاستراتيجية" : "Strategy"}</th><th>${isAr ? "لتر/يوم" : "L/day"}</th><th>LF</th><th>ECe_ss (dS/m)</th><th>${isAr ? "المخاطر" : "Risk"}</th><th>${isAr ? "مراجعة" : "Review"}</th></tr></thead>
              <tbody>
                <tr>
                  <td><strong>${isAr ? "S0 (المرجع الحالي)" : "S0 (Baseline)"}</strong></td>
                  <td class="ltr-num">${fmtNum(baseA.daily_liters, 1)}</td>
                  <td class="ltr-num">${baseA.risk?.lf != null ? fmtNum(baseA.risk.lf * 100, 1) + "%" : "—"}</td>
                  <td class="ltr-num">${baseA.risk?.ece_projected_ds_m != null ? fmtNum(baseA.risk.ece_projected_ds_m, 2) : "—"}</td>
                  <td><span class="pill pill-${esc(baseA.risk?.level || "insufficient_evidence")}">${esc(tr("risk_" + (baseA.risk?.level || "insufficient_evidence")))}</span></td>
                  <td>${baseA.risk?.expert_review_required ? "⚠️" : "✓"}</td>
                </tr>
                ${comps
        .map(
          (c) => `<tr>
                      <td><strong>${esc(c.candidate_id)}</strong></td>
                      <td class="ltr-num">${fmtNum(c.daily_liters_candidate, 1)}</td>
                      <td class="ltr-num">${c.risk?.lf != null ? fmtNum(c.risk.lf * 100, 1) + "%" : "—"}</td>
                      <td class="ltr-num">${c.risk?.ece_projected_ds_m != null ? fmtNum(c.risk.ece_projected_ds_m, 2) : "—"}</td>
                      <td><span class="pill pill-${esc(c.risk?.level || "insufficient_evidence")}">${esc(tr("risk_" + (c.risk?.level || "insufficient_evidence")))}</span></td>
                      <td>${c.risk?.expert_review_required ? "⚠️" : "✓"}</td>
                    </tr>`
        )
        .join("")}
              </tbody>
            </table>
          </div>
        </div>

        ${refL
        ? `<div class="card">
                <h2 class="section-title">⚖️ ${esc(tr("analytics_ref"))}</h2>
                <div class="table-wrap"><table class="og-table">
                  <thead><tr><th>${isAr ? "المعادلة" : "Formula"}</th><th>LR</th><th>${isAr ? "ملوحة التربة النموذجية ECe_ss (dS/m)" : "Modeled ECe_ss (dS/m)"}</th></tr></thead>
                  <tbody>
                    <tr><td>${isAr ? "غسل FAO-29 التقليدي:" : "Conventional FAO-29:"} <code dir="ltr">${esc(refL.conventional_fao29?.formula)}</code></td><td class="ltr-num">${refL.conventional_fao29?.lr != null ? fmtNum(refL.conventional_fao29.lr * 100, 2) + "%" : (isAr ? "غير ممكن" : "Infeasible")}</td><td class="ltr-num">${refL.conventional_fao29?.modeled_ece_ss_ds_m != null ? fmtNum(refL.conventional_fao29.modeled_ece_ss_ds_m, 2) : "—"}</td></tr>
                    <tr><td>${isAr ? "التنقيط عالي التردد FAO-29:" : "High-Frequency Drip FAO-29:"} <code dir="ltr">${esc(refL.high_frequency_fao29?.formula)}</code></td><td class="ltr-num">${refL.high_frequency_fao29?.lr != null ? fmtNum(refL.high_frequency_fao29.lr * 100, 2) + "%" : (isAr ? "غير ممكن" : "Infeasible")}</td><td class="ltr-num">${refL.high_frequency_fao29?.modeled_ece_ss_ds_m != null ? fmtNum(refL.high_frequency_fao29.modeled_ece_ss_ds_m, 2) : "—"}</td></tr>
                  </tbody></table></div>
                <p class="muted" style="margin-top:10px;">${esc(
                  isAr
                    ? "قيد التنقيط الموضعي: تطبيق نموذج الامتصاص المنتظم (40-30-20-10 في FAO-29) على التنقيط عالي التردد هو تقريب فحص متحفظ؛ إذ تدفع النقاطات الأملاح نحو محيط البصلة الرطبة ويتطلب ذلك تحققاً زراعياً ميدانياً."
                    : refL.localized_drip_limitation
                )}</p>
              </div>`
        : ""
      }

        <div class="card">
          <h2 class="section-title">🌱 ${esc(tr("analytics_mh"))}</h2>
          <div class="table-wrap">
            <table class="og-table">
              <thead><tr><th>${isAr ? "الهدف ECe (dS/m)" : "Target ECe (dS/m)"}</th><th>${isAr ? "الإنتاجية النسبية النظرية (%)" : "Theoretical Rel. Yield (%)"}</th><th>LF</th><th>${isAr ? "لتر/يوم" : "L/day"}</th><th>${isAr ? "الحوكمة" : "Governance"}</th></tr></thead>
              <tbody>
                ${ypRows
        .map(
          (y) => `<tr>
                      <td class="ltr-num">${fmtNum(y.target_ece_ds_m, 1)}</td>
                      <td class="ltr-num">${y.fao29_table4_yield_pct}% (${y.maas_hoffman_relative_yield_pct}%)</td>
                      <td class="ltr-num">${y.lf_required != null ? fmtNum(y.lf_required * 100, 1) + "%" : "—"}</td>
                      <td class="ltr-num">${y.daily_liters != null ? fmtNum(y.daily_liters, 1) : "—"}</td>
                      <td>${
                        y.is_default_target
                          ? (isAr ? "هدف افتراضي متحفظ" : "Conservative default target")
                          : (isAr ? "استكشافي للمراجعة فقط (غير تنفيذي أبداً)" : "Exploratory (review-only, never actionable)")
                      }</td>
                    </tr>`
        )
        .join("")}
              </tbody>
            </table>
          </div>
        </div>

        <div class="card">
          <h2 class="section-title">🎲 ${esc(tr("analytics_mc"))}</h2>
          <div class="form-grid" style="margin-bottom:12px;">
            <div class="field">
              <label for="an-mc-sat">${isAr ? "الحد الأدنى للاستيفاء المفترض (%)" : "Minimum assumed satisfaction (%)"}: <strong class="ltr-num">${state.mcTargetPct}%</strong></label>
              <input id="an-mc-sat" type="range" min="60" max="98" step="1" value="${state.mcTargetPct}" />
            </div>
            <div class="field">
              <label for="an-mc-n">${isAr ? "عدد عينات مونت كارلو (seed=42)" : "Monte Carlo samples (seed=42)"}</label>
              <select id="an-mc-n">
                <option value="500" ${state.mcSamples === 500 ? "selected" : ""}>500</option>
                <option value="1000" ${state.mcSamples === 1000 ? "selected" : ""}>1000</option>
                <option value="2000" ${state.mcSamples === 2000 ? "selected" : ""}>2000</option>
              </select>
            </div>
          </div>
          ${mc.available
        ? `<p style="font-weight:700;color:var(--forest);margin:0 0 8px;">
                  ${mc.min_water_robust_alternative
          ? isAr
            ? `${mc.min_water_robust_alternative.option_id}: <span class="ltr-num">${fmtNum(mc.min_water_robust_alternative.daily_liters, 0)} L/day</span> · استيفاء مفترض <span class="ltr-num">${fmtNum(mc.min_water_robust_alternative.constraint_satisfaction_fraction * 100, 1)}%</span> · وسيط ECe p50 <span class="ltr-num">${fmtNum(mc.min_water_robust_alternative.ece_ss_p50_ds_m, 2)} dS/m [p05–p95: ${fmtNum(mc.min_water_robust_alternative.ece_ss_p05_ds_m, 2)}–${fmtNum(mc.min_water_robust_alternative.ece_ss_p95_ds_m, 2)}]</span>`
            : `${mc.min_water_robust_alternative.option_id}: ${fmtNum(mc.min_water_robust_alternative.daily_liters, 0)} L/day · Assumed satisfaction ${fmtNum(mc.min_water_robust_alternative.constraint_satisfaction_fraction * 100, 1)}% · ECe p50 ${fmtNum(mc.min_water_robust_alternative.ece_ss_p50_ds_m, 2)} dS/m [p05–p95: ${fmtNum(mc.min_water_robust_alternative.ece_ss_p05_ds_m, 2)}–${fmtNum(mc.min_water_robust_alternative.ece_ss_p95_ds_m, 2)}]`
          : isAr
            ? "لم يستوفِ أي بديل ثابت قيود المتانة ضمن نطاقات عدم اليقين المفترضة."
            : "No fixed candidate met the configured assumed-model satisfaction target."
        }
                </p>
                <p class="muted">${esc(
                  isAr
                    ? "تنبيه عدم اليقين: نسب الاستيفاء في مونت كارلو ناتجة عن توزيعات افتراضية غير معايرة ميدانياً، وليست احتمالات تجريبية معتمدة ولا تلغي متطلب مراجعة المهندس الزراعي."
                    : mc.probability_disclaimer
                )}</p>`
        : `<p class="muted">${esc(isAr ? "تحليل مونت كارلو غير متاح للمدخلات الحالية." : (mc.reason || "Monte Carlo unavailable for current inputs."))}</p>`
      }
        </div>

        <div class="card">
          <h2 class="section-title">🧭 ${esc(tr("analytics_mi"))}</h2>
          ${(mi.parameter_sensitivity_ranking || []).length
        ? `<div class="table-wrap"><table class="og-table">
                  <thead><tr><th>#</th><th>${isAr ? "المعامل" : "Parameter"}</th><th>${isAr ? "درجة الحساسية" : "Sensitivity Score"}</th><th>${isAr ? "تخفيض الحجم القوي (لتر/يوم)" : "Robust Vol. Reduction (L/d)"}</th><th>${isAr ? "تحسن الاستيفاء (%)" : "Satisfaction Gain (%)"}</th><th>${isAr ? "تضييق نطاق ECe (dS/m)" : "ECe Narrowing (dS/m)"}</th></tr></thead>
                  <tbody>${mi.parameter_sensitivity_ranking
          .map(
            (r) => `<tr>
                        <td class="ltr-num"><strong>${r.rank}</strong></td>
                        <td>${esc(isAr ? r.label_ar : r.label_en)}</td>
                        <td class="ltr-num">${fmtNum(r.decision_sensitivity_score, 2)}</td>
                        <td class="ltr-num">${fmtNum(r.robust_volume_reduction_l, 1)}</td>
                        <td class="ltr-num">${fmtNum(r.satisfaction_gain_pct, 2)}%</td>
                        <td class="ltr-num">${fmtNum(r.ece_band_width_reduction_ds_m, 3)}</td>
                      </tr>`
          )
          .join("")}</tbody></table></div>`
        : `<p class="muted">${esc(mi.top_priority_measurement ? (isAr ? mi.top_priority_measurement.plain_ar : mi.top_priority_measurement.plain_en) : "")}</p>`
      }
          <p class="muted" style="margin-top:8px;">${esc(
            isAr
              ? "ملاحظة منهجية: يرتب هذا التحليل أولويات القياس الميداني حسب حساسية القرار في النموذج، ولا يمثل قيمة معلومات اقتصادية رسمية (EVPI)."
              : (mi.methodology_disclaimer || "")
          )}</p>
        </div>

        <div class="card">
          <h2 class="section-title">🔌 ${esc(tr("analytics_iot"))}</h2>
          <div class="metrics-4">
            <div class="mini-metric"><span>${isAr ? "تنبؤات تعلّم الآلة المفعّلة" : "ML predictions served"}</span><strong>${isAr ? (fc.predictions_served ? "نعم" : "لا") : String(Boolean(fc.predictions_served))}</strong></div>
            <div class="mini-metric"><span>${isAr ? "اتصال IoT فعلي مباشر" : "Live IoT connected"}</span><strong>${isAr ? (iot.connected ? "متصل" : "غير متصل") : String(Boolean(iot.connected))}</strong></div>
            <div class="mini-metric"><span>${isAr ? "العتاد المستهدف" : "Hardware target"}</span><strong>${isAr ? "ESP32-S3 (مستقبلي)" : "ESP32-S3 (Future)"}</strong></div>
            <div class="mini-metric"><span>${isAr ? "الصمامات التلقائية" : "Autonomous valves"}</span><strong>${isAr ? "معطّلة (إرشادي فقط)" : "Disabled (Advisory)"}</strong></div>
          </div>
          <p class="muted" style="margin-top:10px;">${esc(
            isAr
              ? "لا يوجد وسيط MQTT أو حساسات حقلية فعلية متصلة حالياً؛ تبقى قراءات الموصلية الظاهرية منفصلة عن فحص التربة المخبري ECe. الوثيقة المرجعية:"
              : `${iot.note} · Future architecture:`
          )} <code>docs/iot_hardware_architecture.md</code></p>
        </div>
      </div>
    `;

    const satSlider = document.getElementById("an-mc-sat");
    const nSel = document.getElementById("an-mc-n");
    if (satSlider) {
      satSlider.onchange = () => {
        state.mcTargetPct = Number(satSlider.value);
        refreshAnalysis();
      };
    }
    if (nSel) {
      nSel.onchange = () => {
        state.mcSamples = Number(nSel.value);
        refreshAnalysis();
      };
    }
  }

  function renderActiveView() {
    const root = document.getElementById("view-root");
    if (!root) return;
    if (state.page === "home") renderHome(root);
    else if (state.page === "my_farm") renderMyFarm(root);
    else if (state.page === "simulation") renderSimulation(root);
    else if (state.page === "assistant") renderAssistant(root);
    else if (state.page === "reports") renderReports(root);
    else renderAnalytics(root);
  }

  async function loadFarms() {
    const res = await apiJson("/farms");
    state.farms = res.farms || [];
    populateSourceSelector();
  }

  async function bootstrap() {
    // Honor PWA home-screen shortcut query param (?page=my_farm|simulation|assistant)
    const initPage = new URLSearchParams(window.location.search).get("page");
    if (initPage && ["home", "my_farm", "simulation", "assistant", "reports", "analytics"].includes(initPage)) {
      state.page = initPage;
    }

    applyLanguage();
    updateNetworkBanner();

    window.addEventListener("offline", () => {
      state.isOffline = true;
      updateNetworkBanner();
      if (state.page === "assistant") renderActiveView();
    });
    window.addEventListener("online", async () => {
      state.isOffline = false;
      updateNetworkBanner();
      setError(null);
      if (state.page === "assistant") renderActiveView();
      if (state.meta && state.meta.public_demo_mode) {
        await ensureDemoSession();
      }
      refreshAnalysis();
    });

    // Preload device speech voices & listen for async voice catalog population
    if ("speechSynthesis" in window) {
      refreshSpeechVoices();
      if (window.speechSynthesis.addEventListener) {
        window.speechSynthesis.addEventListener("voiceschanged", refreshSpeechVoices);
      } else {
        window.speechSynthesis.onvoiceschanged = refreshSpeechVoices;
      }
    }

    // Wire navigation
    document.querySelectorAll("[data-page]").forEach((btn) => {
      btn.addEventListener("click", () => {
        stopSpeaking();
        navigateTo(btn.getAttribute("data-page"));
      });
    });

    // Wire language buttons
    document.querySelectorAll("[data-lang-btn]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const nextLang = btn.getAttribute("data-lang-btn") === "ar" ? "ar" : "en";
        if (nextLang === state.lang) return;
        if (state.page === "my_farm") captureUnsavedFarmDraft();
        stopSpeaking();
        state.lang = nextLang;
        state.chatMessages = [];
        state.vfState = null; // Clear previous-language server payload so mixed-language UI never appears
        applyLanguage();
        updateNetworkBanner();
        renderActiveView(); // Immediately translate active view on the same frame
        // Only refetch localized vfState on Simulation (preserving authoritative activeSnapshot);
        // only call refreshAnalysis() if no analysis exists yet.
        if (!state.analysis) {
          refreshAnalysis();
        } else if (state.page === "simulation") {
          refreshVirtualFarmLocalization();
        }
      });
    });

    // Wire global source selector
    const srcSel = document.getElementById("global-source-select");
    if (srcSel) {
      srcSel.addEventListener("change", () => selectSource(srcSel.value));
    }

    // Wire retry button
    const retryBtn = document.getElementById("btn-retry-api");
    if (retryBtn) retryBtn.onclick = () => refreshAnalysis();

    // PWA Service Worker & install prompt
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js", { updateViaCache: "none" }).catch(() => { });
    }
    window.addEventListener("beforeinstallprompt", (ev) => {
      ev.preventDefault();
      state.deferredInstallPrompt = ev;
      const ib = document.getElementById("btn-install-pwa");
      if (ib) {
        ib.hidden = false;
        ib.onclick = async () => {
          state.deferredInstallPrompt.prompt();
          await state.deferredInstallPrompt.userChoice;
          ib.hidden = true;
        };
      }
    });

    // Connect to live FastAPI endpoints
    const dot = document.getElementById("api-status-dot");
    setLoading(true, "connecting");
    try {
      const wakeOpts = { timeoutMs: 45000 };
      const [health, meta, cpStatus, ttsStatus, fcStatus, iotContract] = await Promise.all([
        apiJson("/health", wakeOpts),
        apiJson("/meta", wakeOpts),
        apiJson("/copilot/status", wakeOpts),
        apiJson("/tts/status", wakeOpts).catch(() => null),
        apiJson("/forecast/status", wakeOpts),
        apiJson("/iot/contract", wakeOpts),
      ]);
      state.meta = meta;
      state.copilotStatus = cpStatus;
      state.ttsStatus = ttsStatus;
      try {
        const savedVoice = localStorage.getItem("og_tts_voice");
        if (!savedVoice && ttsStatus && ttsStatus.default_voice && ["Charon", "Aoede", "Sulafat"].includes(ttsStatus.default_voice)) {
          state.selectedVoice = ttsStatus.default_voice;
        }
      } catch (_) { }
      state.forecastStatus = fcStatus;
      state.iotContract = iotContract;
      // P0 #2: Establish server-signed HttpOnly public-demo session cookie + CSRF token in parallel with initial read-only analysis
      const sessionAndFarms = (async () => {
        if (meta && meta.public_demo_mode) {
          await ensureDemoSession();
        }
        await loadFarms();
      })();
      state.apiConnectedVersion = health.version;
      state.apiOffline = false;
      updateApiStatusDot();
      const fMeta = document.getElementById("footer-meta");
      if (fMeta) fMeta.textContent = `FastAPI v${health.version} · SQLite`;
      await Promise.all([refreshAnalysis(), sessionAndFarms]);
    } catch (err) {
      state.apiConnectedVersion = null;
      state.apiOffline = true;
      updateApiStatusDot();
      setLoading(false);
      setError(`${tr("api_offline")}: ${err.message}`);
    }
  }

  document.addEventListener("DOMContentLoaded", bootstrap);
})();
