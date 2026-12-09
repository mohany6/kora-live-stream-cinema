# Design: Automated Daily Matchday News, League Standings Tables & Strictly \$0 Dual-Channel SEO Engine

**Date:** 2026-12-09  
**Base Branch:** `origin/main` (`1bb8afa`)  
**Worktree / Feature Branch:** `feat/automated-news-tables-seo`  
**Selected Approach:** Approach 1 — Modular Multi-Workflow Hub-and-Spoke + Closed-Loop \$0 SEO  
**Research Reference:** [2026-12-09-automated-news-tables-and-open-source-seo-research.md](../../research/2026-12-09-automated-news-tables-and-open-source-seo-research.md)

---

## 1. Intent & Why

Modaraj 360 already automates individual match previews/recaps on Blogger (`scripts/auto_blogger_publisher.py`) and match/schedule/results posters on Facebook (`scripts/auto_facebook_publisher.py`) via `origin/main:.github/workflows/sync_and_publish.yml`. However, three high-reach traffic engines are still manual or missing:
1. **Breaking Football News (RSS → Arabic Rewrite):** Injuries, official lineups, press conferences, and transfer news that drive Google Discover and Facebook Search spikes before/between matches.
2. **Daily Matchday Hub:** A unified daily roundup post (matching `data/daily_articles/2026-12-08_ucl_tonight_blogger.html`) aggregating all top matches of the day with a schedule table, `NewsArticle` + `ItemList` + `SportsEvent` + `FAQPage` JSON-LD, and cross-links.
3. **Evergreen League Standings Tables:** Living league table pages on Blogger (updated in-place without duplicate URLs) and visual 4:5 Standings Table PNG posters on Facebook.

At the same time, SEO is currently fire-and-forget. Adding a **strictly \$0 closed-loop SEO system** (Linkinator + LibreCrawl + Umami + SEO Skills + a custom Python port of SEO Machine + Google Search Console + Facebook Page Insights) ensures every published page and Facebook post is technically sound, internally linked, and continuously tuned for reach.

---

## 2. Goals, Non-Goals & Anti-Goals

### Goals
- **Strictly \$0 Tooling:** Zero paid subscriptions or pay-as-you-go SEO APIs (no DataForSEO/OpenSEO, no paid LLM requirement).
- **Zero Disruption to Live Scores:** Keep `.github/workflows/sync_and_publish.yml` untouched and fast; run news, hubs, standings, and SEO audits in two dedicated workflows.
- **Dual-Channel SEO (Sites + Facebook Page):** Optimize `modaraj360.blogspot.com` (Google Search + Google Discover) and the Modaraj 360 Facebook Page (Facebook Search entities, link-free body, UTM first comments, anti-spam pacing). Keep `kora-stream-cinema.pages.dev` strictly `noindex, nofollow, noarchive` (for DMCA/stream protection), limiting `pages.dev` checks to **Linkinator link-health** and **Umami traffic analytics**.
- **Evergreen URL Discipline:** Update 1 canonical Blogger post per league for standings and 1 canonical hub post per date in-place via Blogger API v3 `PATCH` (`existing_post_id`).
- **TDD + Subagent Live Verification:** Every module built Red-Green-Refactor with `pytest`, backed by an 8-point live verification suite run by independent QA subagents.

### Non-Goals
- Deploying paid OpenSEO (`DataForSEO`) or OneGlanse (Next.js + PostgreSQL + paid LLM).
- Removing `noindex, nofollow, noarchive` from `frontend/index.html` (`kora-stream-cinema.pages.dev` MUST remain `noindex`; do not ping IndexNow for `noindex` `pages.dev` URLs in `daily_news_and_tables.yml`).
- Scraping full paywalled article bodies from external sites (RSS metadata + public headlines/summaries only).

### Anti-Goals
- **No verbatim translation/copy-paste** of external RSS articles (must be original Arabic synthesis with source attribution).
- **No duplicate daily standings URLs** on Blogger (never `POST` a new standings article when `existing_post_id` exists).
- **No CI crashes on missing optional secrets** (e.g., if `GEMINI_API_KEY`, `UMAMI_API_TOKEN`, `GSC_REFRESH_TOKEN`, or `FB_PAGE_ACCESS_TOKEN` is unset, emit `::warning::` + `$GITHUB_STEP_SUMMARY` and exit cleanly).
- **No Facebook link-in-caption or spam bursts** (enforce ≥45-minute spacing for breaking news and daily post caps).

