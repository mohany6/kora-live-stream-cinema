# Design Doc: Dual-Engine Growth & Monetization Overhaul (Kora Live)

**Date:** 2026-12-02  
**Status:** Approved (2026-12-02)  
**Scope:** Project (Multi-pillar overhaul across Blogger theme/articles, match data reliability, Facebook/Reels growth engine, and monetization funnel)  
**Research Reference:** `docs/research/2026-12-02-dual-engine-football-growth-and-monetization-research.md`

---

## 1. Intent & The Why

Kora Live currently runs an automated GitHub Actions pipeline (`sync_and_publish.yml`) publishing to `kora-live-to.blogspot.com` and Facebook Page `61596939361440`, but it is failing to generate revenue or followers:
- **Blogger:** Posts look completely empty (`<div class='no-items section' id='main_blog'></div>`), resulting in 0 Google Search clicks (3 impressions in 3 months), 8 daily views, and $0 Adsterra revenue (56 impressions at $0.025 CPM).
- **Facebook:** Fallback demo matches (`match_clasico`, `match_liverpool_city`) leak onto the live Page, posts/Reels burst-dump 5 at once or stall completely, and 1,190 views / 113 engagements converted into **0 follows**.

The goal of this overhaul is to repair the broken foundation and rebuild both engines so the system runs **100% hands-off** via GitHub Actions while maximizing **Facebook follower growth (to unlock Meta Content Monetization)** and **website ad revenue (higher traffic + higher RPM)**.

---

## 2. Goals, Non-Goals & Anti-Goals

### Goals
1. **Zero Broken Pages:** Every Blogger article renders cleanly in dark/light mode for both humans and Googlebot, with rich Arabic SEO metadata and fast mobile load.
2. **Zero Fake / Burst Posts:** Strict real-fixture validation (never publish demo fixtures) and intelligent per-run pacing aligned to real pre-match and post-match windows.
3. **Follower-Converting Facebook Engine:** High-retention 4:5 broadcast posters and 20–30s Remotion Reels designed for comments, shares, and non-follower follows — plus automated quiet-day content so the Page posts consistently every day.
4. **Clean Meta-Compliant Page:** Zero piracy/streaming wording or spammy external links on Facebook so the Page stays eligible for Meta's unified Content Monetization Program (CMP).
5. **Higher-Yield Monetization & Owned Funnel:** GCC-weighted match selection (Saudi Pro League + UCL/EPL/Egypt), AdSense-ready editorial article quality, optimized Adsterra fallback placements, and automated Telegram distribution (`auto_telegram_publisher.py`).

### Non-Goals
- Manual daily editing, manual video production, or paid ad campaigns.
- Hosting or rebroadcasting copyrighted match video clips on Facebook.
- Rebuilding the Cloudflare Pages frontend from scratch (keep existing frontend intact; focus on Blogger + Facebook + Telegram + GitHub Actions).

### Anti-Goals (Failure Conditions)
- Any Facebook policy strike ("Originality of Content", spam burst, or piracy link warning) that disqualifies the Page from Meta monetization.
- Any demo/placeholder match (`match_clasico`, `match_liverpool_city`) ever appearing on the live Facebook Page, Telegram, or Blogger.
- Aggressive ad overlays/popunders that break mobile reading or block Google Search / Discover indexing.

---

## 3. Constraints

- **100% Automated:** Everything runs inside GitHub Actions (`ubuntu-latest`) on free/low-cost APIs with zero daily human intervention. *(One-time manual actions allowed during initial rollout: pasting the fixed Blogger XML theme, adding any optional free API keys like Gemini/Groq/Telegram to GitHub Secrets, and optionally connecting a custom domain later.)*
- **Clean Facebook Page:** No "بث مباشر / مشاهدة البث / سيرفرات VIP" phrasing or direct stream links on Facebook captions, posters, Reels, or comments.
- **Backward Compatible Repo:** Preserve existing Python (`src/live_score`, `scripts/`) and Remotion (`video_reels/`) structure and keep `pytest` suite green.

