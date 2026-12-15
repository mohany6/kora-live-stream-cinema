# Option 2 / Approach A — Arabic SEO Keyword Expansion Design Spec

**Date:** 2026-12-16
**Target Property:** `https://modaraj360.blogspot.com/` (Blogger theme + 4 post generators + RSS rewriter)
**Research Basis:** [2026-12-15-arabic-football-seo-keyword-benchmark.md](../../research/2026-12-15-arabic-football-seo-keyword-benchmark.md)

---

## 1. Intent & Why

Capture maximum legal MENA football search & Google Discover traffic across **Egypt, Saudi Arabia, and Morocco** (`مباريات اليوم مباشر`, `مباراة ... مباشر`, `نتيجة وملخص وأهداف`, `تشكيل` + `تشكيلة`, `ماتش اليوم الساعة كام`, `القنوات المفتوحة`, `ترتيب الهدافين`, `A vs B`) while keeping `modaraj360.blogspot.com` **100% DMCA-safe** and **zero-ads** during indexing recovery.

## 2. Goals, Non-Goals & Anti-Goals

- **Goals:**
  - Align every Blogger title, H2, FAQ, label, JSON-LD description, and homepage copy with data-proven high-volume Arabic football queries.
  - Add verified continental leagues (`caf.champions`, `afc.champions`) and `ترتيب هدافي` (Top Scorers / Attack Leaders) sections to evergreen standings pages.
  - Add `/p/dmca.html` Safe Harbor link to Blogger footer.
  - Ship a reusable $0 CLI tool (`scripts/measure_arabic_keywords.py`) for future keyword audits.
- **Non-Goals / Anti-Goals:**
  - Do NOT touch `frontend/` (`kora-stream-cinema.pages.dev`).
  - Do NOT enable Blogger ads (`BLOGGER_ADS_ENABLED=False` remains default).
  - Do NOT target piracy/trademark terms (`يلا شوت`, `كورة لايف`, `بث مباشر مجاني`, `شاهد`) or zero-volume phrases (`تغطية مباشرة لمباراة`, `مشاهدة ملخص وأهداف`).
  - Do NOT add unsupported ESPN slugs (`egy.1` returns HTTP 400).

## 3. Approaches Considered

- **Approach A (Chosen):** Full 5-layer data-driven upgrade across match articles, matchday hub, evergreen standings + top scorers, homepage theme + DMCA footer link, Discover news rewriter prompt, and reusable keyword measurement CLI.
- **Approach B (Rejected):** Title/label-only patch — faster, but skips Top Scorers (`ترتيب هدافي`), continental CAF/AFC leagues, Discover CTR prompt rules, and the measurement CLI.

## 4. Files to Create / Modify

1. `docs/research/2026-12-15-arabic-football-seo-keyword-benchmark.md` (new)
2. `docs/superpowers/specs/2026-12-16-option2-arabic-seo-keyword-expansion-design.md` (new)
3. `scripts/measure_arabic_keywords.py` (new)
4. `src/live_score/domain/article_generator.py`
5. `src/live_score/domain/matchday_hub_generator.py`
6. `src/live_score/domain/standings_publisher.py`
7. `src/live_score/adapters/livescore_v2.py` & `scripts/auto_standings_publisher.py`
8. `scripts/build_modern_blogger_theme.py` (+ regenerated `blogger_theme/*.xml` & `*.html`)
9. `src/live_score/domain/news_rewriter.py`
10. `tests/test_article_generator.py`, `tests/test_standings_publisher.py`, `tests/test_blogger_editorial_seo_system.py`
