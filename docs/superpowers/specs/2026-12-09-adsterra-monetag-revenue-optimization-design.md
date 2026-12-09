# Design Spec: Approach B Revenue Optimization (Adsterra Winners + Monetag Stack)

**Date:** 2026-12-09
**Status:** Approved (User selected **Approach B**)
**Related Research:** [2026-12-09-adsterra-monetag-revenue-optimization-research.md](../../research/2026-12-09-adsterra-monetag-revenue-optimization-research.md)

---

## 1. Intent & Goals
Maximize mobile and Facebook In-App Browser ad revenue and click yield across `kora-stream-cinema.pages.dev` and `modaraj360.blogspot.com` by:
1. Boosting proven Adsterra profit/click winners (`Popunder_1` at `$1.082 CPM`, `SocialBar_1` at `29.2% CTR`, and `Smartlink` at `$0.191–$0.428 CPM`).
2. Removing all dead 0%-CTR display banners (`300x250`, `468x60`, `728x90`, `160x600`, `160x300`, `NativeBanner`, and the 4× duplicate `320x50` mounts).
3. Replacing dead slots with Monetag high-CTR formats (`Vignette Banner`, `Push Notifications`, `In-Page Push`, and `Direct Link`) plus a 10-minute frequency-capped 1-click Pre-Play / Server-Switch Direct Link gate.

## 2. Non-Goals & Anti-Goals
- **No SEO Regression on Blogger:** All Monetag and Adsterra scripts on `modaraj360.blogspot.com` remain behind `window.__koraIsCrawler`.
- **No Indexing Leak on Stream Cinema:** `<meta name="robots" content="noindex, nofollow, noarchive" />` remains untouched in `frontend/index.html`.
- **No Double-Popunder Clash:** Monetag MultiTag is NOT used; Adsterra `Popunder_1` remains the sole popunder.
- **No Duplicate Push Handlers:** Unused placeholder `push` / `notificationclick` listeners in `frontend/public/sw.js` are removed so Monetag's service worker runs cleanly.

## 3. Approaches Considered
- **Approach A (Clean Kill + Soft Gate):** 15-min cap, Monetag + Adsterra rotation on channel zap / backup server only, no player overlay.
- **Approach B (Selected — Maximum Matchday RPM):** 10-min cap on `Popunder_1` + 400ms pre-load; remove all dead 0%-CTR display banners; wire all Monetag zones (`12459637`, `12459643`, `https://uplcm.com/4/12459750` on `pages.dev`; `12459646`, `12459645`, `https://uplcm.com/4/12459753` on `blogspot.com`); 1-click Pre-Play Gate Overlay (`stream-play-gate`) + server-switch / channel-zap trigger capped at once per 10 minutes rotating 50/50 between Monetag Direct Link and Adsterra Smartlink.
- **Approach C (Conservative):** 4 Monetag zones only, no gate or banner replacement.

## 4. Architecture & Zone Mapping

### `kora-stream-cinema.pages.dev`
- `frontend/index.html`: `<meta name="monetag" content="ffdb1a663b0e29010246e46885e24543" />`, Adsterra `Popunder_1` (`POP_CAP_MS = 10 * 60 * 1000`, `setTimeout(loadPopunderOnce, 400)`), Adsterra `SocialBar_1`, Monetag Push (`tag.min.js?z=12459637`), Monetag Vignette (`zone='12459643'`).
- `frontend/public/sw.js`: Monetag SW (`domain: "5gvci.com"`, `zoneId: 12459637`, `importScripts("https://5gvci.com/act/files/service-worker.min.js?r=sw")`) + network-first cache skipping `/sw.js`.
- `frontend/src/components/AdsterraCinemaAds.jsx`, `App.jsx`, `MatchDetailHybrid.jsx`, `StreamPlayerContainer.jsx`:
  - Dead banner components return `null` and are removed from `App.jsx` & `MatchDetailHybrid.jsx`.
  - `SmartlinkVipButton`, `MidMatchDirectLinkStrip`, and `VipServerLink` use `https://uplcm.com/4/12459750` + `https://budgetezy.org/4/650d3c460151fee926ac4c54a92c2f8a`.
  - `triggerDirectLinkGate()` rotates 50/50 with a 10-minute `localStorage` cap (`kora_cinema_smartlink_gate_last`) on `stream-play-gate`, server pill switches, and `ChannelZapBar` clicks.

### `modaraj360.blogspot.com`
- `scripts/build_modern_blogger_theme.py` → `blogger_theme/kora_pro_blogger_theme.xml`:
  - `<meta name="monetag" content="623d44b4b6c0923299ca0f6b137c55cf"/>` + Umami (`44fd4a83-e936-4d21-a31a-bf548b9f9cc7`).
  - Crawler-guarded `loadHumanHeadAds()`: Adsterra `SocialBar_1`, Adsterra `Popunder_1` (`10 * 60 * 1000` cap), Monetag Vignette (`zone='12459646'`), Monetag In-Page Push (`zone='12459645'`).
  - Removed dead `160x600`/`160x300` sidebars, `728x90`/`468x60`/`320x50`/`300x250` iframe banners, and `NativeBanner` iframe scripts; replaced with high-CTR `Monetag Direct Link` (`https://uplcm.com/4/12459753`) + `Adsterra Smartlink` (`https://budgetezy.org/4/989f99dfd43aed4e0eeaf0e91ce40a5b`) dual action cards (lazy-rendered in posts via `IntersectionObserver` behind `window.__koraIsCrawler`).
