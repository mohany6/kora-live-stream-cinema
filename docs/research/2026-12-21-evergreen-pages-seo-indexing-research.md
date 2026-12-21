# Research Report: Evergreen Daily Hubs, SEO Recovery & Bing/GSC Unblocking

**Date:** 2026-12-21  
**Property:** `https://modaraj360.blogspot.com/` (funnel target: `https://kora-stream-cinema.pages.dev/`)  
**Observed Baseline:** Google Search Console stuck at **7 impressions / 0 clicks**; Bing Webmaster Tools stuck at **"Discovered but not crawled"** (since **2026-12-08**) even after clicking *Request indexing*.

---

## 1. Live Technical Audit Findings (2026-12-21)

1. **Empty `sitemap.xml` (0 Published Posts):**
   - `GET https://modaraj360.blogspot.com/sitemap.xml` returned HTTP `200` with an empty `<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"></urlset>`.
   - `GET https://modaraj360.blogspot.com/feeds/posts/summary?alt=json&max-results=5` confirmed `openSearch$totalResults = 0`.
   - `GET https://modaraj360.blogspot.com/sitemap-pages.xml` listed only 3 static pages (`/p/360.html`, `/p/blog-page.html`, `/p/blog-page_08.html`), all last modified **2026-12-08**.
   - **Impact:** With zero blog posts in `sitemap.xml`, Google has nothing fresh to rank and Bing has zero reason to re-crawl after Dec 8.

2. **Duplicate Open Graph Tags & Empty `og:description` in `<head>`:**
   - Live HTML on `https://modaraj360.blogspot.com/` emits `<meta property='og:title'>`, `<meta property='og:url'>`, and `<meta property='og:description'>` **twice** because manual tags in `scripts/build_modern_blogger_theme.py` (lines 2501, 2504, 2509, 2512, 2513) collide with Blogger's native `<b:include data='blog' name='all-head-content'/>` (which outputs an empty `og:description` when the blog description isn't populated, plus duplicate `og:title` and `og:url`).
   - **Fix:** Remove the duplicate hardcoded `property='og:title'`, `property='og:url'`, and `property='og:description'` tags from the theme template while keeping `<meta name='description'/>`, `<meta property='og:type'/>`, `<meta property='og:image'/>`, and `<meta name='twitter:card'/>`.

3. **Live Tier-1 Verified RSS Feed Verification (2026-12-21):**
   - `https://feeds.bbci.co.uk/sport/football/rss.xml` → **HTTP 200 OK** (57,810 bytes) — included.
   - `https://www.espn.com/espn/rss/soccer/news` → **HTTP 200 OK** (12,063 bytes) — included.
   - `https://www.skysports.com/rss/12040` → **HTTP 200 OK** (15,433 bytes) — included.
   - `https://www.fifa.com/rss-feeds/news` → **HTTP 200 OK** (4,547 bytes) — included.
   - `https://www.theguardian.com/football/rss` → **HTTP 403 Forbidden** — excluded.

4. **Prior Cloaking / Ad Script History:**
   - As documented in `docs/research/2026-12-15-blogger-indexing-seo-audit-research.md`, the pre-Dec-15 theme executed `isSearchCrawler()` to hide third-party ad scripts from crawlers. Combined with an empty post sitemap, this aligns tightly with the Dec 8 Bing trust hold.

---

## 2. Primary-Source Search Engine Policies & Community Findings

### Microsoft Bing Webmaster Tools
- **Why "Request indexing" fails on Dec 8 hold:** Across `r/SEO` and `r/TechSEO`, the message *"The inspected URL is known to Bing but has some issues which are preventing indexation"* indicates a holistic domain/quality hold (not a fetch error). Live URL tests often pass green while the indexation hold remains until the site demonstrates clean content/trust and is re-evaluated.
- **Actionable Recovery Path:**
  1. Populate real, high-value daily content in `sitemap.xml` (2 permanent evergreen hubs).
  2. Submit `sitemap.xml`, `sitemap-pages.xml`, and `atom.xml?redirect=false&start-index=1&max-results=500` inside Bing Webmaster Tools (*Sitemaps*).
  3. Push updated URLs programmatically via **Bing Webmaster `SubmitUrlbatch` API** (`https://ssl.bing.com/webmaster/api.svc/json/SubmitUrlbatch`, up to 500 URLs/batch; daily quota resets at midnight UTC). IndexNow cannot be verified on `.blogspot.com` because Blogger cannot serve a root `/<key>.txt` file.
  4. Open a **Bing Webmaster Support ticket** (`docs/bing_unblock_ticket.md`) requesting manual review of the Dec 8 hold.
