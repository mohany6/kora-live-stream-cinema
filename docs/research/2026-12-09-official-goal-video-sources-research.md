# Official Goal & Match Highlights Video Sources Research

- **Date:** 2026-12-09
- **Platform:** مدرج 360 — Modaraj 360 (`https://modaraj360.blogspot.com/` & `https://kora-stream-cinema.pages.dev/`)
- **Goal:** Source 100% legal, copyright-safe, zero-cost, Google Discover & Adsterra-friendly official goal and highlight videos for live/finished football matches.

---

## 1. Primary Sources Tested & Empirical Findings

### A. Official YouTube Channels via Atom RSS (`https://www.youtube.com/feeds/videos.xml?channel_id=<CID>`)
- **Primary Source:** YouTube Atom RSS Feeds (unauthenticated, zero API quota cost, zero API key required, returns latest 15 videos per channel with `yt:videoId`, `title`, `published`, and thumbnail).
- **Embed Verification Method:** Tested `https://www.youtube.com/watch?v=<videoId>` for `"playableInEmbed":true|false` across 14 official league, broadcaster, and club channels on `2026-12-09`.

| Handle | Channel ID | Scope / Language | `playableInEmbed` | Recommended Rendering |
| :--- | :--- | :--- | :---: | :--- |
| `@UEFA` | `UCyGa1YEx9ST66rYrJTGIKOw` | UEFA Champions League / Europa (EN) | `true` | Playable `<iframe>` + `VideoObject` |
| `@LaLiga` | `UCTv-XvfzLX3i4IGWAm4sbmA` | La Liga EA Sports (ES/EN) | `true` | Playable `<iframe>` + `VideoObject` |
| `@seriea` | `UCBJeMCIeLQos7wacox4hmLQ` | Serie A (EN/IT) | `true` | Playable `<iframe>` + `VideoObject` |
| `@bundesliga` | `UC6UL29enLNe4mqwTfAyeNuw` | Bundesliga (EN) | `true` | Playable `<iframe>` + `VideoObject` |
| `@Ligue1` | `UCQsH5XtIc9hONE1BQjucM0g` | Ligue 1 (FR/EN) | `true` | Playable `<iframe>` + `VideoObject` |
| `@FCBarcelona` | `UC14UlmYlSNiQCBe9Eookf_A` | FC Barcelona Official | `true` | Playable `<iframe>` + `VideoObject` |
| `@realmadrid` | `UCWV3obpZVGgJ3j9FVhEjF2Q` | Real Madrid Official | `true` | Playable `<iframe>` + `VideoObject` |
| `@mancity` | `UCkzCjdRMrW2vXLx8mvPVLdQ` | Manchester City Official | `true` | Playable `<iframe>` + `VideoObject` |
| `@Arsenal` | `UCpryVRk_VDudG8SHXgWcG0w` | Arsenal Official | `true` | Playable `<iframe>` + `VideoObject` |
| `@LiverpoolFC` | `UC9LQwHZoucFT94I2h6JOcjw` | Liverpool FC Official | `true` | Playable `<iframe>` + `VideoObject` |
| `@fcbayern` | `UCZkcxFIsqW5htimoUQKA0iA` | FC Bayern Munich Official | `true` | Playable `<iframe>` + `VideoObject` |
| `@thmanyahsports` | `UCj-2hfXdYPPNcLqcBeW3y8g` | Saudi Pro League / Arabic Highlights | `true` | Playable `<iframe>` + `VideoObject` |
| `@SPL_EN` | `UCDuG5AfFTqdL0oh8Whnusxg` | Saudi Pro League (EN) | `true` | Playable `<iframe>` + `VideoObject` |
| **`@beINSPORTS`** | **`UCJUCcJUeh0Cz2xyKwkw5Q1w`** | **UCL & Major Leagues (Arabic)** | **`false`** | **Outbound Official Preview Card ONLY (No `<iframe>`, No `VideoObject`)** |

> **Critical Finding (`@beINSPORTS`):** While `@beINSPORTS` publishes fast Arabic UCL/league highlight packages, its `playableInEmbed` flag is `false`. Embedding it in an `<iframe>` produces a broken black player (*Playback on other websites has been disabled*). Therefore, `@beINSPORTS` videos are surfaced strictly as clickable **Official Highlight Preview Cards** (HD thumbnail + Arabic title + direct link to YouTube).

---

### B. ScoreBat Video API (`https://www.scorebat.com/video-api/`)
- **Primary Source:** ScoreBat Video API documentation & live endpoint check (`2026-12-09`).
- **Findings:**
  - Unauthenticated `https://www.scorebat.com/video-api/v3/` returned `HTTP 200` with 50 items, but all items were frozen demo fixtures dated `2026-04-25`.
  - Authenticated `/video-api/v3/feed/?token=...` requires registration; free tier injects ScoreBat branding and third-party advertisements inside the iframe player, competing with Adsterra monetization.
- **Decision:** Deferred (not needed while 13 official YouTube RSS feeds remain free, ad-clean, and embeddable).

---

### C. Highlightly API (`https://highlightly.net/`) & SportMonks
- **Primary Source:** Official product pages & API plans.
- **Findings:** Highlightly bundles stats + highlights for 950+ leagues, but UEFA Champions League and Big-5 European league coverage requires a paid Pro subscription. SportMonks focuses on match data/xG rather than direct official video embeds.

---

### D. Google Search Central `VideoObject` Structured Data Rules
- **Primary Source:** Google Search Central — Video (`VideoObject`) documentation.
- **Required Rules Applied:**
  1. For YouTube embeds, use `embedUrl` (`https://www.youtube.com/embed/<VIDEO_ID>`), **never** `youtube.com/watch?v=...` and **never** fake `contentUrl`.
  2. Always include `name`, `description`, `thumbnailUrl`, and `uploadDate` (ISO 8601).
  3. **Visibility rule:** Only emit `VideoObject` JSON-LD when an actual playable `<iframe>` is visibly rendered on the page (never for outbound-only preview cards or search-wrapper URLs).

---

## 2. Chosen Architecture (Approach 1 — Free Hybrid Official YouTube RSS Engine)

1. **`src/live_score/domain/highlight_aggregator.py`:** Concurrent YouTube RSS fetcher across all 14 verified official channels, bilingual (Arabic/English) team matching, and embeddability-aware sorting (`highlight_embed_url` populated exclusively from `embeddable=True` sources; `highlight_videos` carries both embeddable + `@beINSPORTS` preview cards).
2. **`scripts/export_static_streams.py` & `scripts/auto_blogger_publisher.py`:** Enrich exported `matches.json` and Blogger match payloads with `highlight_videos`, `highlight_embed_url`, `highlight_thumbnail_url`, and `highlight_published_at`.
3. **`src/live_score/domain/article_generator.py` & `frontend/src/components/MatchDetailHybrid.jsx`:** Render responsive YouTube `<iframe>` + compliant `VideoObject` JSON-LD for embeddable clips, render clean thumbnail preview cards for `@beINSPORTS`, and eliminate broken `listType=search` wrapper iframes.
