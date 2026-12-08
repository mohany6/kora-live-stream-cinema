# خطة النمو الشاملة: مدرج 360 (Modaraj 360) — Google Discover، فهرسة جوجل، عائد الديسكتوب، تغطية الأهداف، وإنعاش فيسبوك

> **تاريخ التوثيق:** 2026-12-08  
> **الهوية الجديدة المعتمدة:** **مدرج 360 — Modaraj 360** (`https://modaraj360.blogspot.com`)  
> **صفحة فيسبوك المستهدفة:** `https://www.facebook.com/profile.php?id=61596939361440`

---

## 1. ملخص التدقيق بالأرقام (Baseline Audit — 2026-12-03 → 2026-12-07)

### أ. أرباح وظهورات Adsterra
| المؤشر | Desktop | Mobile | Tablet | الإجمالي |
| :--- | :---: | :---: | :---: | :---: |
| **Impressions** | 934 | 1,411 | 3 | 2,343 |
| **Clicks** | **0** | **58** | 0 | **58** |
| **CTR** | **0%** | **4.111%** | 0% | **2.475%** |
| **CPM** | **$0.003** | **$0.075** | $0.108 | **$0.047** |
| **Revenue** | **$0.00** | **$0.11** | $0.00 | **$0.11** |

- **الأعلى عائداً حسب الدولة (CPM):** الإمارات (`$0.877` / CTR `40%`), السعودية (`$0.276`), المغرب (`$0.130`), العراق (`$0.121`), مقارنةً بمصر (`$0.029`, 1,735 ظهور).

### ب. أداء Google Search Console (`kora-live-to.blogspot.com`)
- **الصفحات المفهرسة:** **1 صفحة فقط** (الرئيسية) مقابل **10 صفحات غير مفهرسة**.
- **النقرات (3 أشهر):** `2` نقرة / `5` ظهورات / متوسط ترتيب `1.4`.
- **السبب الجذري المكتشف في الكود:**
  1. الصفحة الرئيسية للمدونة احتوت على **0 روابط داخلية** لمقالات بلوجر؛ كل البطاقات كانت تتجه خارجياً لـ `kora-stream-cinema.pages.dev` (الموسوم بـ `noindex, nofollow`).
  2. نشر مقالين مكررين لكل مباراة (`-live-ID.html` ثم `-highlights-ID.html`) يشتت الزحف ويجعل المقالات يتيمة.
  3. وجود اسم `kora-live / يلا شوت` يظهر تحذير Google AI Overview ضد نطاقات البث غير الرسمية، ما يمنع دخول **Google Discover**.

### ج. أداء صفحة فيسبوك (آخر 28 يوماً)
- **المشاهدات:** `7,270` مشاهدة (`98.1%` من غير المتابعين، `1.9%` متابعون).
- **أفضل صيغة:** **الصور (`Photos +867%`)** مقارنة بباقي الصيغ.
- **المشكلة:** انخفاض الوصول اليومي إلى `4–6` مشاهدات عند نشر مباريات منخفضة الجماهيرية (*أبها ضد الخلود، فينيسيا ضد ساسولو*) بنفس القالب المكرر.

---

## 2. تحليل اختيار الاسم الجديد لدخول Google Discover

| الاسم المقترح | النطاق الفرعي (`.blogspot.com`) | أرشيف Wayback | تعارض جوجل / البث المقرصن | التقييم |
| :--- | :--- | :---: | :--- | :---: |
| **مدرج 360 — Modaraj 360** ⭐ | `modaraj360.blogspot.com` | **0 (نظيف)** | **صفر تعارض** | **9.5 / 10 (المعتمد)** |
| **تكتيك 90** | `tactic90news.blogspot.com` | 0 | صفر تعارض (طابع تحليلي أكثر) | 8.8 / 10 |
| **ستاد 90** | `stad90news.blogspot.com` | 0 | تعارض مع `stadium90.com` | 7.0 / 10 |
| **ملاعب 360** | `malaeb-360.blogspot.com` | 0 | تعارض تجاري (سيهات + تطبيق ملاعب) | 4.5 / 10 |
| **الماتش 360** | `almatch360.blogspot.com` | — | تعارض مع مواقع بث (`360sport.video`) | 3.0 / 10 |

---

## 3. المرجعيات التقنية والمصادر الأولية (Primary Sources)