- *Sources:* Microsoft Bing Webmaster API Docs (`learn.microsoft.com` / `bing.com/webmasters/url-submission-api`), Bing IndexNow docs (`blogs.bing.com`), Reddit `r/SEO` & `r/TechSEO` discussions.

### Google Search Central
- **`<meta name="keywords">` is ignored:** Google Search does not use the `meta keywords` tag for ranking or indexing. Real ranking signals are `<title>`, `<meta name="description">`, `H1`/`H2`, visible entity-rich copy, Blogger Labels, internal links, and valid structured data (`dateModified`).
- **Google Indexing API restriction:** Officially limited to `JobPosting` and livestream `BroadcastEvent` pages. GitHub scripts (`halimkun/gsc-auto-indexing`, `yuceltoluyag/google-indexing-tool`) that blast standard blog posts risk spam flags. Safe Google discovery uses clean `sitemap.xml`, Blogger's built-in **PubSubHubbub/WebSub** Atom ping (triggered automatically on Post creation/update), and strong internal links.
- **Scaled Content & Doorway Abuse:** Google penalizes mass-produced thin pages and doorway pages built only to bounce visitors elsewhere. Maintaining **2 substantive, daily-updated living hubs** (full match schedules, league standings tables, top scorers/stats, and verified Tier-1 news) provides standalone user value. Outbound CTAs to the ad-supported stream center (`kora-stream-cinema.pages.dev`) use `rel="nofollow noopener"` to preserve crawl equity and isolate the public SEO domain.
- **Evergreen Living URLs vs. High-Velocity Posts:** Consolidating authority on 2 permanent URLs compounds backlinks and internal link equity while refreshing `dateModified` for Query Deserves Freshness (QDF) — ideal for recovering a zero-post domain before considering optional standalone match posts.
- *Sources:* Google Search Central Spam Policies, Indexing API Docs, Sitemaps & Discover Docs (`developers.google.com/search/docs`).

### Blogger REST API v3
- `PATCH https://www.googleapis.com/blogger/v3/blogs/{blogId}/posts/{postId}` (`posts.patch`) updates `title`, `content`, and `labels` in-place while preserving the canonical URL and updating the `updated` RFC 3339 timestamp in `sitemap.xml` and Atom/WebSub feeds.
- Because Blogger API v3 does not expose theme `<head>` editing, dynamic daily SEO operates through the 2 permanent Posts (title, content, labels, JSON-LD `dateModified`) plus homepage rendering of those fresh Posts.
- *Source:* Blogger API v3 Posts Reference (`developers.google.com/blogger/docs/3.0/reference/posts`).

---

## 3. Arabic MENA Football Keyword & Hashtag Benchmarks

Combining `docs/research/2026-12-15-arabic-football-seo-keyword-benchmark.md` (Google Trends 90-day EG/SA/MA + 6-Engine Autocomplete + Wikipedia AR pageviews) with 2026 MENA publisher patterns (YallaKora, FilGoal, Kooora, Btolat):

| Hub / Surface | High-Volume DMCA-Safe Keywords | Social Hashtags (Facebook) |
| :--- | :--- | :--- |
| **Matches, Tables & Stats Hub** | `مباريات اليوم`, `مباريات اليوم مباشر`, `جدول مباريات اليوم`, `ماتشات النهاردة`, `نتائج مباريات اليوم`, `ترتيب الدوري`, `ترتيب الهدافين`, `القنوات الناقلة والمفتوحة`, `تشكيل`, `تشكيلة` | `#مباريات_اليوم`, `#جدول_المباريات`, `#ترتيب_الدوري`, `#ترتيب_الهدافين`, `#مدرج_360` + today's top clubs |
| **Verified News Hub** | `أخبار الكرة اليوم`, `آخر أخبار كرة القدم`, `أخبار الانتقالات والميركاتو`, `إصابات اللاعبين`, `تصريحات المدربين` | `#أخبار_الكرة`, `#الميركاتو`, `#كرة_القدم`, `#مدرج_360` + trending clubs/players |
| **Main Site (`/`)** | `مدرج 360`, `مباريات اليوم مباشر`, `نتائج المباريات لحظة بلحظة`, `ترتيب الدوريات`, `أخبار الكرة العالمية` | `#مدرج_360`, `#مباريات_اليوم`, `#نتائج_مباشرة` |

> **DMCA Guardrail:** Avoid piracy phrases (`بث مباشر مجاني`, `يلا شوت`, `كورة لايف`) and never place ad scripts on `modaraj360.blogspot.com`. Funnel human readers cleanly via high-contrast `rel="nofollow noopener"` CTAs to `https://kora-stream-cinema.pages.dev/`.