---

## 4. Approaches Considered

| Approach | Summary | Trade-offs |
| :--- | :--- | :--- |
| **1. Fix-Only Stabilization** | Fix Blogger `Blog1`, block demo matches, fix timing/pacing, scrub FB stream wording. | Fast & low risk, but doesn't fix 0-follow conversion or $0.025 CPM. |
| **2. Dual-Engine Growth & Monetization Overhaul *(Selected)*** | All Approach 1 fixes + viral debate/prediction FB posters & Remotion Reels + quiet-day evergreen cards + GCC-weighted SEO Match Centers + LLM-varied copy + Telegram funnel + AdSense-ready structure. | Larger multi-phase scope, but solves both follower growth and real RPM together. |
| **3. Facebook-First Only** | Quick Blogger fix, then focus 90% on zero-link FB Reels until 10k+ followers. | Fastest pure FB growth, but $0 website revenue and 100% Meta dependency. |

**Why Approach 2 was selected:** Fixing bugs without upgrading content hooks won't convert views to follows, and fixing Blogger's `Blog1` + SEO structure now lets Google start indexing articles while the Facebook Page builds toward Meta CMP eligibility in parallel.

---

## 5. System Architecture & Component Design

### Pillar 1: Emergency Pipeline & Blogger Fixes
1. **Blogger Theme `Blog1` Rendering Fix (`blogger_theme/kora_pro_blogger_theme.xml`):**
   - Root cause verified on live URL (`2026/12/blog-post.html`): `<div class='no-items section' id='main_blog'></div>` renders empty even though `Blog1` is registered in `main_blog`.
   - Fix `b:version='2'` / widget attributes (`visible='true'`, explicit `<b:if cond='data:view.isSingleItem'>` wrapping the article card inside `Blog1` so homepage stays the schedule hub while single posts ALWAYS render `<data:post.title/>` and `<data:post.body/>`).
   - Add explicit dark-mode CSS overrides for `.article-post-body` (light text `#e2e8f0` on dark surface, forcing readable contrast even on older posts that hardcoded `color: #1e293b`).
   - Update `src/live_score/domain/article_generator.py` to emit theme-aware CSS classes instead of hardcoded dark inline text colors.
2. **Real-Fixture Guard & Reliable Data Layer (`scripts/auto_blogger_publisher.py`, `src/live_score/api/fixtures.py`):**
   - Add an explicit `is_demo` / `DEMO_MATCH_IDS` blocklist (`match_clasico`, `match_liverpool_city`, or any fixture tagged fallback/demo) so demo fixtures are **never** eligible for Blogger, Facebook, Reels, or Telegram publishing.
   - Add ESPN Hidden API (`site.api.espn.com`) + FotMob public endpoints as resilient, zero-key data sources when the primary scraper returns empty, preventing multi-day stalls (like Dec 1–2).
