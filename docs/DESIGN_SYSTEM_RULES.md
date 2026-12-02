# Kora Live — Design System Rules & Figma MCP Integration Guide

**Repository:** `kora-live-stream-cinema`  
**Brand Aesthetic:** Cyber-Stadium Broadcast Sports (Dark-First, RTL Arabic, High-Contrast Emerald & Broadcast Gold)  
**Target Surfaces:** Blogger Match Center Theme & Posts, Facebook 4:5 Feed Posters (`1080×1350`), Facebook 9:16 Remotion Reels (`1080×1920`).

---

## 1. Token Definitions

Tokens are currently distributed across 3 surfaces and should be unified into a single **Figma Variables Collection (`Kora Live / Cyber-Stadium`)**:

| Category | Token Name | Value | Current Source |
| :--- | :--- | :--- | :--- |
| **Canvas / BG** | `--bg-canvas` | `#050811` / `#04070f` | `facebook_poster.py`, `build_modern_blogger_theme.py` |
| **Surface** | `--bg-surface` | `rgba(15, 23, 42, 0.85)` / `#0f172a` | `kora_pro_blogger_theme.xml`, `facebook_poster.py` |
| **Surface Elevated** | `--bg-elevated` | `#1e293b` | `article_generator.py` |
| **Brand Emerald** | `--accent-emerald` | `#10b981` (Bright: `#34d399`, Neon: `#00e676`) | All 3 surfaces (`MatchReel.tsx`, `facebook_poster.py`, Blogger) |
| **Away / Broadcast Cyan** | `--accent-cyan` | `#38bdf8` / `#06b6d4` | `facebook_poster.py` (away glow & badges) |
| **Broadcast Gold** | `--accent-gold` | `#f59e0b` / `#fbbf24` | `MatchReel.tsx` (particles, trophies, highlights) |
| **Live Alert Red** | `--accent-red` | `#ef4444` | Blogger live pills & sticky bar |
| **Text Primary** | `--text-white` | `#f8fafc` / `#ffffff` | All dark surfaces |
| **Text Secondary** | `--text-silver` | `#e2e8f0` / `#cbd5e1` | Post bodies & metadata |
| **Text Muted** | `--text-muted` | `#94a3b8` | Sub-labels & positions |
| **Border Subtle** | `--border-subtle` | `rgba(148, 163, 184, 0.22)` | Cards & lineup columns |
| **Arabic Display/Body** | `--font-ar` | `'Cairo', system-ui, sans-serif` (600–900) | Google Fonts in `facebook_poster.py` & `MatchReel.tsx` |
| **Score / Numeric Display** | `--font-num` | `'Chakra Petch', monospace` (700–800) | Scoreboards, kickoff times, jersey numbers |
| **Radii** | `--radius-card / pill` | `16px–28px` / `999px` | Match cards, formation pills, CTA badges |

**Token Transformation System:** None yet — CSS variables live inline inside `scripts/build_modern_blogger_theme.py`, inline `<style>` blocks in `src/live_score/domain/facebook_poster.py`, and inline React `style={{}}` objects in `video_reels/src/MatchReel.tsx`. Unifying via a shared JSON token file (`design/tokens.json`) synced with Figma Variables will keep all 3 surfaces identical.

---

## 2. Component Library & Architecture

There is no Storybook; components are organized by output surface:

1. **Facebook Feed Posters (`src/live_score/domain/facebook_poster.py`):**
   - `build_match_poster_html()` — `1200×1200` (upgrading to `1080×1350` 4:5) Cyber-Stadium VS / Post-Match Result card with FotMob player cutouts.
   - `build_official_lineup_poster_html()` — `1080×1350` 4:5 dual-column Starting XI card (`التشكيلة الرسمية`).
   - `build_daily_schedule_poster_html()` & `build_daily_results_poster_html()` — Daily slate & results summary cards.
   - `build_quiet_day_evergreen_poster_html()` — `1080×1350` 4:5 Standings / Debate card.
   - Rendered via Headless Chrome/Edge (`render_poster_png()` with `--force-device-scale-factor=1`).
