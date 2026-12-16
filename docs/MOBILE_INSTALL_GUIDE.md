# OasisGuard AI v0.8.0 — Mobile Installation Guide (Android & iOS)

> **Testing Honesty Disclosure**: Automated Playwright checks in `TEST_REPORT.md` verify installability metadata, Service Worker behavior, standalone CSS, safe areas, offline banners, and mobile viewports under **automated mobile browser emulation** (`physical_device_tested = false`). Physical Android Chrome and iPhone iOS Safari installation must be verified directly on physical hardware over HTTPS (using the staging service in `render.staging.yaml`).

---

## English — Installing OasisGuard AI on Your Phone

### Android (Google Chrome)
1. Open the OasisGuard AI HTTPS URL in **Google Chrome**.
2. Wait 2–3 seconds for the app shell to finish loading.
3. Tap the **Install App** button inside OasisGuard AI (if shown), **or** tap the Chrome menu (**⋮**) in the top-right corner.
4. Select **Install app** (or **Add to Home screen**) and confirm **Install**.
5. Launch **OasisGuard AI** from your home screen — it opens in full-screen standalone mode without the browser address bar.

### iPhone / iPad (iOS Safari)
1. Open the OasisGuard AI HTTPS URL in **Safari** (iOS requires Safari for home-screen web apps).
2. Tap the **Share** button (**↑** icon at the bottom of Safari).
3. Scroll down and tap **Add to Home Screen**.
4. Confirm the name **OasisGuard AI** and tap **Add** in the top-right corner.
5. Open **OasisGuard AI** from your home screen — it launches with the OasisGuard splash screen and safe-area layout.

### Voice & Offline Behavior on Mobile
- **Offline mode**: When cellular or Wi-Fi drops, OasisGuard AI shows a clear **Offline Mode** banner distinguishing the cached interface and last loaded screening snapshot from live weather and server calculations. No API keys or credentials are ever cached.
- **Voice input & spoken summary**: Tap **Listen** for spoken summaries and the microphone icon for voice questions. If your browser blocks microphone access or does not support Web Speech, OasisGuard AI automatically switches to a clear text-input fallback without errors.

---

## العربية — تثبيت تطبيق OasisGuard AI على هاتفك

### هواتف أندرويد (Google Chrome)
1. افتح رابط **OasisGuard AI** عبر متصفح **Google Chrome** (بروتوكول HTTPS).
2. انتظر ثانيتين حتى يكتمل تحميل واجهة التطبيق.
3. اضغط زر **تثبيت التطبيق** داخل OasisGuard AI إن ظهر، أو اضغط قائمة المتصفح (**⋮**) في الزاوية العلوية.
4. اختر **تثبيت التطبيق (Install app)** أو **الإضافة إلى الشاشة الرئيسية** ثم أكّد التثبيت.
5. افتح **OasisGuard AI** من الشاشة الرئيسية؛ سيعمل بوضع التطبيق المستقل (Standalone) بملء الشاشة.

### هواتف آيفون / آيباد (iOS Safari)
1. افتح رابط **OasisGuard AI** باستخدام متصفح **Safari** (يتطلب نظام iOS استخدام Safari للتثبيت على الشاشة الرئيسية).
2. اضغط زر **المشاركة (Share ↑)** أسفل الشاشة.
3. مرّر للأسفل واختر **الإضافة إلى الشاشة الرئيسية (Add to Home Screen)**.
4. تأكد من الاسم **OasisGuard AI** ثم اضغط **إضافة (Add)**.
5. افتح **OasisGuard AI** من الشاشة الرئيسية؛ سيعمل مع شاشة البداية (Splash Screen) وتوافق كامل مع حواف الشاشة الآمنة واللغة العربية (RTL).

### العمل دون إنترنت والصوت على الهاتف
- **وضع عدم الاتصال (Offline)**: عند انقطاع الإنترنت يظهر شريط تنبيه واضح يميّز بين الواجهة المخزنة مؤقتاً وآخر نتيجة فحص محفوظة وبين البيانات الحية وحسابات الخادم. لا يتم تخزين أي مفاتيح API أو بيانات سرية إطلاقاً.
- **الإدخال الصوتي والقراءة الصوتية**: عند رفض إذن الميكروفون أو عدم دعمه في المتصفح، يعرض التطبيق رسالة واضحة ويتيح الكتابة النصية مباشرة دون أي تعطل.
