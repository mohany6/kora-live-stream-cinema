# Automated Football News, Matchday Hubs, Standings Tables & \$0 Dual-Channel SEO Research

**Date:** 2026-12-09  
**Target Platform:** Modaraj 360 (`modaraj360.blogspot.com` + `kora-stream-cinema.pages.dev` + Modaraj 360 Facebook Page)  
**Branch Base:** `origin/main` (`1bb8afa`)

---

## 1. Current State Audit of `origin/main`

An inspection of `origin/main` (`1bb8afa`) confirms the following automation is already live and running via `.github/workflows/sync_and_publish.yml` (scheduled on cron + triggered every 15 minutes via `cloudflare/github_cron_worker`):

| Component | Current Implementation on `origin/main` | Gap for New Requirements |
| :--- | :--- | :--- |
| **Blogger Match Articles** | `scripts/auto_blogger_publisher.py` publishes up to 5 individual match articles/day (`pre_match` and `post_match`) via Blogger API v3 (`publish_article_via_blogger_api`, `_update_blogger_post_via_api`, two-step ASCII `slug` + Arabic `title` PATCH, `existing_post_id` in-place updates). Uses `SportsEvent` + `VideoObject` JSON-LD and YouTube RSS highlights. | Does **not** automate daily multi-match roundup hubs (like `data/daily_articles/2026-12-08_ucl_tonight_blogger.html`), breaking RSS news posts, or evergreen league standings table posts. |
| **Facebook Page Posters & Captions** | `scripts/auto_facebook_publisher.py`, `src/live_score/domain/facebook_poster.py`, and `src/live_score/domain/facebook_caption.py` generate 4:5 PNG posters and link-free captions with first-comment links for `daily_schedule`, `daily_results`, single match previews/recaps, `official_lineup`, and `goal_alert`. | No breaking-news 4:5 poster/caption pipeline and no league standings table 4:5 poster/caption pipeline. |
| **League Standings Data** | `src/live_score/adapters/livescore_v2.py::fetch_standings` already fetches league standings; `article_generator.py::_format_standings_summary` and `facebook_caption.py::_format_standings_caption_lines` format 1-2 sentence text blurbs. | Standings are never rendered as full HTML ranking tables on Blogger or visual standings posters on Facebook. |
| **SEO & Indexing** | `scripts/indexnow_ping.py` generates `frontend/public/sitemap.xml` and pings `https://api.indexnow.org/indexnow`. `blogger_theme/kora_pro_blogger_theme.xml` includes `max-image-preview:large` and `og:url`. | No broken-link CI gate, no technical crawl audit, no Umami analytics, no GSC feedback loop, no automated internal linking across posts, and no 0–100 SEO quality gate. |
| **Facebook Analytics** | `scripts/fetch_facebook_insights.py` collects `video_insights` (`total_video_views`, `total_video_impressions`, `total_video_avg_time_watched`, `total_video_view_total_time`) for Reels only (`published_facebook_reels.json`). | Does **not** collect Page post insights (reach, clicks, engagement) for feed/photo posts (`published_facebook.json`) to optimize Facebook SEO and reach. |

---

## 2. Primary-Source Evaluation of the 7 Open-Source SEO Tools

All 7 tools were evaluated against primary repositories and official documentation under a **strictly \$0** constraint:

