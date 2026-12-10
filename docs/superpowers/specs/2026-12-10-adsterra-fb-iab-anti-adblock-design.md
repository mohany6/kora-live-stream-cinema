# Design Spec: 100% Adsterra + Facebook In-App Browser Breakout + Lightweight Anti-AdBlock

**Date:** 2026-12-10
**Status:** Approved (User selected **Approach C + Lightweight Anti-AdBlock**)

---

## 1. Intent & Goals
Maximize mobile and Facebook In-App Browser ad yield across `kora-stream-cinema.pages.dev` and `modaraj360.blogspot.com` by:
1. **Removing all Monetag tags & links** (`5gvci.com` Push, `n6wxm.com` Vignette, `nap5k.com` In-Page Push, `<meta name="monetag">`, and `uplcm.com` Direct Links) and consolidating 100% onto proven Adsterra winners (`Popunder_1` at `$1.04 CPM`, `SocialBar_1` at `~29% CTR`, `NativeBanner`, single sticky `320x50`, and Adsterra Smartlinks).
2. **Adding a soft Facebook / Instagram In-App Browser Chrome breakout bar** so Android FB IAB visitors can jump to Chrome in 1 tap (`intent://...#Intent;scheme=https;package=com.android.chrome;end`), restoring `Popunder_1` and fullscreen video compatibility, while iOS FB IAB visitors see a clean 1-line Safari hint.
3. **Adding a lightweight, crawler-safe, two-signal Anti-AdBlock prompt** that nudges desktop/mobile browser ad-blockers without blocking legitimate viewers or triggering false positives inside FB IAB or on slow networks.

## 2. Non-Goals & Anti-Goals
- **No SEO Regression on Blogger:** All ads, FB IAB breakout, and Anti-AdBlock scripts on `modaraj360.blogspot.com` remain behind `window.__koraIsCrawler`.
- **No Indexing Leak on Stream Cinema:** `<meta name="robots" content="noindex, nofollow, noarchive" />` remains untouched in `frontend/index.html`.
- **No Player Overlays or Click-Shields:** Video player iframes remain clean with zero overlays fighting playback.
- **No Forced Redirects:** FB IAB breakout is a dismissible soft top bar, never an automatic redirect.

## 3. Approaches Considered
- **Approach A (Forced Chrome Redirect):** Maximizes popunder capture, but risks spiking bounce rate and triggering Facebook link-quality warnings.
- **Approach B (WebView-Only Adsterra):** Zero friction, but leaves `Popunder_1` blocked inside FB WebView.
- **Approach C (Selected — Hybrid + Lightweight Anti-AdBlock):** Soft 1-tap Chrome breakout bar for FB/IG In-App Browser + 100% Adsterra fallback + lightweight dismissible two-signal Anti-AdBlock prompt.

## 4. Architecture & Changes

### `kora-stream-cinema.pages.dev` (`frontend/`)
- `frontend/index.html`: Remove `<meta name="monetag">`, Monetag Push (`5gvci.com`), and Monetag Vignette (`n6wxm.com`). Keep `SocialBar_1` (with `onerror="window.__adsterraBlocked=true"`), `Popunder_1` (5-min cap, 400ms pre-load), Umami, and `noindex`.
- `frontend/public/sw.js`: Remove Monetag `5gvci.com` `importScripts` and `self.options`/`self.lary`; bump `CACHE_NAME` to `kora-live-v2`.
- `frontend/src/components/AdsterraCinemaAds.jsx`:
  - Remove `MONETAG_CINEMA_DIRECT_LINK`; point `SmartlinkVipButton` and `MidMatchDirectLinkStrip` to `smartlinkUrl` (`budgetezy.org`) and `secondarySmartlinkUrl` (`asiafilm.org`).
  - Add `env(safe-area-inset-bottom)` padding to `StickyMobileBanner`.
  - Export `isFacebookInAppBrowser`, `buildAndroidChromeIntentUrl`, `FacebookInAppBrowserBar`, and `AntiAdblockPrompt`.
- `frontend/src/components/StreamPlayerContainer.jsx`: Point `server-vip-link` and `server-backup-smartlink` to Adsterra Smartlinks.
- `frontend/src/App.jsx`: Mount `FacebookInAppBrowserBar` and `AntiAdblockPrompt`.

### `modaraj360.blogspot.com` (`scripts/build_modern_blogger_theme.py` → `blogger_theme/kora_pro_blogger_theme.xml`)
- Remove `<meta name="monetag">`, Monetag Vignette (`12459646`), Monetag In-Page Push (`12459645`), and `uplcm.com/4/12459753`.
- Point all VIP/Direct Link CTAs and `vipLinks` rotation to `ADSTERRA_BLOGGER_SMARTLINK` (`budgetezy.org/4/989f99dfd43aed4e0eeaf0e91ce40a5b`) and `ADSTERRA_BLOGGER_SECONDARY_SMARTLINK` (`asiafilm.org/4/67d5c06c56eb1c96b2ff42f4dc88412e`).
- Tighten `loadHumanHeadAds()` fallback timer from `3500ms` to `1200ms`, add `sb.onerror = function() { window.__adsterraBlocked = true; };`, and add crawler-guarded `#koraFbIabBar` + `#koraAntiAdblockModal` inside CDATA.
- Add `padding-bottom: max(8px, env(safe-area-inset-bottom));` on `#koraStickyAd`.
