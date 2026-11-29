# Deep Research Report: Tools & Architecture to Scale Content, Indexing, Facebook Growth & Website Traffic

**Date:** 2026-11-29  
**Targets Audited:**
- Repository: `https://github.com/mohany6/kora-live-stream-cinema`
- Website 1 (Blogger Hub): `https://kora-live-to.blogspot.com`
- Website 2 (Stream Cinema SPA): `https://kora-stream-cinema.pages.dev`
- Facebook Page: `https://www.facebook.com/profile.php?id=61596939361440` (Page ID `1392473260626895`)
- Monetization: Adsterra Publisher Dashboard

---

## 1. Executive Summary & Observed Baseline (Screenshots + Code Audit)

From your analytics screenshots (Nov 1–29, 2026) and codebase audit, the traffic funnel is currently leaking at **four exact choke points**:

1. **Google Search Console (`kora-live-to.blogspot.com`):** **0 clicks, 3 impressions** over 3 months; `atom.xml` & `sitemap.xml` were only submitted on Nov 27, 2026 (18 pages discovered), and Page Indexing is still processing. Meanwhile, `kora-stream-cinema.pages.dev` is invisible to search engines because `/` executes a client-side `window.location.replace("https://kora-live-to.blogspot.com")` (`frontend/src/App.jsx:60-68`) and `frontend/public/` lacks `robots.txt` and `sitemap.xml`.
2. **Blogger Stats (`kora-live-to.blogspot.com`):** Top referrers are `kora-stream-cinema.pages.dev` (39), `google.com` (6), `lm.facebook.com` (4), `l.facebook.com` (1), `www.facebook.com` (1), and **`Other` (120)**—because no links carry UTM parameters and Facebook's in-app WebView strips `Referer` headers.
3. **Facebook Creator Dashboard (`profile.php?id=61596939361440`):** **830 Views, 45 Engagement, 0 Follows** in the last 28 days. Code inspection uncovered two critical bugs:
   - **All 15 published Reels** in `data/published_facebook_reels.json` have `"comment_id": ""`—meaning **none of the Reels received their first comment link** (`scripts/auto_facebook_reels_publisher.py:181-192`).
   - **All Blogger articles** in `data/published_articles.json` were sent via `"method": "email"` (Mail-to-Blogger SMTP), which never saves `"url"`. As a result, `_resolve_blogger_link()` (`scripts/auto_facebook_publisher.py:141-147`) falls back to the homepage `https://kora-live-to.blogspot.com/` instead of deep-linking to the specific match article.
4. **Adsterra Stats (`beta.publishers.adsterra.com/stats`):** **176 total impressions, 22 clicks, 12.5% CTR, $0.171 CPM, $0.03 revenue** (Nov 25–28). Root `ads.txt` contains raw `<script>` HTML snippets rather than valid IAB `ads.txt` entries, and aggressive ad stacking above the fold on low-sample MENA mobile WebView traffic suppresses viewability and raises bounce rate.

---

## 2. Pillar 1: Search Indexing, Keyword Discovery & Technical SEO Tools

### 2.1 Indexing & Discovery APIs (Primary Source Rules)