| # | Tool | Primary Source | Capabilities | Decision for Modaraj 360 |
| :--- | :--- | :--- | :--- | :--- |
| 1 | **Linkinator** | [JustinBeckwith/linkinator](https://github.com/JustinBeckwith/linkinator) & [JustinBeckwith/linkinator-action](https://github.com/JustinBeckwith/linkinator-action) | TypeScript site crawler & broken-link checker; official GitHub Action scans live URLs, local HTML, and Markdown for dead links and 404s. | **SELECTED (\$0).** Run in CI after deploys/publishes to catch broken Blogger → `kora-stream-cinema.pages.dev` links, dead images, and 404s. |
| 2 | **LibreCrawl** | [PhialsBasement/LibreCrawl](https://github.com/PhialsBasement/LibreCrawl) | Python/Flask open-source technical SEO crawler (Screaming Frog alternative) with no 500-URL cap, analyzing meta tags, schema, hreflang, social tags, PageSpeed, and MCP integration. | **SELECTED (\$0).** Run locally or in scheduled audit scripts to inspect meta tags, canonicals, JSON-LD, OpenGraph tags, and PageSpeed across both domains. |
| 3 | **Umami** | [umami-software/umami](https://github.com/umami-software/umami) ([umami.is](https://umami.is)) | Privacy-first, lightweight (~2 KB) open-source web analytics tracking page views, acquisition channels, bounce rates, and UTM campaigns without cookie banners. | **SELECTED (\$0).** Embed lightweight tracker in Blogger XML themes + `frontend/index.html` (free cloud tier or self-hosted) to attribute Facebook first-comment UTMs and measure table/news engagement. |
| 4 | **SEO Skills** | [AgriciDaniel/claude-seo](https://github.com/AgriciDaniel/claude-seo), [everyinfra/seo-skills](https://github.com/everyinfra/seo-skills), [seanking/seo-skills](https://github.com/seanking/seo-skills) | Modular `SKILL.md` agent checklists and CLI audit workflows for technical SEO, Core Web Vitals, schema markup, content briefs, and GEO/AEO. | **SELECTED (\$0).** Codify a project-specific Modaraj 360 SEO checklist (`docs/seo_skills/modaraj360-seo-checklist.md`) enforced by CI and agent reviews. |
| 5 | **SEO Machine** | [TheCraigHewitt/seomachine](https://github.com/TheCraigHewitt/seomachine) | Claude Code workspace for SEO content briefs, keyword clustering, internal linking, 0–100 SEO quality scoring, GA4/GSC integration, and WordPress publishing. | **ADAPTED PATTERN (\$0).** Repository targets English/WordPress, so we port its **0–100 SEO scoring gate**, **automated internal linker**, and **GSC feedback loop** natively into Python for Blogger/Arabic. |
| 6 | **OpenSEO** | [every-app/open-seo](https://github.com/every-app/open-seo) ([openseo.so](https://openseo.so)) | MIT-licensed self-hostable SEO platform (Docker/Cloudflare + MCP + GSC) for keyword research, rank tracking, backlinks, and AI visibility. | **DEFERRED (Paid API dependency).** Keyword/SERP/backlink endpoints rely on pay-as-you-go **DataForSEO** API keys, violating the strictly \$0 constraint. |
| 7 | **OneGlanse** | [oneglanse/oneglanse](https://github.com/oneglanse/oneglanse) | MIT-licensed Next.js + PostgreSQL AI visibility (GEO/AEO) tracker monitoring ChatGPT, Perplexity, Gemini, Claude, and Google AI Overviews. | **DEFERRED (Phase 2).** Requires self-hosting Next.js + Postgres and your own paid OpenAI/Anthropic analysis API key. |

---

## 3. Free-Tier Sports RSS Feeds & Arabic Rewriting Strategy

### 3.1 Curated Open Sports RSS Sources (Zero API Cost)
Public RSS/Atom feeds require no API keys and provide structured `<title>`, `<link>`, `<pubDate>`, `<description>`, and optional `<media:content>`/`<enclosure>` metadata:
- **ESPN Soccer RSS:** `https://www.espn.com/espn/rss/soccer/news`
- **BBC Sport Football RSS:** `https://feeds.bbci.co.uk/sport/football/rss.xml`
- **Sky Sports Football RSS:** `https://www.skysports.com/rss/12040`
- **Configurable Override:** `NEWS_RSS_FEEDS` env/GitHub Variable (comma-separated URLs) so Arabic or club-specific feeds can be added without code changes.

### 3.2 Free-Tier LLM Rewrite Chain (`$0`)
To avoid duplicate-content penalties and copyright issues, external RSS items are **never** copy-pasted or machine-translated verbatim. Instead, a pluggable free-tier LLM chain synthesizes original Arabic football journalism in Modaraj 360's voice:
1. **Primary:** Google **Gemini API Free Tier** (`GEMINI_API_KEY` — e.g., `gemini-2.5-flash`).
2. **Secondary Fallback:** **Groq Free Tier** (`GROQ_API_KEY` — e.g., `llama-3.3-70b-versatile`).
3. **Tertiary Fallback:** **Cloudflare Workers AI Free Tier** (`CLOUDFLARE_API_TOKEN` + `CLOUDFLARE_ACCOUNT_ID`).
4. **Deterministic No-LLM Fallback:** When running in offline/dry-run CI without LLM keys, skip live external publishing (soft-fail with warning) or emit structured preview drafts in tests.

---

## 4. Dual-Channel SEO Architecture (Sites + Facebook Page)

### 4.1 Sites SEO (`modaraj360.blogspot.com` SEO + `kora-stream-cinema.pages.dev` `noindex` Link Health)
- **`kora-stream-cinema.pages.dev` stays `noindex`:** Keeps `<meta name="robots" content="noindex, nofollow, noarchive" />` for DMCA/stream protection; checks on `pages.dev` are limited to **Linkinator link health** and **Umami traffic analytics** (no IndexNow pings or Google Search/Discover targeting).
- **`modaraj360.blogspot.com` (Primary Search & Discover Target):**
  1. **Evergreen Living Standings URLs:** Instead of publishing duplicate daily standings posts that cannibalize rankings, maintain **1 canonical Blogger post per priority league** updated in-place via Blogger API v3 `PATCH` (`existing_post_id`).
  2. **Daily Matchday Hub:** One canonical hub post per date (`YYYY-MM-DD`) updated in-place as matches transition from `SCHEDULED` → `IN_PLAY` → `FINISHED`, emitting `@graph` JSON-LD (`NewsArticle` + `ItemList` + `SportsEvent` + `FAQPage`).
  3. **Google Discover Optimization:** Enforce `max-image-preview:large` (already in `kora_pro_blogger_theme.xml`), 1200×675 (16:9) high-contrast hero graphics/cards, curiosity-safe Arabic headlines, and entity-rich lead paragraphs.
  4. **Hub-and-Spoke Internal Linking:** Every breaking news post links to the relevant match post, today's Daily Matchday Hub, and the league's Evergreen Standings post; every hub and match post cross-links back.
  5. **Closed-Loop GSC + Umami Optimization:** Daily/weekly pull of Google Search Console (`searchanalytics/query`) for `modaraj360.blogspot.com` identifies Arabic queries ranking in positions **5–20** with high impressions and low CTR, feeding title/keyword boosts into `data/seo_feedback.json`.

### 4.2 Facebook Page SEO & Reach Optimization
1. **Facebook Search Entity Placement:** Front-load primary Arabic search entities (club names, player names, league name, and match/topic intent such as "جدول ترتيب الدوري الإنجليزي" or "إصابة ...") within the **first 125 characters** before the "See More" fold.
2. **Algorithm-Safe Link Placement:** Zero outbound URLs in the main post caption (`sanitize_clean_facebook_text`); place UTM-tagged Blogger & Match Center URLs (`utm_source=facebook&utm_medium=first_comment&utm_campaign=...`) exclusively in the **first comment**.
3. **Hashtag & Engagement Signals:** 3–5 exact-match Arabic search hashtags + 1 specific question CTA to drive comment velocity in the first 30 minutes.
4. **Anti-Spam Pacing:** Enforce minimum spacing between posts (e.g., ≥45 minutes for news) and strict daily caps so Meta does not throttle Page reach.
5. **Page Insights Feedback Loop:** Extend `scripts/fetch_facebook_insights.py` to pull Page post impressions, reach, clicks, and reactions into `data/fb_seo_feedback.json` to rank which post types and hooks earn the highest organic distribution.
