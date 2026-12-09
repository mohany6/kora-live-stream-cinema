# Implementation Plan: Automated News, Matchday Hubs, Evergreen Standings Tables & Strictly $0 Dual-Channel SEO

**Date:** 2026-12-09  
**Design Spec:** [2026-12-09-automated-news-tables-and-seo-design.md](../specs/2026-12-09-automated-news-tables-and-seo-design.md)  
**Branch:** `feat/automated-news-tables-seo` (from `origin/main` `1bb8afa`)

## Slices
1. **Slice 1 — Core Site SEO Machine + Facebook SEO Engine + SEO Skills Checklist**
   - `docs/seo_skills/modaraj360-seo-checklist.md`
   - `src/live_score/domain/seo_engine.py`
   - `src/live_score/domain/facebook_seo.py`
   - Tests: `tests/test_seo_engine.py`, `tests/test_facebook_seo.py`
2. **Slice 2 — Breaking Football News RSS Aggregator + $0 Arabic Rewriter + 4:5 Poster + Publisher**
   - `src/live_score/domain/news_aggregator.py`
   - `src/live_score/domain/news_rewriter.py`
   - `build_breaking_news_poster_html` in `src/live_score/domain/facebook_poster.py`
   - `scripts/auto_news_publisher.py`
   - Tests: `tests/test_news_aggregator.py`, `tests/test_news_rewriter.py`, `tests/test_auto_news_publisher.py`
3. **Slice 3 — Daily Matchday News & Schedule Hub Publisher**
   - `src/live_score/domain/matchday_hub_generator.py`
   - `scripts/auto_matchday_hub.py`
   - Tests: `tests/test_matchday_hub.py`
4. **Slice 4 — Evergreen League Standings Tables Publisher + 4:5 Standings Poster**
   - `build_standings_poster_html` in `src/live_score/domain/facebook_poster.py`
   - `src/live_score/domain/standings_publisher.py`
   - `scripts/auto_standings_publisher.py`
   - Tests: `tests/test_standings_publisher.py`
5. **Slice 5 — Strictly $0 SEO Audit, Analytics & Feedback Loop**
   - `scripts/seo_feedback_collector.py`
   - `scripts/run_librecrawl_audit.py`
   - Extend `scripts/fetch_facebook_insights.py` (Page post insights + `--include-page-posts` + `--soft-fail`)
   - Conditional Umami snippet in `blogger_theme/kora_pro_blogger_theme.xml` and `frontend/index.html` (preserving `noindex, nofollow, noarchive`)
   - Tests: `tests/test_seo_feedback_and_insights.py`
6. **Slice 6 — New GitHub Actions Workflows**
   - `.github/workflows/daily_news_and_tables.yml`
   - `.github/workflows/seo_audit_and_feedback.yml`
   - Tests: `tests/test_new_workflows_syntax.py`
7. **Slice 7 — 8-Point Live Verification Harness + Independent Subagent QA + Full Regression**
   - `scripts/verify_live_workflows.py`
   - `tests/test_live_smoke.py`
   - Independent QA subagent execution + full `pytest -q` verification.