---

## 3. Constraints & Existing Contracts to Reuse

- **Git Base:** Work exclusively on a clean worktree branched from `origin/main` (`1bb8afa`).
- **Blogger Publishing Contract:** Reuse `scripts/auto_blogger_publisher.py`:
  - `publish_article_via_blogger_api(title, html_content, labels=..., out_meta=..., slug=..., existing_post_id=...)`
  - `load_env_vars()`, `_get_setting()`, `resolve_blogger_post_urls_from_feed()`
  - **Email Fallback Rule:** `auto_matchday_hub.py` and `auto_standings_publisher.py` require in-place `PATCH` (`existing_post_id`) and forbid duplicate URLs, so they **hard-disable email fallback** and soft-fail with a warning if Blogger OAuth v3 is unconfigured. `auto_news_publisher.py` (new posts) uses Blogger API v3 with optional email fallback.
- **Standings Data Contract:** Reuse `src/live_score/adapters/livescore_v2.py::fetch_standings` and `scripts/export_static_streams.py` league slugs (`eng.1`, `esp.1`, `uefa.champions`, `ksa.1`, `ita.1`, `ger.1`, `fra.1`, `tur.1`, etc.).
- **Facebook Publishing & Poster Contract:** Reuse:
  - `src/live_score/domain/facebook_poster.py::render_poster_png(html, output_path)` (Playwright 4:5 PNG renderer, 1080×1350)
  - `src/live_score/domain/facebook_caption.py::sanitize_clean_facebook_text`
  - `scripts/auto_facebook_publisher.py::publish_photo_with_first_comment`
- **Indexing Contract:** Reuse `scripts/indexnow_ping.py::submit_indexnow_urls` and `generate_sitemap_xml`.
- **Test Runner:** Local `.venv\Scripts\python.exe -m pytest -q` (Python 3.12) and `npm test` in `frontend/` (Node 22).

---

## 4. Approaches Considered & Selection

| Approach | Summary | Why Selected / Rejected |
| :--- | :--- | :--- |
| **Approach 1 (Selected)** | **Modular Multi-Workflow Hub-and-Spoke + Closed-Loop \$0 SEO.** Dedicated `daily_news_and_tables.yml` and `seo_audit_and_feedback.yml` workflows + Python SEO Engine (`seo_engine.py`, `facebook_seo.py`). | Keeps 15-min live-score/deploy CI fast and isolated; enables evergreen living tables, RSS Arabic news, and closed-loop GSC/Umami/FB-Insights optimization at \$0. |
| **Approach 2** | Stuff RSS news, hubs, standings, and Linkinator into `sync_and_publish.yml` without GSC/Umami/FB feedback loop. | Bloats 15-min live-score job, increases rebase/timeout risk, and lacks closed-loop SEO feedback. |
| **Approach 3** | Cloudflare Worker 5-min RSS radar triggering GitHub `workflow_dispatch`. | Fastest breaking-news trigger (5 min), but splits logic across JS Worker + Python CI; can be layered onto Approach 1 later if needed. |

---

## 5. System Architecture (Approach 1)

### Module 1: Breaking Football News RSS & \$0 Arabic Rewriter
- **Files:**
  - `src/live_score/domain/news_aggregator.py`
  - `src/live_score/domain/news_rewriter.py`
  - `scripts/auto_news_publisher.py`
  - `data/published_news.json`
- **RSS Feeds & Ingestion:**
  - Default curated feeds: ESPN Soccer (`https://www.espn.com/espn/rss/soccer/news`), BBC Sport Football (`https://feeds.bbci.co.uk/sport/football/rss.xml`), Sky Sports Football (`https://www.skysports.com/rss/12040`).
  - Overridable via `NEWS_RSS_FEEDS` (comma-separated URLs).
  - Parse RSS 2.0 & Atom cleanly with standard library `xml.etree.ElementTree` + `email.utils.parsedate_to_datetime` (zero new heavy dependencies; handles malformed XML/timeouts per feed without crashing the batch).
- **Relevance Scoring & Categorization:**
  - Classify each item into `injury` | `lineup` | `press_conference` | `transfer` | `match_preview` | `general` using bilingual keyword rules.
  - Score against `TOP_CLUBS` (Arabic + English alias map) and **today's active fixtures** from `data/matches.json` (boost items mentioning teams playing today).
  - Deduplicate by normalized canonical URL + normalized title fingerprint in `data/published_news.json`.
  - Enforce daily cap (`MAX_DAILY_NEWS = 5`) and minimum Facebook cooldown (`≥ 45 minutes` between news posts).