3. **Smart Timing Windows, Official Lineup Gate & Anti-Burst Pacing (`scripts/auto_facebook_publisher.py`, `scripts/auto_facebook_reels_publisher.py`, `scripts/auto_blogger_publisher.py`):**
   - **Pre-match + Official Lineup Gate (`T-75m` to `T-10m` before kickoff):**
     - On each 20-minute cron tick, fetch live rosters from ESPN Soccer Summary (`site.api.espn.com/.../summary?event={id}`, with FotMob `matchDetails` fallback).
     - The moment **both teams have 11 confirmed starters (`confirmed == True`)**, immediately publish:
       1. **Facebook Official Lineup Post (`match:{id}:pre_match:{date}`):** 4:5 broadcast-grade Starting XI graphic (`التشكيلة الرسمية`) displaying both formations (`4-3-3` vs `4-2-3-1`), GK/DEF/MID/FWD lines with jersey numbers, and a lineup-debate caption hook.
       2. **Blogger Match Article (Publish or Live-Update):** Embed the confirmed Starting XI HTML tables/pitch breakdown directly in the post, update the visible "آخر تحديث: التشكيلة الرسمية" badge, and bump `dateModified` in JSON-LD to trigger Google Discover freshness.
     - **Safe Fallback (`T-25m` to `T-10m`):** If a match is within 25 minutes of kickoff and neither ESPN nor FotMob has published confirmed starters yet, publish the standard pre-match prediction duel without faking an "Official" lineup badge.
   - **Post-match window:** Fire only when `status == "FINISHED"` and within 4 hours of full-time (prevents re-dumping stale yesterday matches).
   - **Per-run rate cap:** Max **1 photo post + 1 Reel per cron run** (with a minimum 45-minute cooldown between Page posts recorded in `published_facebook.json`, except confirmed Official Lineups for top-tier matches which can bypass the cooldown by up to 1 extra slot so breaking lineups are never delayed past kickoff).

### Pillar 2: Clean Facebook Growth Engine (Followers & Meta CMP)
1. **Strict Clean-Page Sanitizer (`src/live_score/domain/facebook_caption.py`):**
   - Remove all "بث مباشر / مشاهدة البث / يلا شوت / سيرفرات" phrasing from Facebook captions, posters, Reels, and first comments.
   - **Reels = 100% link-free** (no outbound URL in caption or first comment) to maximize Meta's non-follower Reels distribution.
   - **Photo Posts = Editorial First Comment Only** (link to the clean Match Center / Stats analysis article on Blogger, only when the Blogger article URL is verified live).
2. **High-Conversion Content Formats (4:5 Vertical `1080×1350` Posters + Debate Copy):**
   - **Pre-Match Prediction Duel:** Star-vs-star player cutouts, Cairo/Mecca kickoff time, competition badge, and a 2-second comment trigger (*"توقع النتيجة الصح في كومنت 👇 — وهنثبت تعليق أول واحد يجيبها صح!"*).
   - **Instant Full-Time Reaction Card:** Bold final score, goal scorers, key match stat (possession/shots), and a polarizing debate question (*"هل استحق الفوز أم الحظ أنقذه؟"*).
   - **Quiet-Day Evergreen Engine (NEW):** When fewer than 2 high-tier matches exist today, automatically publish 1–2 high-engagement evergreen graphics fetched from live standings/scorers APIs:
     - *League Standings Race Card* (Saudi Pro League / EPL / La Liga / Egyptian League top 6).
     - *Star Comparison Card* (Top 2 scorers or rival stars side-by-side).
3. **Dynamic Arabic Copy Engine (LLM with Template Fallback):**
   - Optional free-tier LLM integration (`GEMINI_API_KEY` or `GROQ_API_KEY` via GitHub Secrets — my call as builder default, zero cost) to generate fresh, authentic Arabic football hooks and original Blogger match analysis paragraphs.
   - Automatic fallback to a rich multi-variant template pool if no API key is configured or rate-limited.

### Pillar 3: Premium Remotion Reels Upgrade (`video_reels/src/MatchReel.tsx`, `src/live_score/domain/facebook_reel_script.py`)
- **20–30s Retention Structure:**
  - **0:00–0:03 Hook:** High-contrast shock headline / score reveal + punchy audio hook (zero generic intros).
  - **0:03–0:18 Body:** Smooth Ken Burns motion on FotMob/FPL player cutouts, animated stat comparison bars, and kinetic word-by-word Arabic captions positioned in Facebook's safe center zone (above caption/like chrome).
  - **0:18–0:25 Follow CTA + Loop:** Visual "تابع كورة لايف 🔔" end-card tied to a concrete reason (*"تابع الصفحة عشان نتيجة وتقييمات الماتش توصلّك لحظة بلحظة"*).
