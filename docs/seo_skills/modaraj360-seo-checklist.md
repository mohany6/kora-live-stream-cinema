# Modaraj 360 Dual-Channel SEO Skills Checklist (Strictly $0)

Codified from `seo-skills` (`AgriciDaniel/claude-seo`, `everyinfra/seo-skills`) and `SEO Machine` (`TheCraigHewitt/seomachine`) patterns for **Modaraj 360**:

## 1. Site Technical & Google Discover SEO (`modaraj360.blogspot.com`)
- [ ] **Robots & Discover:** `<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1"/>` present on `modaraj360.blogspot.com`.
- [ ] **DMCA Guard (`kora-stream-cinema.pages.dev`):** `frontend/index.html` MUST preserve `<meta name="robots" content="noindex, nofollow, noarchive" />` (link-health + Umami only).
- [ ] **Canonical & Slug:** Clean ASCII slug (`YYYY-MM-DD-topic-slug`) via Blogger API two-step publish; evergreen living URLs for League Standings (`PATCH` in-place via `existing_post_id`).
- [ ] **Structured Data (`@graph` JSON-LD):** Every post includes valid JSON-LD (`NewsArticle` / `SportsEvent` / `ItemList` / `FAQPage`).
- [ ] **Discover Hero Image:** 1200×675 (16:9) or ≥1200px wide high-contrast image with `alt` attribute.
- [ ] **Heading & Word Depth:** Clear `<h2>` / `<h3>` hierarchy, ≥350 words for breaking news / ≥600 words for matchday hubs.
- [ ] **Hub-and-Spoke Internal Linking:** Minimum 2 contextual Arabic internal links per post (News ↔ Match Report ↔ Daily Hub ↔ Evergreen League Standings Table).
- [ ] **0–100 Gate:** `score_article_seo()` ≥ 70/100 and zero `critical_failures` before auto-publishing.

## 2. Facebook Page Search & Feed SEO
- [ ] **First-125-Char Entity Hook:** Primary Arabic club/player/league entities appear in the first 125 characters (above the "See More" fold).
- [ ] **Zero-URL Caption Body:** Never include `http://` or `https://` in the main Facebook post body (`sanitize_clean_facebook_text`).
- [ ] **UTM First Comment:** Place Blogger & Match Center URLs in the **first comment** tagged with `utm_source=facebook&utm_medium=first_comment&utm_campaign=<type>_<YYYYMMDD>`.
- [ ] **Search Hashtags & Debate CTA:** 3–5 exact-match Arabic hashtags + 1 specific question CTA (`؟`).
- [ ] **Anti-Spam Pacing:** Enforce ≥45-min spacing and max 5 breaking-news posts/day; ≥12h cooldown per league for standings posters.