- **\$0 Arabic Rewriter (`news_rewriter.py`):**
  - Pluggable free-tier LLM chain:
    1. `GEMINI_API_KEY` (`gemini-2.5-flash` via REST `generativelanguage.googleapis.com`)
    2. `GROQ_API_KEY` (`llama-3.3-70b-versatile` via `api.groq.com`)
    3. `CLOUDFLARE_API_TOKEN` + `CLOUDFLARE_ACCOUNT_ID` (Workers AI `@cf/meta/llama-3.1-8b-instruct`)
  - Prompt enforces: original Arabic journalistic prose in Modaraj 360 tone, 400–650 words, H2/H3 structure, 3-question `FAQPage` block, explicit source attribution (`بحسب تقارير ...`), and SEO entities (club, player, competition) in title + first paragraph.
  - If **no LLM key** is configured, `auto_news_publisher.py` exits `0` with a clear `::warning::` (unless `--dry-run`, which generates a structured preview without publishing).
- **Outputs:**
  - **Blogger:** `NewsArticle` + `FAQPage` JSON-LD, 1200×675 Discover-ready hero card, ASCII SEO slug (`YYYY-MM-DD-<club-topic-slug>`), internal links injected by `seo_engine.py`, SEO score gate ≥ 70/100.
  - **Facebook:** `build_breaking_news_poster_html` (4:5 Stadium Editorial PNG with category badge `عاجل` / `إصابة` / `تشكيل` / `مؤتمر` / `انتقالات`) + `facebook_seo.py` caption (link-free, entity-first 125 chars) + UTM-tagged first comment linking to Blogger post & Match Center.

### Module 2: Daily Matchday News & Schedule Hub
- **Files:**
  - `src/live_score/domain/matchday_hub_generator.py`
  - `scripts/auto_matchday_hub.py`
  - `data/published_hubs.json`
- **Behavior:**
  - Fetches today's fixtures from `get_top_trending_matches` / `data/matches.json` (grouped by kickoff time slot & competition, highlighting the #1 marquee match).
  - Renders the full RTL Matchday Hub HTML (hero spotlight, match cards grid with team logos & kickoff times, full schedule `<table>`, quick editorial preview, and `FAQPage` `<details>` accordion, matching the `.m360-ucl-*` layout pattern).
  - *Note:* `data/daily_articles/2026-12-08_ucl_tonight_blogger.html` exists only as an untracked reference in the main checkout; the generator in `matchday_hub_generator.py` will embed this canonical HTML/CSS structure directly in Python so the worktree has zero missing file dependencies.
  - Emits valid `@graph` JSON-LD combining `NewsArticle`, `ItemList` of `SportsEvent` items, and `FAQPage`.
  - **In-Place Daily Lifecycle:** Stores `date -> {post_id, url, slug, status_hash}` in `data/published_hubs.json`. Subsequent runs on the same day **update the same canonical hub URL via `PATCH`** when match statuses/scores or linked individual match URLs update.
  - **Facebook Companion:** Generates/posts `daily_schedule` / `matchday_hub` copy with `facebook_seo.py` optimization and first-comment link to the Daily Hub URL.

### Module 3: Evergreen League Standings Tables (Blogger + Facebook)
- **Files:**
  - `src/live_score/domain/standings_publisher.py`
  - `scripts/auto_standings_publisher.py`
  - `data/published_standings.json`
  - `build_standings_poster_html` in `src/live_score/domain/facebook_poster.py`
- **Priority Leagues (8 Evergreen URLs):**
  `eng.1` (الدوري الإنجليزي), `esp.1` (الدوري الإسباني), `uefa.champions` (دوري أبطال أوروبا), `ksa.1` (دوري روشن السعودي), `ita.1` (الدوري الإيطالي), `ger.1` (الدوري الألماني), `fra.1` (الدوري الفرنسي), `tur.1` (الدوري التركي).