1. **Google Search Central — Google Discover & `max-image-preview:large`:**
   - Google Discover يتطلب فهرسة طبيعية، صور رئيسية بعرض لا يقل عن `1200px`، ووسم `<meta name="robots" content="max-image-preview:large"/>`، وتجنب عناوين الإثارة المضللة أو هوية مواقع البث المخالفة لحقوق النشر (تم استيفاء الوسم والصورة، واستبدال الهوية إلى **مدرج 360**).
   - استخدام بنية `LiveBlogPosting` مع `liveBlogUpdate` للأحداث والأهداف يعزز ظهور المقال في التحديثات الفورية وأخبار الرياضة.
   - المصدر: [Google Search Central — Get on Discover](https://developers.google.com/search/docs/appearance/google-discover) و [LiveBlogPosting Structured Data](https://developers.google.com/search/docs/appearance/structured-data/live-blog).
2. **Google Search Central — الفهرسة والروابط الداخلية في Blogger:**
   - إزالة حالة "Orphan Pages" عبر ربط المقالات من الصفحة الرئيسية في قالب بلوجر (`<a expr:href='data:post.url'>`)، وتوحيد مقال المباراة الواحدة بدلاً من مقالين متنافسين، وتقديم `sitemap.xml` و`atom.xml?redirect=false`.
   - المصدر: [Google Search Central — Crawl Budget & Internal Links](https://developers.google.com/search/docs/crawling-indexing/links-crawlable).
3. **Adsterra Publishers Best Practices — حل `Desktop 0 Clicks`:**
   - إخفاء الـ `<iframe>` عبر CSS (`display: none`) يؤدي لعد ظهورات مستحيلة النقر تخفض الـ CTR والـ CPM. يجب تحميل الإعلان المطابق للشاشة فقط عبر JS/`useMediaQuery`، وفصل مفاتيح Desktop (`728x90`) عن Mobile (`320x50`) وعدم وضع كود `SocialBar` (`/14/`) في حاوية بانر.
   - المصدر: [Adsterra Blog — Social Bar & Responsive Placements](https://adsterra.com/blog/).
4. **Meta / Facebook Organic Reach للصحافة الرياضية:**
   - إبقاء الروابط الخارجية خارج نص المنشور (في أول تعليق فقط)، وتفضيل الصور الجرافيكية عالية التباين (بوستر الهدف اللحظي) + أسئلة نقاش جدلية لرفع سرعة التعليقات في أول 30–60 دقيقة، وحصر النشر الآلي في القمم ونجوم العرب (المصريين والخليجيين) لحماية تقييم الصفحة.

---

## 4. خطوات التنفيذ البرمجي المعتمدة في هذا المستودع

1. **نظام الألوان 60:30:10 (Stadium Editorial):**
   - **60%:** `#070B14` (خلفية استوديو داكنة عميقة) / `#F4F6FA` للوضع الفاتح.
   - **30%:** `#111A2E` / `#162238` (بطاقات المباريات والتشكيلات وحاوية المشغّل).
   - **10%:** `#10B981` (زمردي للأزرار النشطة والأهداف) + `#F59E0B` (ذهبي للمميز والقمم وVIP) + `#EF4444` (أحمر حصرياً لشارة مباشر الآن والبطاقات الحمراء).
2. **إصلاح إعلانات الديسكتوب (`AdsterraCinemaAds.jsx` & `build_modern_blogger_theme.py` & `index.html`):**
   - تحميل وحدة إعلانية واحدة فقط حسب الشاشة عبر `useMediaQuery` في React.
   - تصحيح مفاتيح بانر المقال في بلوجر (`6703ea03ffb309455182c593d4e6ea81` للديسكتوب و`1cdf29d3af257663a92ffa6b5207a68a` للموبايل على مسار `/22/`).
   - تحميل Popunder بعد 3 ثوانٍ من فتح الصفحة (بحد أقصى مرة كل 15 دقيقة) حتى لا يضيع بسبب نقرات المستخدم داخل `<iframe>` المشغّل.
3. **إصلاح فهرسة بلوجر وتغطية الأهداف (`build_modern_blogger_theme.py`, `article_generator.py`, `auto_blogger_publisher.py`):**
   - إضافة قسم **"أحدث تغطيات وأهداف المباريات"** بالصفحة الرئيسية لبلوجر بروابط داخلية حقيقية (`<a expr:href='data:post.url'>`).
   - إضافة صندوق **أهداف ولقطات المباراة** في المقال وفي واجهة المباراة (`goals-summary-strip`).
   - إضافة `LiveBlogPosting` Schema مع `liveBlogUpdate` للأهداف.
   - تحديث نفس منشور المباراة (`PATCH` على `post_id` المسجل) عند تحولها لما بعد المباراة بدلاً من نشر مقال مكرر.
4. **ترقية صفحة فيسبوك (`auto_facebook_publisher.py`, `facebook_poster.py`, `facebook_caption.py`):**
   - فلتر `is_high_engagement_fb_match` لنشر القمم والدوريات الكبرى وأندية الخليج والأهلي والزمالك فقط.
   - بوستر **هدف لحظي (`build_goal_alert_poster_html`)** + تعليق نقاشي بدون روابط في النص.

---

## 5. قائمة الخطوات اليدوية السريعة (تنفّذها أنت بعد النشر)

1. **تغيير عنوان بلوجر:** من لوحة Blogger $\leftarrow$ **الإعدادات (Settings)** $\leftarrow$ **عنوان المدونة (Blog address)** $\leftarrow$ غيّره إلى `modaraj360.blogspot.com`، ثم غيّر **اسم المدونة (Title)** إلى `مدرج 360 | مركز المباريات والأهداف المباشرة`.
2. **تحديث اسم صفحة فيسبوك:** من إعدادات الصفحة `61596939361440` غيّر الاسم إلى **مدرج 360 - Modaraj 360** وضع رابط `https://modaraj360.blogspot.com` في قسم حول/الموقع.
3. **ربط Google Search Console:** أضف خاصية URL Prefix جديدة لـ `https://modaraj360.blogspot.com/` في GSC وأرسل خريطتي `sitemap.xml` و`atom.xml?redirect=false`، ثم حدّث متغير `BLOGGER_SITE_URL=https://modaraj360.blogspot.com` في GitHub Secrets إذا أردت، مع العلم أن الكود مضبوط افتراضياً عليه الآن.
