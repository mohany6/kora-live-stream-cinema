# Design Spec: Modaraj 360 Editorial Blogger System, Full SEO Reset & Zero-Ads Indexing Mode

**Date:** 2026-12-15  
**Target Domain:** `https://modaraj360.blogspot.com/`  
**Repository:** `kora-live-stream-cinema` (`mohany6/kora-live-stream-cinema`)  
**Scope:** Blogger theme (`blogger_theme/kora_pro_blogger_theme.xml`), Blogger post generators, SEO auditing, and Blogger post cleanup/publishing workflows.  
**Strictly Out of Scope:** `frontend/` (`kora-stream-cinema.pages.dev` ads and `noindex` DMCA protection remain 100% untouched).

---

## 1. Problem Statement
`modaraj360.blogspot.com` showed `0` indexed pages and `0` clicks/impressions in GSC/Bing with:
- 1 `Redirect error` on `/` (standard Blogger mobile `?m=1` 302 transition on initial crawl; `/` itself is already indexed in Google Search).
- 79 `Discovered - currently not indexed` posts caused by:
  1. **User-agent cloaking** (`isSearchCrawler()` hiding Adsterra popunders, SocialBar, banners, and anti-adblock modal from Googlebot while serving them to humans).
  2. **Deceptive "fake stream" Adsterra Smartlinks** (`budgetezy.org`, `asiafilm.org`) visible to crawlers alongside an empty `ads.txt` and injected AdSense tag.
  3. **91/98 orphaned posts** with no homepage pagination, no `<nav>`, no `<footer>`, and `Disallow: /search` in `robots.txt`.
  4. **Scaled publishing bursts** (up to 16 posts/day, numeric/auto slugs, stale-year LLM outputs like "2024" in 2026).
  5. **On-page SEO defects**: duplicate `<h1>` on single posts, missing `<meta name="description">` on posts, `/favicon.ico` fallback in `og:image`/schema, and 19 homepage match cards linking directly out to `noindex` `kora-stream-cinema.pages.dev`.

---

## 2. Architecture & Design (Approach 1)

### 2.1 Unified Editorial Post Layout (`src/live_score/domain/blogger_post_layout.py`)
- Single Arabic RTL **Stadium Editorial** component system using `.m360-*` CSS classes and CSS custom properties (adapts natively to Dark and Light mode).
- Components: `render_breadcrumb`, `render_editorial_hero` (Match Scoreboard or 16:9 Discover `1200x675` hero image with `fetchpriority="high"`), `render_aeo_answer_box`, `render_ad_slot` (gated by `ads_enabled=False`), `render_editorial_section`, `render_faq_accordion`, `render_related_articles_box`, `build_article_json_ld`, `wrap_editorial_post`.
- JSON-LD `@graph` uses actively supported 2026 schemas (`NewsArticle`, optional `SportsEvent`, `BreadcrumbList`) and drops retired `FAQPage` rich-result schema while keeping visible `<details>` FAQ HTML for readers and GEO.

### 2.2 Master Ad Kill Switch & Full Theme SEO (`scripts/build_modern_blogger_theme.py`)
- `BLOGGER_ADS_ENABLED` (default `False`): renders zero ad scripts, zero ad iframes, zero external ad-network URLs, and keeps 5 reserved CLS-safe containers (`header-leaderboard`, `home-infeed`, `post-top`, `post-mid`, `post-bottom`) hidden (`display:none`).
- Permanently removes `isSearchCrawler()` cloaking, `capitalhospitals.org` popunder, `czernik.org` SocialBar, `koraAntiAdblockModal`, and `budgetezy.org`/`asiafilm.org` Smartlinks.
- Fixes single `<h1>` (`<h1>` on homepage brand only; `<span>` on inner pages so `<h1 class="post-title">` is sole `<h1>`), dynamic per-post `<meta name="description">`, `og:type="article"`, `og:image`, semantic `<nav>`, `<footer>` trust links (`/p/360.html`, `/p/blog-page.html`, `/p/blog-page_08.html`, `/sitemap.xml`), and real `blog-pager` pagination.

### 2.3 Refactored Generators & Option A Publishing Cadence
- Refactor `article_generator.py`, `matchday_hub_generator.py`, `standings_publisher.py`, and `auto_news_publisher.py` to use `blogger_post_layout.py`.
- Cap daily new posts to **3–5/day** (`MAX_DAILY_MATCHES=2`, `MAX_DAILY_NEWS=2`, 1 Daily Hub PATCHed in-place, evergreen Standings PATCHed in-place).
- Add current-year sanity guard in `news_rewriter.py` and Bing `SubmitUrlbatch` support in `indexnow_ping.py`.

### 2.4 Safe Old-Post Cleanup & Measurement Gate
- `scripts/cleanup_old_blogger_posts.py` + `.github/workflows/cleanup_blogger_posts.yml` (`workflow_dispatch`, `dry-run` default, preserves evergreen League Standings posts).
- Upgraded `scripts/run_librecrawl_audit.py` + `pytest` + Google Lighthouse CLI (`SEO = 100`, `Accessibility >= 95`, `Best Practices >= 95`, `Performance >= 90`) on both homepage and post renders.