- **Audio Polish:** Edge-TTS (`ar-EG-ShakirNeural` / `ar-SA-HamedNeural`) with energetic `+10%` rate, ducked royalty-free stadium/percussion bed, and subtle transition SFX.

### Pillar 4: Upgraded Blogger Post Content, In-Post Adsterra Max-CPM Architecture & Owned Funnel
1. **GCC-Weighted Match Priority (`scripts/auto_blogger_publisher.py`):**
   - Boost `دوري روشن السعودي` (Saudi Pro League) and GCC top clubs (`الهلال`, `النصر`, `الاتحاد`, `الأهلي السعودي`) into the top priority tier alongside UCL/EPL/La Liga to lift blended MENA CPM/RPM 3x–5x.
2. **Premium Upgraded Blogger Post Content (`src/live_score/domain/article_generator.py`):**
   - Replace plain text/hardcoded-dark HTML with a **Broadcast-Grade Dark-Theme Match Center Article** designed for 45–90s mobile dwell time, SEO, and Google Discover:
     - **Match Hero Scoreboard Card:** Team crests, competition badge, live/kickoff status pill, and multi-timezone kickoff strip (Mecca, Cairo, GMT).
     - **Quick Match Facts Grid:** Stadium, TV channels (`beIN SPORTS` / `SSC`), commentator, referee/round.
     - **Star-Player Duel & Tactical Keys:** FotMob/FPL star player cutouts side-by-side + original Arabic tactical breakdown (LLM-generated via optional free Gemini/Groq key with rich multi-variant template fallback).
     - **Probable Lineups / Match Stats & Standings Context:** Structured formation/key-players section (pre-match) or goal timeline + possession/shots stat bars (post-match), plus current league table context.
     - **Interactive Matchday FAQ Accordion + JSON-LD (`SportsEvent` + `FAQPage`):** Targets high-volume Arabic long-tail queries (`موعد مباراة...`, `القنوات الناقلة...`, `تشكيلة...`).
     - **Related Today's Matches Cards:** Internal links to 3–4 other today's match articles to multiply pages/session and ad impressions per visitor.
   - Auto-ping `scripts/indexnow_ping.py` + sitemap immediately after publish.
3. **In-Post Adsterra Max-CPM Architecture (`blogger_theme/kora_pro_blogger_theme.xml` + `article_generator.py`):**
   - Add **3 dedicated high-viewability ad zones directly inside every single Blogger post** (currently single posts have 0 in-article ad slots), all guarded by `isSearchCrawler()` so Googlebot sees clean editorial HTML:
     - **In-Post Slot 1 (Post-Hero Hot Zone):** Responsive 300×250 / 320×100 Adsterra banner placed right beneath the Match Hero Scoreboard Card.
     - **In-Post Slot 2 (Mid-Article Native Zone):** Adsterra Native Banner injected between Tactical Keys and Lineups/Stats, lazy-loaded via `IntersectionObserver` (`rootMargin: '250px'`) so Adsterra only records **viewable** impressions (directly lifting eCPM).
     - **In-Post Slot 3 (Bottom Action & Smartlink Zone):** Contextual high-intent CTA buttons (e.g., Alternative HD Server / Live Match Center Stats) backed by Adsterra Smartlink in a new tab + bottom Native Banner above Related Matches.
   - **Global High-CPM Layer:** Keep Adsterra **Social Bar** (sports/match-alert style, iOS & anti-adblock friendly) and **frequency-capped Popunder** (1 per 25 min on intentional click only, never on crawlers).
   - **Long-Term AdSense Upgrade Path:** Keep clean semantic HTML, Arabic Privacy/About/Contact pages, and crawler-safe ad gating so the site can switch seamlessly to Google AdSense (or AdSense + Social Bar hybrid) once a ~$10/yr custom domain and 25+ indexed articles are live.