2. **Facebook Reels (`video_reels/src/MatchReel.tsx`):**
   - React + Remotion 4 (`1080×1920`, 30fps, H.264/AAC): `PerspectivePitch`, particle emitter, 4-scene match choreography, kinetic captions (`video_reels/src/captions.ts`), Edge-TTS audio + stadium bed.
3. **Blogger Theme & Match Center Articles (`scripts/build_modern_blogger_theme.py`, `src/live_score/domain/article_generator.py`):**
   - Blogger v3 XML (`b:layoutsVersion='3'`, `b:defaultwidgetversion='2'`, `Blog1` `version='2'`).
   - Match Hero Scoreboard Card, `.aeo-answer-box` (40–60 word MSA summary), Quick Match Facts Table, Confirmed Lineups Table, Interactive FAQ `<details>` Accordion, POTM Poll, 3 lazy-loaded In-Post Adsterra slots, Related Matches mesh.

---

## 3. Frameworks, Libraries & Build System

- **Backend / Poster / Article Generation:** Python 3.12 (`requests`, `edge-tts`, `pytest`), Headless Chrome/Edge CLI for HTML-to-PNG poster rendering.
- **Video Reels:** React `18.3.1`, Remotion `4.0.280`, TypeScript `5.7.2` (`video_reels/package.json`).
- **Frontend (Cloudflare Pages):** Vite + React (`frontend/`).
- **CI/CD:** GitHub Actions (`.github/workflows/sync_and_publish.yml`) running every 20 minutes.

---

## 4. Asset Management & Optimization

- **Team Crests:** Loaded dynamically from ESPN CDN (`https://a.espncdn.com/i/teamlogos/soccer/500/{id}.png`) with Flaticon fallback (`FALLBACK_LOGO_URL`).
- **Star Player Cutouts:** Fetched dynamically as transparent PNGs from FotMob (`https://images.fotmob.com/image_resources/playerimages/{pid}.png`) via `fetch_club_star_player()`.
- **Local Static Assets:**
  - `assets/facebook/stadium_backdrop.jpg` — blurred/color-graded stadium backdrop for posters.
  - `video_reels/public/stadium_bed.wav` — ambient stadium audio bed for Remotion Reels.
- **Optimization:** Hero images in Blogger use explicit `width`/`height` + `loading="eager"` (zero CLS); below-fold images & Adsterra mid/top slots use `loading="lazy"` + `IntersectionObserver`.

---

## 5. Icon System

- Currently uses **Unicode sports emojis** (`⚽`, `🏆`, `📋`, `🔥`, `📺`, `⏰`, `🔔`) and inline SVG noise/pitch overlays.
- **Upgrade Path via Figma:** Replace generic emojis in broadcast headers, stat badges, and lineup cards with crisp, uniform **inline SVG broadcast icons** exported from Figma (`24×24`, `strokeWidth: 2`).

---

## 6. Styling Approach & Responsive Rules

- **Blogger Theme:** Global `<b:skin>` CSS with CSS custom properties (`:root` dark default + `body.light-theme` override), RTL (`dir='rtl' lang='ar'`), mobile-first breakpoint at `640px` and `768px`.
- **Facebook Posters:** Fixed-canvas print-style CSS (`1080×1350` 4:5 vertical for maximum mobile feed real estate, `1200×1200` legacy square).
- **Remotion Reels:** Inline React `CSSProperties` on `1080×1920` `AbsoluteFill` canvas, with **safe-zone padding** (top `180px`, bottom `340px`, right `120px`) to stay clear of Facebook Reels UI overlays.

---

## 7. Project Structure

```text
kora-live-stream-cinema/
├── blogger_theme/           # Generated Blogger v3 XML + preview HTML
├── design/                  # Design tokens & Figma sync assets
├── docs/                    # Research, specs, plans, DESIGN_SYSTEM_RULES.md
├── scripts/                 # Theme generator & automated publishers (Blogger, FB, Reels, Telegram)
├── src/live_score/domain/   # article_generator.py, facebook_poster.py, facebook_caption.py, facebook_reel_script.py, lineup_fetcher.py
├── video_reels/             # Remotion 4 React/TS 9:16 Reel templates
└── tests/                   # 284+ pytest tests + Remotion caption tests
```
