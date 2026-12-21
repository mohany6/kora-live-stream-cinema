# Design Spec: Daily Evergreen Matches/Stats & Verified News Hubs (`modaraj360.blogspot.com`)

**Date:** 2026-12-21  
**Status:** Approved (Option 1)  
**Target Site:** `https://modaraj360.blogspot.com/` → Funnel to `https://kora-stream-cinema.pages.dev/` (`noindex, nofollow, noarchive`)

---

## 1. Intent & Why
Break `modaraj360.blogspot.com` out of its **7 impressions / 0 clicks** plateau in Google Search Console and **Dec 8 Bing indexing hold** (`Discovered but not crawled`), grow recurring Arabic organic search traffic, and convert visitors cleanly to `kora-stream-cinema.pages.dev` where player ads generate revenue.

## 2. Goals, Non-Goals & Anti-Goals
- **Goals:**
  - Maintain **2 permanent living Blogger Posts** updated in-place every morning at `04:00 UTC` (`06:00` Cairo / `07:00` Makkah) via Blogger REST API v3 `PATCH`:
    1. **Matches, League Standings & All Stats Hub** (`today-matches-standings-stats-live`): today's fixtures (Cairo/Makkah/Maghreb times, channels, status), live league standings tables (`EspnSoccerClient.fetch_standings`), top scorers (`EspnSoccerClient.fetch_top_scorers`), strongest attack/defense leaders, valid `@graph` JSON-LD (`CollectionPage`, `ItemList`, `SportsEvent`, `BreadcrumbList`), and `rel="nofollow noopener"` funnel CTAs to `kora-stream-cinema.pages.dev`.
    2. **Verified Football News Hub** (`today-football-news-verified-live`): strictly newest (≤24h) items from verified Tier-1 sources (`BBC Sport`, `ESPN`, `Sky Sports`, `FIFA`), source attribution links (`rel="nofollow noopener"`), internal link to the Matches Hub, valid `@graph` JSON-LD (`CollectionPage`, `ItemList`, `NewsArticle`, `BreadcrumbList`), and Stream Cinema funnel CTAs.
  - Refresh daily SEO metadata (`data/daily_seo_pack.json`): Arabic `<title>`, meta descriptions, visible entity-rich copy, ≤10 Blogger labels per post, and Facebook hashtags.
  - Fix duplicate Open Graph tags in `blogger_theme/kora_pro_blogger_theme.xml` (`scripts/build_modern_blogger_theme.py`).
  - Push all 6 core URLs (`/`, both living hubs, and `/p/360.html`, `/p/blog-page.html`, `/p/blog-page_08.html`) to Bing via `SubmitUrlbatch` API every morning and provide `scripts/verify_search_indexing.py` + `docs/bing_unblock_ticket.md`.
- **Non-Goals:** Do not re-enable `sync_and_publish.yml`, `daily_news_and_tables.yml`, or `kora-live-github-cron`; do not place ads on Blogger; do not purchase a custom domain; do not use Google's Indexing API for non-job/non-livestream pages.
- **Anti-Goals:** Zero crawler cloaking (`isSearchCrawler()`), zero duplicate URLs (strict in-place `PATCH`), zero unverified or stale (>24h) news, zero `<meta name="keywords">` stuffing, zero piracy/trademark keywords.

## 3. Approaches Considered
1. **Option 1 (Chosen):** 2 living evergreen Blogger Posts updated in-place daily (Matches+Tables+Stats + Verified News) + theme OG fix + Bing `SubmitUrlbatch` + GSC verification + Bing Support ticket.
2. **Option 2 (Rejected):** Static Blogger `/p/` Pages — does not auto-ping WebSub or populate `sitemap.xml`.
3. **Option 3 (Deferred):** Adding 1–2 standalone daily match posts — can be added later once impressions/clicks recover.

## 4. Architecture & File Map
- `src/live_score/domain/news_aggregator.py` — Tier-1 verified feeds (`ESPN`, `BBC Sport`, `Sky Sports`, `FIFA`) + `VERIFIED_TIER1_SOURCES`.
- `src/live_score/domain/daily_seo_keywords.py` — generates `data/daily_seo_pack.json` (titles, descriptions, keywords, ≤10 labels, social hashtags).
- `src/live_score/domain/evergreen_hubs_generator.py` — HTML + `@graph` JSON-LD generators + `filter_verified_fresh_news()`.
- `scripts/publish_daily_evergreen_hubs.py` — morning runner with persistent `data/evergreen_hubs.json`, Blogger API v3 `PATCH`, and Bing `SubmitUrlbatch`.
- `scripts/verify_search_indexing.py` — live sitemap/OG/robots verifier + optional GSC URL Inspection check.
- `scripts/build_modern_blogger_theme.py` → `blogger_theme/kora_pro_blogger_theme.xml` — duplicate OG tag fix.
- `.github/workflows/daily_evergreen_seo_hubs.yml` — morning cron (`0 4 * * *`) + manual `workflow_dispatch`.
- `tests/test_daily_evergreen_hubs.py` — automated unit/integration tests.