4. **Owned Telegram Alert Funnel (`scripts/auto_telegram_publisher.py`):**
   - Wire into `sync_and_publish.yml` (gated on `TELEGRAM_BOT_TOKEN` & `TELEGRAM_CHAT_ID` secrets) to push instant match-center links and kickoff alerts to an owned audience without risking Facebook Page reach or monetization.

### Pillar 5: SEO, AEO & GEO Search Discovery Engine (`article_generator.py`, `kora_pro_blogger_theme.xml`, `auto_blogger_publisher.py`)
1. **AEO (Answer Engine Optimization — Featured Snippets & Google AI Overviews):**
   - Inject a **40–60 word MSA Direct-Answer Summary Box (`.aeo-answer-box`)** at the top of every match post answering *Who, When (Mecca/Cairo/GMT), Stadium, and TV Channel*.
   - Structure every article with natural Arabic question `<h2>` headings (`متى موعد مباراة...؟`, `ما هي القنوات الناقلة...؟`, `ما هي التشكيلة المتوقعة...؟`) followed by clean semantic `<table>` / `<ul>` blocks.
2. **GEO (Generative Engine Optimization — ChatGPT Search, Perplexity, Gemini):**
   - Embed **verifiable empirical match data** (league standings rank/points, top scorers, post-match goal minutes & stats) plus explicit visible "آخر تحديث" timestamps so AI retrieval engines prioritize and cite Kora Live.
   - Ensure server-rendered HTML parity (via the `Blog1` fix) and provide a Blogger `robots.txt` template allowing `Googlebot`, `GPTBot`, `PerplexityBot`, `ClaudeBot`, and `Google-Extended` with `/sitemap.xml`.
3. **Unified `@graph` JSON-LD Schema:**
   - Emit a single validated JSON-LD `@graph` per post combining `NewsArticle` (with `speakable` selectors on `.post-title` & `.aeo-answer-box`), `SportsEvent` + `BroadcastEvent` (ISO 8601 `startDate` with timezone), `FAQPage` (1:1 with visible FAQ accordion), and `BreadcrumbList`.
4. **Google Discover & Internal Linking Hygiene:**
   - Attach a crisp `1200×675` high-contrast match hero graphic (via Playwright or CDN) with explicit dimensions (`width`/`height`, zero CLS) and `max-image-preview:large`.
   - Render a "مباريات اليوم الأخرى" internal-link mesh at the bottom of every post and auto-run `scripts/indexnow_ping.py` after each Blogger publish.

---

## 6. Verification & Success Metrics

- **Automated Verification:** Full `pytest` suite covering demo-match rejection, anti-burst cooldown/pacing, clean-page sanitizer (zero piracy keywords on FB), Blogger theme `Blog1` rendering checks, and Remotion props/caption generation.
- **Live Verification:** Confirm `kora-live-to.blogspot.com` single-post URLs render full visible Arabic articles and Google Search Console URL Inspection shows rendered text.
- **Target KPIs (30–60 Days):**
  - Blogger: 100% of published posts visibly rendered & indexed; daily views growing from 8 → 500+/day.
  - Facebook: Consistent 2–4 clean posts/Reels per day (zero demo leaks, zero bursts); follower conversion rising from 0% → 2%–5% of engaged viewers; zero monetization policy warnings.
  - Revenue: Blended RPM moving from $0.025 → $1.00–$3.50+ via GCC weighting, higher viewability, and AdSense/Meta CMP readiness.

---

## 7. What's Left to the Builder (Implementation Plan Scope)

- Exact file-by-file implementation tasks, unit tests, and rollout order (Phase 1: Emergency Blogger + Demo-Guard + Pacing fixes; Phase 2: Clean FB 4:5 Posters + Quiet-Day Evergreen + LLM Copy; Phase 3: Remotion Reels Retention Upgrade; Phase 4: GCC-Weighted SEO Match Centers + Telegram Funnel + Workflow Wiring).
- Builder chooses exact CSS tokens, SVG layout coordinates, and ESPN/FotMob response field mappings while honoring all constraints above.
