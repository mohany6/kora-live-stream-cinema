# Research Report: Modaraj 360 Blogger Indexing Failure & Primary-Source SEO Audit

**Date:** 2026-12-15  
**Target Site:** `https://modaraj360.blogspot.com/`  
**Observed GSC/Bing State:** 0 clicks/impressions (3–6 days of data), 1 `Redirect error` (`/`), 79 `Discovered - currently not indexed`, while `/` is already indexed in Google Search.

---

## 1. Primary-Source Findings

1. **Blogger `?m=1` Mobile Redirect (`Redirect error` on `/`):**
   - Verified via HTTP probe with `Googlebot-Smartphone` UA: `https://modaraj360.blogspot.com/` returns `HTTP 302 -> https://modaraj360.blogspot.com/?m=1 -> HTTP 200` with `<link rel="canonical" href="https://modaraj360.blogspot.com/"/>`.
   - Per Google Search Central / Search Console Blogger guidance, this is standard Blogger mobile behavior and often logs a transient `Redirect error` on first crawl. Custom JS or Blogger redirects to strip `?m=1` must **not** be added because they cause infinite redirect loops.

2. **Cloaking & Deceptive Monetization (Google Search Spam Policies):**
   - *Source:* Google Search Central — Spam Policies (`developers.google.com/search/docs/essentials/spam-policies`).
   - *Finding:* Live `<head>` executed `isSearchCrawler()` to hide Adsterra SocialBar (`czernik.org`), 10-minute popunders (`capitalhospitals.org`), banners, and an anti-adblock modal from `Googlebot`/`Bingbot` while serving them to human visitors. Serving different content/scripts to crawlers vs. users is **cloaking**, risking algorithmic demotion or manual action.
   - *Finding:* Live pages also rendered 6–7 hardcoded `<a>` links to `budgetezy.org` / `asiafilm.org` labeled as live stream servers (`مشاهدة البث المباشر VIP`), visible to Googlebot, alongside an injected AdSense script (`ca-pub-8918717222581540`) and an empty `/ads.txt`.

3. **Blogger `robots.txt` `/search` Coupling & Orphan Pages:**
   - *Finding:* Blogger pagination (`Older Posts` via `/search?updated-max=...`) and label archives (`/search/label/...`) both live under `/search`. `Disallow: /search` in `robots.txt` blocked Googlebot from crawling labels and pagination, while the live homepage `Blog1` only linked 7 of 98 posts and had no `<nav>`, no `<footer>`, and zero links to `/p/360.html`, `/p/blog-page.html`, or `/p/blog-page_08.html`.
   - *Fix:* Use `Disallow: /search?` with `Allow: /search/label/`, plus direct homepage internal link hubs and footer links.

4. **Blogger REST API v3 `posts` Schema Constraints:**
   - *Source:* Blogger API v3 Reference (`developers.google.com/blogger/docs/3.0/reference/posts`).
   - *Finding:* `posts.insert` does not accept `slug`/`customPermalink` or `searchDescription`.
   - *Fix:* Retain the two-step ASCII-slug `POST` + Arabic-title `PATCH` workflow, and add a valid `<head>` meta description fallback using `data:view.description.escaped` and `data:view.title.escaped` (never `data:post.snippet` inside `<head>`).

5. **Google Structured Data & Discover Requirements (2026):**
   - *Source:* Google Search Central — Structured Data & Discover documentation.
   - *Finding:* `FAQPage` rich results were retired on **May 7, 2026**; `NewsArticle`, `SportsEvent`, `BreadcrumbList`, `WebSite`, and `Organization` remain supported.
   - *Finding:* Google Discover requires lead images **>= 1200px wide** (16:9, >= 300k px) with `max-image-preview:large`, `og:image`, and `NewsArticle.image` — never `/favicon.ico` or site logos.

6. **Crawl Budget Pruning, CLS Reservation, & Bing Submission:**
   - *Source:* Google Search Central Crawl Budget docs, `web.dev/articles/optimize-cls`, and Bing Webmaster URL Submission API docs.
   - *Finding:* Removing low-value/unindexed posts via clean 404/revert removes them from `sitemap.xml` and improves crawl efficiency. Reserving `min-height` on ad containers (and `display:none` when disabled) keeps CLS at `0.000`.
   - *Finding:* IndexNow cannot host a root `<key>.txt` on `.blogspot.com`, so **Bing Webmaster `SubmitUrlbatch` API** is the supported programmatic submission path for Blogger URLs.