- **Blogger Evergreen Logic:**
  - Fetches live standings via `livescore_v2.py::fetch_standings`.
  - Computes a deterministic `standings_hash` (team rank, played, W/D/L, GD, points).
  - Checks `data/published_standings.json`: if `existing_post_id` exists and `standings_hash` changed, **updates the existing Blogger post in-place (`PATCH`)**—preserving all accumulated Google backlinks and authority on 1 permanent URL per league. If unchanged, skips API write.
  - HTML includes full RTL responsive table (Pos, Team + Logo, P, W, D, L, GD, Pts, Form/Zone badge), UCL/UEL/Relegation legend, dynamic Arabic summary of title race & top-4, `WebPage` + `FAQPage` JSON-LD, and internal links to today's league matches.
- **Facebook Standings Posters:**
  - `build_standings_poster_html` renders a crisp 1080×1350 (4:5) Top-10/Top-12 Stadium Editorial standings table PNG.
  - Posts to Facebook **only** when a league's `standings_hash` changes after finished matches AND cooldown (`≥ 12 hours` per league) is satisfied, with `facebook_seo.py` entity-rich Arabic caption ("جدول ترتيب الدوري الإنجليزي الممتاز بعد مباريات اليوم...") and UTM first comment to the Evergreen Blogger Table URL.

### Module 4: Custom Python SEO Machine + SEO Skills Gate (Sites + Facebook)
- **Files:**
  - `src/live_score/domain/seo_engine.py`
  - `src/live_score/domain/facebook_seo.py`
  - `docs/seo_skills/modaraj360-seo-checklist.md`
