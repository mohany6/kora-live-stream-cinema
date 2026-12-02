# Implementation Plan: Dual-Engine Growth & Monetization Overhaul (Kora Live)

**Date:** 2026-12-02  
**Design Spec:** `docs/superpowers/specs/2026-12-02-dual-engine-growth-monetization-design.md`  
**Methodology:** Test-Driven Development (RED → GREEN → REFACTOR) + Incremental Vertical Slices + Independent Verification Subagent per Slice.

---

## Slice 1: Emergency Blogger `Blog1` Fix, In-Post Adsterra 3-Zone Architecture & AI-Crawler `robots.txt`
- **Files:** `blogger_theme/kora_pro_blogger_theme.xml`, `docs/blogger_robots.txt`, `tests/test_blogger_theme_post_rendering.py`
- **Deliverables:**
  - Fix `Blog1` widget (`version='1'`/`visible='true'`, explicit `<b:if cond='data:view.isSingleItem'>`) so single posts ALWAYS render `<data:post.title/>` and `<data:post.body/>`.
  - Add dark-mode CSS contrast overrides on `.article-post-body` so even legacy `#1e293b` inline-styled posts are 100% readable.
  - Add 3 crawler-safe, `IntersectionObserver` lazy-loaded In-Post Adsterra slots inside single posts (Post-Hero 300×250/320×100, Mid-Article Native Banner, Bottom Smartlink + Native) while keeping Social Bar & 25-min capped Popunder.
  - Create `docs/blogger_robots.txt` allowing `Googlebot`, `GPTBot`, `PerplexityBot`, `ClaudeBot`, `Google-Extended` + `/sitemap.xml`.
- **Subagent Gate #1:** Independent XML + JS syntax + TDD verification.

## Slice 2: Demo-Match Guard, GCC Priority & Live Official Lineup Fetcher
- **Files:** `src/live_score/domain/lineup_fetcher.py`, `scripts/auto_blogger_publisher.py`, `tests/test_lineup_fetcher.py`
- **Deliverables:**
  - Centralized `is_demo_match()` guard blocking `match_clasico`, `match_liverpool_city`, and fallback/demo fixtures from all publishers.
  - Boost `دوري روشن السعودي` & GCC clubs to top priority tier in `LEAGUE_WEIGHTS` / `TOP_CLUBS`.
  - `fetch_match_lineups()` querying ESPN Soccer Summary API (`rosters[]`) with FotMob `matchDetails` fallback, strictly requiring 11 confirmed starters per team for `confirmed=True`.
- **Subagent Gate #2:** Independent adversarial unit tests for lineup confirmation, malformed API payloads, demo-leak rejection, and GCC weighting.

## Slice 3: Upgraded Blogger Match Center Content, SEO/AEO/GEO & Live Lineup Injection
- **Files:** `src/live_score/domain/article_generator.py`, `scripts/auto_blogger_publisher.py`, `tests/test_article_seo_aeo_geo.py`
- **Deliverables:**
  - 40–60 word MSA `.aeo-answer-box` + natural Arabic question `<h2>` headings + semantic `<table>` / `<ul>` blocks.
  - Broadcast dark-theme Match Hero Card, Quick Facts Grid, Star-Player Duel, Confirmed Official Starting XI tables (when confirmed), interactive FAQ accordion, 3 In-Post Adsterra mount points, and Related Today's Matches internal link mesh.
  - Unified `@graph` JSON-LD (`NewsArticle` + `speakable` + `SportsEvent` + `BroadcastEvent` + `FAQPage` + `BreadcrumbList`) matching visible content 1:1.
  - Support live-updating existing Blogger posts when official lineups drop + `indexnow_ping.py` trigger.
- **Subagent Gate #3:** Independent JSON-LD schema audit, dark-theme contrast check, AEO/GEO structure & lineup-update tests.

## Slice 4: Clean 4:5 Facebook Engine, Official Lineup Gate, Anti-Burst Pacing & Quiet-Day Evergreen Cards
- **Files:** `src/live_score/domain/facebook_caption.py`, `src/live_score/domain/facebook_poster.py`, `scripts/auto_facebook_publisher.py`, `tests/test_facebook_clean_engine.py`
- **Deliverables:**
  - Strict clean-page sanitizer stripping all piracy/streaming words from FB captions, posters, and comments.
  - Upgrade posters to 4:5 (`1080×1350`) including a dedicated **Official Starting XI (`التشكيلة الرسمية`)** formation poster and **Quiet-Day Standings/Comparison** evergreen card.
  - Enforce `T-75m..T-10m` Official Lineup Gate (with `T-25m` fallback), `<=4h` post-match window, and per-run anti-burst cap (max 1 photo post + 45-min cooldown, 1-slot bypass for breaking confirmed lineups).
- **Subagent Gate #4:** Independent adversarial testing of clean-page sanitizer, timing windows, cooldowns, lineup gate, and quiet-day generation.

## Slice 5: Viral Link-Free Remotion Reels Upgrade
- **Files:** `src/live_score/domain/facebook_reel_script.py`, `video_reels/src/MatchReel.tsx`, `scripts/auto_facebook_reels_publisher.py`, `tests/test_reels_retention_upgrade.py`
- **Deliverables:**
  - 100% link-free Reels (zero URLs in caption or first comment) + zero piracy wording.
  - 3-second viral hook, Ken Burns player motion, safe-zone kinetic Arabic captions, energetic `+10%` Edge-TTS rate, and explicit "تابع كورة لايف 🔔" Follow CTA end-card.
  - Strict per-run pacing (max 1 Reel per cron run, no bursts, no demo fixtures).
- **Subagent Gate #5:** Independent Python + Node/Remotion (`npx tsc --noEmit` + `captions.test.mjs`) verification.

## Slice 6: Workflow Wiring, Telegram Owned Funnel & Full End-to-End Audit
- **Files:** `.github/workflows/sync_and_publish.yml`
- **Deliverables:**
  - Wire `auto_telegram_publisher.py` (gated on `TELEGRAM_BOT_TOKEN` & `TELEGRAM_CHAT_ID`), `indexnow_ping.py`, and optional `GEMINI_API_KEY` / `GROQ_API_KEY` env vars into `sync_and_publish.yml`.
- **Subagent Gate #6:** Full regression run across `pytest`, Remotion tests, XML/YAML validation, and final sign-off report.
