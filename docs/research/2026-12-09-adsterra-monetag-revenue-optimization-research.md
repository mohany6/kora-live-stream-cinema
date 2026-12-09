# Adsterra & Monetag Revenue Optimization Research (Modaraj 360)

**Date:** 2026-12-09
**Scope:** `kora-stream-cinema.pages.dev` (Stream Cinema SPA) & `modaraj360.blogspot.com` (Blogger Hub)

---

## 1. Adsterra 7-CSV Performance Audit

Across the 7 exported Adsterra CSV reports (`stats.csv` through `stats_(6).csv`), total revenue was **$1.28 across 9,870 impressions**.

### 1.1 Domain & Traffic Split
- `kora-stream-cinema.pages.dev`: **9,704 impressions (98.3%)**, 304 clicks, **3.133% CTR**, **$0.129 CPM**, **$1.25 revenue (97.7%)**.
- `kora-live-to.blogspot.com`: 82 impressions, 4 clicks, 4.878% CTR, $0.241 CPM, $0.02 revenue.
- `modaraj360.blogspot.com`: 56 impressions, 4 clicks, 7.143% CTR, $0.019 CPM, $0.00 revenue.
- `smart-link-3562839`: 28 impressions, $0.207 CPM, $0.01 revenue.

### 1.2 Device, OS, Browser & GEO Breakdown
- **Device Format:** Mobile = 8,756 imp, 306 clicks (3.495% CTR), **$0.144 CPM**, **$1.26**; Desktop = 1,020 imp, 4 clicks (0.392% CTR), **$0.005 CPM**, **$0.01**; Tablet = 94 imp, 2 clicks, $0.01.
- **Operating System:** Android = 7,006 imp, 261 clicks, **$0.160 CPM**, **$1.12**; iOS = 1,848 imp, 47 clicks, **$0.080 CPM**, **$0.15**; Windows = 1,015 imp, 4 clicks, $0.005 CPM, $0.01.
- **Browser:** **Facebook In-App Browser** = **6,515 impressions (66.0%)**, 231 clicks (3.546% CTR), **$0.161 CPM**, **$1.05 (82.0% of total revenue)**; Chrome Mobile = 2,095 imp, 73 clicks, $0.096 CPM, $0.20; Chrome Desktop = 1,030 imp, 4 clicks, $0.005 CPM, $0.00.
- **Top Revenue GEOs:** Algeria ($0.54, $0.350 CPM, 1,548 imp), Iraq ($0.29, $0.100 CPM, 2,854 imp), Morocco ($0.12, $0.191 CPM, 642 imp), Egypt ($0.06, $0.028 CPM, 2,054 imp), Jordan ($0.04, $0.157 CPM), Mauritania ($0.02, $0.189 CPM), Saudi Arabia ($0.01, $0.162 CPM), Germany ($0.01, $0.575 CPM).

### 1.3 Placement-Level Profit & Click Diagnosis (`kora-stream-cinema.pages.dev`)
| Placement | Impressions | Clicks | CTR | CPM | Revenue | Diagnosis |
|---|---:|---:|---:|---:|---:|---|
| `Popunder_1` (`32569178`) | 862 | N/A | — | **$1.082** | **$0.93 (74%)** | #1 revenue driver; pre-load at 400ms instead of 3,000ms so FB IAB fast taps don't miss it. |
| `SocialBar_1` (`32569181`) | 1,024 | **299** | **29.199%** | **$0.122** | **$0.13 (10%)** | #1 click driver; keep active. |
| `Smartlink_1` (`32569180`) / `Smartlink_2` | 3 *(26 on Blogger)* | N/A | — | **$0.191–$0.428** | $0.00–$0.01 | High CPM, severely under-exposed below player + `StreamPlayerContainer.jsx` pointed to an old hash. |
| `320x50_1` (`32569182`) | **4,838** | 4 | 0.083% | $0.031 | $0.15 | Mounted **4 times** on mobile (`TopResponsiveBanner`, `PrePlayerBanner`, `BottomTabsBanner`, `StickyMobileBanner`), triggering duplicate-code CPM suppression. |
| `NativeBanner_1` (`32569179`) | 913 | 1 | 0.110% | $0.017 | $0.02 | Low CTR & low CPM; replace with high-intent Direct Link CTAs. |
| `300x250_1` (`32569205`) | 942 | **0** | **0.0%** | $0.007 | $0.01 | Dead 0%-CTR unit; remove. |
| `468x60_1` (`32569204`) | 454 | **0** | **0.0%** | $0.004 | $0.00 | Dead 0%-CTR unit; remove. |
| `728x90_1` (`32569183`) | 395 | **0** | **0.0%** | $0.008 | $0.00 | Dead 0%-CTR unit; remove. |
| `160x600_1` + `160x300_1` | 273 | **0** | **0.0%** | $0.040 | $0.02 | Dead 0%-CTR desktop rails; remove. |

---

## 2. Primary-Source Platform Findings (Adsterra & Monetag)

1. **Adsterra Duplicate-Code Warning (`adsterra.com`):** Pasting the same ad zone code multiple times on a single page causes reporting distortion and depresses eCPM. Killing the 4× duplicate `320x50` mounts and all 0%-CTR display banners eliminates wasted ad requests and improves mobile Core Web Vitals.
2. **Adsterra Popunder on Mobile Streaming (`adsterra.com`):** Popunders deliver the highest CPM (`$1.082` in our CSV) when armed early and triggered on first player interaction rather than delayed by 3 seconds. Reducing the script load delay from `3000ms` to `400ms` prevents missing fast first taps inside Facebook's In-App Browser.
3. **Classic Web Push vs. In-Page Push & Vignette in WebViews (`monetag.com`):** Classic Push Notifications (`tag.min.js?z=12459637` + `/sw.js`) require native Push API permissions, which iOS WebViews and Facebook's In-App Browser block. Classic Push monetizes the ~21% Chrome Mobile Android visitors passively, while **Monetag Vignette Banner** (up to 60%+ higher CTR than static banners), **In-Page Push** (HTML/JS overlay requiring no opt-in), and **Direct Link (SmartLink)** work 100% inside Facebook In-App Browser and iOS WebViews.
4. **Blogger SEO & Crawler Guard (`modaraj360.blogspot.com`):** All Monetag and Adsterra scripts on Blogger must stay behind `window.__koraIsCrawler` and `loadHumanHeadAds()` / `IntersectionObserver` so Googlebot, InspectionTool, and AI crawlers see clean, fast HTML without ad interference, while `kora-stream-cinema.pages.dev` preserves `<meta name="robots" content="noindex, nofollow, noarchive" />`.