- **Site SEO Engine (`seo_engine.py`):**
  - **0–100 SEO Quality Scorer (`score_article_seo`):** Evaluates title length (45–68 chars) & Arabic entity placement, ASCII slug quality, `@graph` JSON-LD validity, 1200×675 hero/OG image presence, `<h2>`/`<h3>` hierarchy, minimum word count, internal link count (≥ 2), and alignment with rising GSC queries from `data/seo_feedback.json`. Logs score & breakdown; blocks auto-publish if critical checks fail (e.g., invalid JSON-LD or missing title), or auto-repairs missing internal links before scoring.
  - **Contextual Internal Linker (`inject_internal_links`):** Reads `published_articles.json`, `published_hubs.json`, `published_standings.json`, and `published_news.json` to append/inject clean RTL "روابط ذات صلة" (Related: League Standings Table + Today's Hub + Match Center + Related Match Report) without duplicate links.
- **Facebook SEO Engine (`facebook_seo.py`):**
  - **Caption Optimizer & 0–100 Scorer (`optimize_facebook_caption`, `score_facebook_seo`):**
    1. **First-125-Char Entity Hook:** Ensures primary Arabic club/player/league search terms appear before Facebook's "See More" truncation.
    2. **Zero-Link Body Enforcement:** Strips/blocks any URL in caption body (`sanitize_clean_facebook_text`).
    3. **UTM First-Comment Builder:** Appends `utm_source=facebook&utm_medium=first_comment&utm_campaign=<type>_<YYYYMMDD>` to Blogger & Match Center links.
    4. **Search Hashtags & CTA:** 3–5 exact-match Arabic hashtags + 1 specific engagement question.
    5. **Insights Weighting:** Reads `data/fb_seo_feedback.json` to surface top-performing hook/category patterns.

### Module 5: Strictly \$0 SEO Audit, Analytics & Feedback Loop
- **Files:**
  - `scripts/seo_feedback_collector.py`
  - `scripts/run_librecrawl_audit.py`
  - `scripts/fetch_facebook_insights.py` (extended for Page post insights)
  - `blogger_theme/kora_pro_blogger_theme.xml` (and `frontend/index.html` if Umami is enabled; note Blogger XML themes must be pasted into Blogger's Theme HTML editor after merge, as CI does not push XML themes automatically)
  - `data/seo_feedback.json`, `data/fb_seo_feedback.json`
- **Tools Integration:**
  1. **Linkinator:** Runs in `.github/workflows/seo_audit_and_feedback.yml` via `JustinBeckwith/linkinator-action` (or `npx linkinator`) against `https://modaraj360.blogspot.com/` (SEO + broken links) and `https://kora-stream-cinema.pages.dev/` (link health only), failing/warning on broken internal links or 404 match routes.
  2. **LibreCrawl:** `scripts/run_librecrawl_audit.py` runs a fast, zero-dependency Python technical SEO auditor in CI targeting `https://modaraj360.blogspot.com/` (checking `robots`, `canonical`, `og:*`, JSON-LD `@graph`, `max-image-preview:large`, H1/H2, and Umami tag) plus a safety guard verifying `noindex` remains intact on `https://kora-stream-cinema.pages.dev/`, and optionally connects to a local/self-hosted `PhialsBasement/LibreCrawl` instance (`LIBRECRAWL_URL`) without cloning a Flask app in GitHub Actions.
  3. **Umami:** Lightweight `<script defer src="..." data-website-id="...">` in Blogger theme + `frontend/index.html` (when `UMAMI_WEBSITE_ID` / `VITE_UMAMI_WEBSITE_ID` is set); `seo_feedback_collector.py` pulls top pages & UTM referrers via Umami API if `UMAMI_API_TOKEN` is set.
  4. **Google Search Console (GSC):** `seo_feedback_collector.py` queries GSC `searchanalytics/query` (28-day window) using `GSC_REFRESH_TOKEN` (scoped to `auth/webmasters.readonly`, using `GSC_CLIENT_ID`/`GSC_CLIENT_SECRET` or falling back to `BLOGGER_CLIENT_ID`/`BLOGGER_CLIENT_SECRET`) and `GSC_SITE_URL` (default `https://modaraj360.blogspot.com/`), extracting high-impression, low-CTR Arabic queries in positions **5–20** into `data/seo_feedback.json`. Soft-fails cleanly if `GSC_REFRESH_TOKEN` is unset.
  5. **Facebook Page Insights:** `fetch_facebook_insights.py` extended with `fetch_page_post_insights(...)` pulling `post_impressions`, `post_impressions_unique`, `post_clicks`, and `post_reactions_by_type_total` for posts in `data/published_facebook.json`, saving aggregated rankings to `data/fb_seo_feedback.json`.

### Module 6: New GitHub Actions Workflows
1. **`.github/workflows/daily_news_and_tables.yml`:**
   - **Schedule:** Every 30 minutes (`17,47 * * * *`) + `workflow_dispatch` (with optional `mode`: `all` | `news` | `hub` | `standings`).
   - **Concurrency:** `daily-news-and-tables-${{ github.ref }}` (`cancel-in-progress: false`).
   - **Steps:** Checkout → Python 3.12 + deps → `auto_matchday_hub.py` → `auto_news_publisher.py --soft-fail` → `auto_standings_publisher.py --soft-fail` → Commit & push `data/published_*.json` + `assets/facebook/` (with `git pull --rebase -X theirs` recovery) → Summary warnings on missing optional keys. (No `indexnow_ping.py` call for `pages.dev`, since `kora-stream-cinema.pages.dev` remains `noindex`.)
2. **`.github/workflows/seo_audit_and_feedback.yml`:**
   - **Schedule:** Daily at `04:15 UTC` + `workflow_dispatch`.
   - **Concurrency:** `seo-audit-feedback-${{ github.ref }}`.
   - **Steps:** Linkinator scan (`modaraj360.blogspot.com` & `kora-stream-cinema.pages.dev`) → `seo_feedback_collector.py --soft-fail` (GSC + Umami) → `fetch_facebook_insights.py --include-page-posts --soft-fail` → Commit & push `data/seo_feedback.json` & `data/fb_seo_feedback.json` → Publish SEO Health Report to `$GITHUB_STEP_SUMMARY`.

---

## 6. TDD & Subagent Live Testing Strategy

### 6.1 Strict Red-Green-Refactor Unit & Integration Suite
Every new module gets dedicated `pytest` tests written **before** implementation:
- `tests/test_news_aggregator.py` (RSS 2.0/Atom parsing, `TOP_CLUBS` + matchday scoring, URL/title dedup, malformed feed handling)
- `tests/test_news_rewriter.py` (Gemini/Groq/Workers AI adapter mocks, original Arabic + attribution assertions, no-key soft-fail)
- `tests/test_matchday_hub.py` (`@graph` JSON-LD `NewsArticle`+`ItemList`+`SportsEvent`+`FAQPage`, in-place `existing_post_id` update)
- `tests/test_standings_publisher.py` (`standings_hash` change detection, in-place `PATCH`, HTML table + 4:5 PNG render, 12h Facebook cooldown)
- `tests/test_seo_engine.py` (0–100 site SEO scorer, internal-link injector without duplicates, GSC feedback weighting)
- `tests/test_facebook_seo.py` (first-125-char entity check, zero-URL body guarantee, UTM first comment, anti-spam cap)
- `tests/test_seo_feedback_and_insights.py` (GSC + Umami + Page post insights collectors, LibreCrawl audit parser)
- `tests/test_new_workflows_syntax.py` (YAML validity, concurrency groups, soft-fail flags, secrets safety)

### 6.2 8-Point Live Verification Suite (`scripts/verify_live_workflows.py` + `tests/test_live_smoke.py`)
Marked `@pytest.mark.live` (skipped in offline unit runs unless `--run-live` / `RUN_LIVE_TESTS=1` is set) so we can verify real external behavior safely in dry-run/read-only mode without spamming production Blogger or Facebook:
1. **Point 1 (Live RSS Ingestion):** Fetch real ESPN/BBC/Sky RSS feeds, parse ≥ 5 items, score against today's `matches.json`, verify zero crashes.
2. **Point 2 (Live Matchday Hub):** Generate today's Matchday Hub HTML from live `matches.json` and validate `@graph` JSON-LD parses cleanly.
3. **Point 3 (Live Standings + Playwright PNG):** Fetch live ESPN standings for `eng.1` & `esp.1`, render HTML table + 1080×1350 PNG poster via Playwright, verify file exists & exact 1080×1350 dimensions.
4. **Point 4 (Live SEO Machine + Blogger Feed):** Fetch live `modaraj360.blogspot.com/feeds/posts/default?alt=json`, run `inject_internal_links` + `score_article_seo`, assert score ≥ 75/100.
5. **Point 5 (Live Facebook SEO + Breaking News PNG):** Render 1080×1350 Breaking News PNG via Playwright, run `optimize_facebook_caption` + `score_facebook_seo`, assert zero URLs in caption and UTM present in first comment.
6. **Point 6 (Live Linkinator Audit):** Run Linkinator against `https://kora-stream-cinema.pages.dev/` and `https://modaraj360.blogspot.com/` (depth-limited smoke) and report HTTP status breakdown.
7. **Point 7 (Live Technical SEO / LibreCrawl Check):** Verify live `<meta name="robots" content="...max-image-preview:large...">`, `og:title`, `og:image`, `canonical`, JSON-LD, and Umami tag readiness on `https://modaraj360.blogspot.com/`, AND assert `<meta name="robots" content="noindex...">` is preserved on `https://kora-stream-cinema.pages.dev/`.
8. **Point 8 (Live Workflow & Dry-Run CLI Check):** Run all new CLI scripts with `--dry-run` and validate both new GitHub Actions YAML files.

### 6.3 Independent Subagent QA Protocol
During implementation, each vertical slice uses a **two-subagent TDD handoff**:
1. **QA Subagent (RED):** Given only the spec contract, writes failing `pytest` tests first and confirms they fail.
2. **Implementation:** Code is written to pass the tests (GREEN) and refactored cleanly.
3. **QA Subagent (VERIFY):** Independently runs `pytest -q` + the corresponding Live Verification Point(s) (`--run-live`) and reports concrete pass/fail output before the slice is marked done.

---

## 7. Calls Made by Us & What's Left to the Builder

### Calls Made by Us (User Can Override)
- **Free LLM Fallback Order:** `GEMINI_API_KEY` (Gemini Flash Free) → `GROQ_API_KEY` (Llama 3.3 70B Free) → Cloudflare Workers AI (`CLOUDFLARE_API_TOKEN` + `CLOUDFLARE_ACCOUNT_ID`).
- **Breaking News Caps:** Max **5** news posts/day, **≥ 45 minutes** spacing between Facebook news posts.
- **Standings Evergreen Leagues:** 8 leagues (`eng.1`, `esp.1`, `uefa.champions`, `ksa.1`, `ita.1`, `ger.1`, `fra.1`, `tur.1`), Facebook standings poster cooldown **12 hours** per league.
- **Umami Integration:** Theme/frontend snippet is conditional on `UMAMI_WEBSITE_ID` / `VITE_UMAMI_WEBSITE_ID` so nothing breaks if the user hasn't created a free Umami Cloud site ID yet.

### Left to the Builder (Implementation Plan Phase)
- Exact CSS/HTML layout details for `build_standings_poster_html` and `build_breaking_news_poster_html` (matching existing Stadium Editorial 4:5 tokens in `facebook_poster.py`).
- Exact prompt wording in `news_rewriter.py` and heuristic weights in `seo_engine.py` / `facebook_seo.py`.
- Exact XML placement of the conditional Umami snippet in `blogger_theme/modaraj360_blogger_theme.xml` and `blogger_theme/kora_pro_blogger_theme.xml`.
