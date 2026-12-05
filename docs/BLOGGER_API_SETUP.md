# ترقية نشر بلوجر عبر Blogger API v3 (OAuth2 + روابط SEO نظيفة)

بدلاً من الاعتماد على **Mail-to-Blogger SMTP** (الذي يحوّل العناوين العربية إلى `blog-post_XX.html` ولا يعيد رابط المقال وقد يتوقف بسبب حدود الإيميل)، تم تجهيز المنصة للعمل رسمياً عبر **Blogger REST API v3** بالميزات التالية:
1. **روابط دائمة إنجليزية نظيفة (Two-Step SEO Permalink):** يتم إنشاء المقال أولاً برابط إنجليزي دلالي (مثل `chelsea-vs-liverpool-live-401879213.html`) ثم يتم تحديث العنوان مباشرة (`PATCH`) ليظهر بالعربية مع الحفاظ على الرابط الدائم نظيفاً.
2. **استلام `post_id` والرابط الحقيقي فوراً** وتخزينه في `data/published_articles.json`، مع إعادة جدولة تلقائية لأي مقالات إيميل قديمة لم تظهر في الـ RSS/Sitemap العام للمدونة.
3. **لا تدعم Blogger API v3 حسابات Service Account** للمدونات الشخصية، لذلك يُستخدم حساب **OAuth 2.0 Desktop App** لمرة واحدة فقط للحصول على `Refresh Token` دائم.

---

## خطوات التفعيل لمرة واحدة (3 دقائق)

1. افتح [Google Cloud Console](https://console.cloud.google.com/) بنفس حساب Google المالك لمدونة بلوجر.
2. أنشئ مشروعاً (أو اختر مشروعك الحالي) ثم فعّل **Blogger API v3** من قائمة **APIs & Services -> Library**.
3. من **APIs & Services -> OAuth consent screen**:
   - اختر **External**.
   - أضف إيميلك تحت **Test users** (مهم جداً طالما التطبيق في وضع Testing لتفادي خطأ `Access blocked`).
   - أضف الصلاحية: `https://www.googleapis.com/auth/blogger`.
4. من **APIs & Services -> Credentials**:
   - اضغط **Create Credentials -> OAuth client ID**.
   - اختر **Application type: Desktop app**.
   - نزّل ملف JSON (أو انسخ `Client ID` و`Client Secret`).
5. نفّذ الأمر التالي داخل مجلد المشروع (سيفتح المتصفح لتسجيل الدخول ويرفع الأسرار تلقائياً لـ GitHub Secrets):

```powershell
.venv\Scripts\python.exe scripts\setup_blogger_oauth.py --client-secrets-file path\to\client_secret.json --write-env --push-gh-secrets
```

6. (اختياري) لمنع الرجوع لإيميل بلوجر مستقبلاً في حال أي خطأ بالـ API، أضف المتغير/السر:
   `BLOGGER_DISABLE_EMAIL_FALLBACK=true`