| Tool / Protocol | Primary Source / Endpoint | Free Quota & Eligibility | Fit for Blogger (`blogspot.com`) vs. Cloudflare Pages (`pages.dev`) |
| :--- | :--- | :--- | :--- |
| **Google Search Console URL Inspection API** | `POST https://searchconsole.googleapis.com/v1/urlInspection/index:inspect` ([Google Search Console API Docs](https://developers.google.com/webmaster-tools/v1/urlInspection.index/inspect)) | **2,000 queries/day**, 600 QPM per property | Programmatically audit in CI which Blogger and `pages.dev` URLs are indexed, mobile-friendly, or blocked. |
| **Google Search Console Search Analytics API** | `POST https://www.googleapis.com/webmasters/v3/sites/{siteUrl}/searchAnalytics/query` ([Search Analytics Docs](https://developers.google.com/webmaster-tools/v1/searchanalytics/query)) | High free quota (~1,200 QPM) | Pull actual Arabic search queries, impressions, CTR, and average position into Python to optimize titles. |
| **Google Indexing API** | `POST https://indexing.googleapis.com/v3/urlNotifications:publish` ([Google Indexing API Docs](https://developers.google.com/search/apis/indexing-api/v3/quickstart)) | **200 requests/day** default; **strictly restricted** to `JobPosting` or **`BroadcastEvent` nested in `VideoObject`** | **Only** use on live match pages that legitimately embed a live broadcast (`BroadcastEvent` + `VideoObject`). Do **not** submit generic pre-match/post-match blog articles. |
| **Bing Webmaster Tools + URL Submission API** | `https://www.bing.com/webmasters` ([Bing Webmaster API](https://learn.microsoft.com/en-us/bingwebmaster/getting-access)) | Free (up to 10,000 URLs/day depending on site quota); includes **Keyword Research** & **IndexNow Insights** | Works on **both** `blogspot.com` (via `<meta name="msvalidate.01">` in theme XML) and `pages.dev` / custom domain. |
| **IndexNow API** | `POST https://api.indexnow.org/indexnow` ([IndexNow Official Docs](https://www.indexnow.org/documentation)) | Free, up to 10,000 URLs/request (Bing, Yandex, Naver, Seznam; **not** Google) | Requires `<key>.txt` at domain root. Cannot be hosted natively on `*.blogspot.com`, **but works on `kora-stream-cinema.pages.dev`** by placing `<key>.txt` in `frontend/public/` and calling `api.indexnow.org` from GitHub Actions. |
| **Cloudflare Crawler Hints** | Cloudflare Dashboard → Caching → Configuration ([Cloudflare Crawler Hints Docs](https://developers.cloudflare.com/cache/advanced-configuration/crawler-hints/)) | Free; auto-submits updates to IndexNow | Requires a custom domain proxied (orange-cloud) through Cloudflare DNS. |
| **Google Sitemap Ping** | `google.com/ping?sitemap=` | **DEPRECATED (returns 404)** ([Google Search Central Blog, June 2023](https://developers.google.com/search/blog/2023/06/sitemaps-lastmod-ping)) | **Do not use.** Rely on Search Console sitemaps, `robots.txt`, accurate `<lastmod>`, and Blogger's built-in **WebSub / PubSubHubbub** (`pubsubhubbub.appspot.com`). |
| **Unlighthouse** | `npx unlighthouse --site https://...` ([unlighthouse.dev](https://unlighthouse.dev/)) | Free & open-source (MIT) | Site-wide Lighthouse audits for Core Web Vitals, CLS caused by Adsterra banners, and SEO meta checks in CI. |
| **Screaming Frog SEO Spider** | [screamingfrog.co.uk/seo-spider](https://www.screamingfrog.co.uk/seo-spider/) | Free up to **500 URLs/crawl** | Audit Blogger canonicals, `?m=1` redirects, broken links, and duplicate headings (`<h2>` vs `<h1>`). |

### 2.2 Google Rich Results & Schema.org Updates (2023–2026)

1. **`FAQPage` Retired:** Google restricted `FAQPage` rich results in Aug 2023 and phased out `FAQPage` rich results/reporting entirely by May 2026 ([Google Search Central](https://developers.google.com/search/docs/appearance/structured-data/faqpage)). `blogger_theme/kora_pro_blogger_theme.xml:1314-1353` currently relies on `FAQPage`; keep FAQ HTML for user clarity/AI Overviews, not SERP rich-result expectations.
2. **`SportsEvent` + `NewsArticle` + `LiveBlogPosting` + `VideoObject`/`BroadcastEvent`:**
   - Pre-match/post-match articles (`src/live_score/domain/article_generator.py:213-264`) only emit `SportsEvent`. Adding `NewsArticle` (with `datePublished`, `dateModified`, `headline`, `image`) and `LiveBlogPosting` (`coverageStartTime`, `coverageEndTime`, `liveBlogUpdate`) improves freshness discovery ([Schema.org LiveBlogPosting](https://schema.org/LiveBlogPosting)).
   - Post-match highlight videos should emit `VideoObject` + `Clip` (`SeekToAction`) for goal key moments ([Google Video Structured Data](https://developers.google.com/search/docs/appearance/structured-data/video)).
   - Live stream pages should emit `VideoObject` + `BroadcastEvent` (`isLiveBroadcast: true`, `startDate`, `endDate`) to qualify for the Search `LIVE` badge and Google Indexing API.

### 2.3 Free Arabic Football Keyword & Trend Discovery Tools
- **Google Autocomplete JSON (`suggestqueries`):** `https://suggestqueries.google.com/complete/search?client=firefox&hl=ar&gl=eg&q=...` (add `&ds=yt` for YouTube sports search intent) — zero-cost discovery of Arabic long-tail patterns (`موعد مباراة`, `القنوات الناقلة`, `معلق مباراة`, `تشكيل`).
- **YouTube Data API v3 (`videos.list`):** `GET https://www.googleapis.com/youtube/v3/videos?part=snippet,statistics&chart=mostPopular&videoCategoryId=17&regionCode=EG&hl=ar` (query `EG`, `SA`, `MA`, `AE`, `DZ`) — **1 quota unit/call** out of **10,000 free units/day** ([YouTube Data API Quota](https://developers.google.com/youtube/v3/determine_quota_cost)).
- **Bing Webmaster Keyword Research:** Free search volume & keyword suggestions for Arabic queries once verified.
- **Avoid `pytrends`:** The unofficial `pytrends` Python library is archived/unmaintained and prone to 429 blocks.

---

## 3. Pillar 2: Facebook Page Growth, Comment-to-DM & Owned Channels

### 3.1 Meta Graph API v25.0 Tools Missing from Current Scripts

1. **Fix Reels First-Comment Silent Failure (`scripts/auto_facebook_reels_publisher.py:181-192`):**
   - `upload_phase=finish` often omits `post_id` or returns an unprefixed ID while the video finishes encoding asynchronously, causing `POST /{post_id}/comments` to fail silently and leaving `"comment_id": ""` in all 15 records of `data/published_facebook_reels.json`.
   - Fix pattern per [Meta Video Reels API](https://developers.facebook.com/docs/video-api/guides/reels-publishing): Poll `GET https://graph.facebook.com/v25.0/{video_id}?fields=status,post_id,permalink_url` until upload/processing status is `ready` (or resolve `{page_id}_{post_id}`) before posting the first comment, and log/retry non-200 comment responses.
2. **Pull Reels Retention & Plays via `/{video-id}/video_insights`:**
   - Query `GET https://graph.facebook.com/v25.0/{video_id}/video_insights?metric=fb_reels_play_count,fb_reels_total_plays,fb_reels_replays,post_video_retention_graph,fb_reels_avg_watch_time` ([Meta Video Insights Docs](https://developers.facebook.com/docs/graph-api/reference/video/video_insights/)).
   - Use `post_video_retention_graph` to measure exact 3-second drop-off and optimize the opening hook of `video_reels/src/MatchReel.tsx`.
3. **Comment-to-DM Automation (Private Replies via Messenger API for Pages):**
   - **Official Endpoint:** `POST https://graph.facebook.com/v25.0/{PAGE_ID}/messages` with `recipient: { "comment_id": "{COMMENT_ID}" }` ([Meta Private Replies Docs](https://developers.facebook.com/docs/messenger-platform/discovery/private-replies/)).
   - **Rules:** Triggered via `pages_feed` webhook; **strictly 1 private reply per `comment_id`** within **7 days** of the comment; opens a 24-hour Messenger window if the user replies; requires `pages_messaging` permission (App Review needed for public users outside app testers/admins).
   - **Growth Effect:** Prompting viewers to comment a trigger word (*"اكتب 'لايف' أو 'التشكيل' في تعليق ليصلك الرابط فوراً في الخاص"*) removes outbound links from captions/comments, multiplies comment velocity (the #1 organic feed signal alongside shares), and delivers clickable links straight to Messenger.

### 3.2 Owned Direct-Traffic Channels (Zero Algorithm Dependency)

| Channel / Tool | Primary Docs / Repo | Cost & Limits | Strategic Role |
| :--- | :--- | :--- | :--- |
| **Telegram Bot API + Channel** | [core.telegram.org/bots/api](https://core.telegram.org/bots/api) (`sendMessage`, `sendPhoto`, `sendVideo`) | **100% Free** (~30 msgs/sec globally, ~1 msg/sec/chat) | Zero-throttling Arabic match alerts, lineup cards, and Remotion MP4 clips linking straight to Blogger/Pages with UTM tags. |
| **Cloudflare Workers + Native Web Push (VAPID)** | [Web Push Protocol (RFC 8030)](https://datatracker.ietf.org/doc/html/rfc8030) / [Cloudflare Workers Free Plan](https://developers.cloudflare.com/workers/platform/pricing/) | **100% Free** (100k Workers requests/day, no subscriber cap) | Browser push alerts 15 mins before kickoff & at full-time (note: iOS Safari 16.4+ requires installing the site as a PWA). |
| **OneSignal / FCM** | [onesignal.com](https://onesignal.com/) / [firebase.google.com/docs/cloud-messaging](https://firebase.google.com/docs/cloud-messaging) | Free tiers (FCM unlimited; OneSignal free web push tier) | Turnkey push subscription prompt on Blogger & Cloudflare Pages if you don't want custom VAPID storage. |
| **PWA (`vite-plugin-pwa`)** | [vite-pwa-org.netlify.app](https://vite-pwa-org.netlify.app/) | Free, open-source | Adds `manifest.webmanifest` + Service Worker to `kora-stream-cinema.pages.dev` for Home Screen installs and iOS Web Push. |
| **n8n / Postiz / Mixpost** | [github.com/n8n-io/n8n](https://github.com/n8n-io/n8n), [github.com/gitroomhq/postiz-app](https://github.com/gitroomhq/postiz-app) | Self-hosted MIT/Apache/Sustainable Use | Visual workflow/webhook engine (especially useful to handle `pages_feed` Comment-to-DM webhooks without maintaining a dedicated webhook server). |
| **WhatsApp Channels Note** | [WhatsApp Business Cloud API](https://developers.facebook.com/docs/whatsapp/cloud-api) | **Not free for broadcasts** | Consumer WhatsApp Channels have **no public broadcast API**, and Business Cloud API bills per conversation. Use Telegram + Web Push instead. |

---

## 4. Pillar 3: Content Quality, AI Enrichment & Multi-Platform Short Video

### 4.1 Fixing Thin/Duplicate Content & Mixed-Language Titles
Observed in `src/live_score/domain/article_generator.py` and `data/published_articles.json`:
- **Boilerplate duplication:** `_build_tactical_review_html()` (`article_generator.py:571-688`) repeats identical paragraphs across every post-match article, and lines `926-929` / `1040-1043` append a keyword-stuffing block (`الكلمات الدلالية الرائجة: ... يلا شوت ...`).
- **Untranslated team names:** `published_articles.json` contains mixed titles like `مشاهدة مباراة Al Faisaly وAl Diriyah` and `Kairat Almaty وMjällby AIF`.
- **Recommended Free/Low-Cost Enrichment Stack:**
  1. **Gemini API Free Tier** ([ai.google.dev/gemini-api/docs/rate-limits](https://ai.google.dev/gemini-api/docs/rate-limits)) or **Groq Free Tier** ([console.groq.com/docs/rate-limits](https://console.groq.com/docs/rate-limits)) or **OpenRouter `:free` tier** ([openrouter.ai/docs](https://openrouter.ai/docs)): Generate unique, match-specific Arabic previews, H2H facts, tactical storylines, and clean Arabic club transliterations in JSON mode inside GitHub Actions.
  2. **`soccerdata` Python library** ([github.com/probberechts/soccerdata](https://github.com/probberechts/soccerdata)): Pull real xG, form, shot stats, and ratings from FBref/Understat/Sofascore/ClubElo to inject genuine data-driven insights into articles and Reels.
  3. **Wikidata SPARQL + Wikimedia Commons (`P18`)**: Reliable CC/public-domain fallback for player portraits alongside FotMob cutouts.

### 4.2 Reels Captions, TTS Fix & Cross-Platform Video Syndication
- **Critical TTS Bug (`src/live_score/domain/facebook_reel_script.py:108`):** `_sanitize_tts_text` runs `re.sub(r"[A-Za-z0-9_]+", " ", cleaned)`, which **deletes all digits (`0-9`)**—erasing match scores (`{h_score}`, `{a_score}`) from post-match voiceovers!
- **Word-by-Word Burned-In Arabic Captions:**
  - Use **`edge-tts` `WordBoundary` events (`edge_tts.SubMaker`)** (zero extra model download, already in `requirements.txt`) or **`faster-whisper`** (`word_timestamps=True`, `language="ar"`, [github.com/SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper)) paired with **`@remotion/captions`** (`createTikTokStyleCaptions`, [remotion.dev/docs/captions](https://www.remotion.dev/docs/captions/)) with `dir="rtl"` inside `video_reels/src/MatchReel.tsx`.
- **Syndicate the Same 9:16 MP4 Across 3 Video Networks (0 Extra Render Time):**
  1. **YouTube Shorts (`YouTube Data API v3` `videos.insert`):** 1,600 units/upload out of 10,000 free units/day ([YouTube API Docs](https://developers.google.com/youtube/v3/docs/videos/insert)).
  2. **Instagram Reels (`Instagram Graph API`):** `POST /{ig-id}/media` (`media_type=REELS`) → `media_publish`, 50–100 posts/24h ([IG Reels Publishing Docs](https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media)).
  3. **TikTok Content Posting API:** Up to ~15 Direct Posts/day/creator; requires app audit (2–6 weeks) ([TikTok Content Posting API](https://developers.tiktok.com/doc/content-posting-api-get-started)).

---

## 5. Pillar 4: Analytics, Attribution & Adsterra RPM Optimization

### 5.1 Free Analytics & Attribution Stack
| Tool | Cost & Limits | Integration Point | Purpose |
| :--- | :--- | :--- | :--- |
| **UTM Parameter Builder** | Free | `facebook_caption.py`, `facebook_reel_script.py`, `article_generator.py` | Tag every link (`?utm_source=facebook&utm_medium=comment&utm_campaign=match_{id}`) to eliminate the `"Other (120)"` blind spot. |
| **Google Analytics 4 (GA4)** | Free | Blogger Settings → *Google Analytics Measurement ID* + `frontend/index.html` | Track real acquisition by UTM source/medium even when Facebook WebView strips `Referer`. |
| **Microsoft Clarity** | Free forever (unlimited sessions) | `<head>` of `kora_pro_blogger_theme.xml` & `frontend/index.html` ([Clarity Docs](https://learn.microsoft.com/en-us/clarity/setup-and-installation/clarity-setup)) | Heatmaps, dead-click detection, and session replays filtered by UTM tags to see where Facebook WebView users drop off. |
| **Cloudflare Web Analytics / Umami** | Free (Cloudflare unlimited; Umami self-hosted/free cloud tier) | `frontend/index.html` + Blogger `<head>` | Lightweight cookieless traffic & Core Web Vitals tracking. |

### 5.2 Adsterra Revenue & UX Fixes
1. **Fix `ads.txt`:** Replace HTML `<script>` tags in root `ads.txt` with genuine IAB `ads.txt` lines from Adsterra's dashboard, and publish at `frontend/public/ads.txt` + Blogger Settings → *Monetization → Custom ads.txt* ([IAB ads.txt Spec](https://iabtechlab.com/ads-txt/)).
2. **Reduce Above-the-Fold Ad Clutter:** Placing a 728x90 banner + Smartlink button above the match info (`article_generator.py:900-912`) plus Popunder + Social Bar (`kora_pro_blogger_theme.xml:40-58`) pushes core match content down on mobile WebViews and triggers immediate bounces. Per [Adsterra Publisher Best Practices](https://adsterra.com/blog/best-ad-formats-for-publishers/):
   - Rely primarily on **Social Bar** (mobile-friendly, high CTR) + **Native Banner** (below the fold/after lineup) + capped **Popunder** (configured in Adsterra dashboard frequency cap, not only `localStorage`).
   - Route **Cloudflare Pages** & **Blogger** with clear separation: let Blogger index clean, fast match previews/summaries and direct high-intent users into the Stream Cinema player where session dwell time is highest.

---

## 6. Consolidated Concrete Gaps in `kora-live-stream-cinema`

| # | Severity | File / Location | Concrete Issue |
|---|---|---|---|
| 1 | **Critical** | `data/published_articles.json` + `scripts/auto_facebook_publisher.py:141-147` | Articles published via `method: "email"` omit `"url"`, so every Facebook post links to `kora-live-to.blogspot.com/` homepage instead of the match article. |
| 2 | **Critical** | `data/published_facebook_reels.json` + `scripts/auto_facebook_reels_publisher.py:181-192` | All 15 published Reels have `"comment_id": ""`; failed first-comment requests are silently ignored. |
| 3 | **High** | `src/live_score/domain/facebook_reel_script.py:108` | `_sanitize_tts_text` regex `[A-Za-z0-9_]+` strips match scores (`0-9`) and untranslated team names from spoken Edge-TTS audio. |
| 4 | **High** | `frontend/src/App.jsx:60-68` & `frontend/public/` | Root `/` JS-redirects to Blogger; `pages.dev` lacks `robots.txt`, `sitemap.xml`, `manifest.webmanifest`, `sw.js`, and per-match SSR/meta/JSON-LD. |
| 5 | **High** | `blogger_theme/kora_pro_blogger_theme.xml:927-1248, 1366` | Homepage match cards bypass Blogger posts straight to `pages.dev`; post titles use `<h2>` instead of `<h1>`; `FAQPage` schema is retired by Google. |
| 6 | **Medium** | `src/live_score/domain/article_generator.py:571-688, 926-929, 1040-1043` | Static repetitive post-match boilerplate, keyword-stuffing div, missing `NewsArticle`/`VideoObject`/`BroadcastEvent` schemas, and mixed Arabic/English titles. |
| 7 | **Medium** | Repo-wide | Zero UTM tagging (`utm_`), zero analytics (`GA4`, `Clarity`, `Cloudflare Analytics`, `Umami`), and zero owned push/Telegram distribution. |
| 8 | **Medium** | `ads.txt` | Root `ads.txt` contains HTML `<script>` snippets rather than IAB `ads.txt` lines and is missing from `frontend/public/ads.txt`. |
