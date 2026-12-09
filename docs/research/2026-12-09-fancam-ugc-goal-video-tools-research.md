# Stadium Fan-Cam & UGC Goal Video Tools Research (Copyright-Safe Reels)

- **Date:** 2026-12-09
- **Platform:** مدرج 360 — Modaraj 360 (`https://modaraj360.blogspot.com/` & `https://kora-stream-cinema.pages.dev/`)
- **Reference Case:** `assets/facebook/27.mp4` (`720x960`, `17s`) — Stadium stands POV footage of Fermín López's goal at Spotify Camp Nou.

---

## 1. Why Fan-Cam POV Clips Outperform Reposted Broadcast Clips (And Where the Risks Are)

1. **Why Broadcast Clips Fail Immediately:** Official TV feeds (`beIN SPORTS`, `UEFA`) are indexed in **Meta Rights Manager** using both audio and visual fingerprinting; re-uploading them to a new Page triggers immediate takedowns or Page deletion.
2. **Why Raw Reposted Fan-Cams Still Carry Risk:**
   - **Creator Copyright & Commercial Agencies:** Original fan-cam videos belong to the supporter who filmed them (or agencies like **ViralHog**, **Newsflare**, or **Storyful** if licensed).
   - **Meta Reels Originality Policy (`Limited Originality of Content`):** Re-uploading third-party TikTok/YouTube Shorts clips verbatim—or with only minor filters/watermarks (`SUPER GOALS HD` + subscribe stickers)—triggers reach throttling and monetization blocks.
   - **Requirement for High Reach & Safety:**
     1. Use **authorized footage** (Creative Commons `CC-BY`, explicit creator permission via DM/reply, or commercial UGC license).
     2. Apply **transformative editing** (custom **مدرج 360** `1080x1920` broadcast frame, Arabic headline/score HUD, optional Arabic voiceover commentary, and explicit `@creator` attribution).

---

## 2. Primary Sources & Discovery Tools

### A. YouTube Data API v3 — Creative Commons Filter (`search.list`)
- **Primary Source:** YouTube Data API v3 `search.list` (`https://youtube.googleapis.com/youtube/v3/search`).
- **Required Parameters:**
  - `part=snippet`
  - `type=video` *(mandatory whenever `videoLicense` or `videoDuration` is specified; otherwise returns `invalidSearchFilter`)*
  - `videoLicense=creativeCommon` *(returns only videos explicitly licensed under `CC-BY`)*
  - `videoDuration=short` *(videos under 4 minutes)*
  - `order=date`
  - `q=<match + stands/fan cam query>`

### B. Real-Time Matchday Fan-Cam Discovery (Within 2–5 Minutes of a Goal)
- **X Pro (TweetDeck) / X Advanced Search (`f=live`):** Filter with `filter:native_video` + `("from the stands" OR "fan cam" OR "<stadium>")` or Arabic `("من المدرجات" OR "تصوير جمهور")` to locate the original uploader immediately and request permission in replies/DMs with `@credit`.
- **YouTube Creative Commons Search (`sp=EgIwAQ%3D%3D`) & Recent Upload Sort (`sp=CAI%3D`):** Quick browser links when no API key is configured.
- **TikTok Video Search (`tiktok.com/search/video?q=...`):** Fast discovery of vertical stadium POV clips to request permission from creators.
- **Official Club `Pitchside / Tunnel Cam` Channels:** `@FCBarcelona`, `@Arsenal`, `@realmadrid`, `@mancity`, `@LiverpoolFC` (safe for embedding on site via `highlight_aggregator.py`).

### C. Commercial UGC Licensing Marketplaces
- **Newsflare** (`https://www.newsflare.com/`), **Storyful** (`https://storyful.com/`), and **ViralHog** (`https://viralhog.com/`): Clear and license eyewitness stadium fan footage commercially (note: creator copyright is cleared by the agency, while league/stadium event-trademark rules still favor editorial/news framing).

---

## 3. Implemented Toolchain (Approach 2)
1. **`scripts/fancam_radar.py`:** Generates match-specific X (`filter:native_video` AR/EN), YouTube (`CC-BY` + recent), and TikTok discovery URLs, queries YouTube Data API v3 `videoLicense=creativeCommon` when `YOUTUBE_API_KEY` is present, and outputs Arabic/English creator permission request templates.
2. **`scripts/wrap_fancam_reel.py`:** Transforms any authorized/CC-BY/creator-permitted clip into a `1080x1920` `مدرج 360` Reels package with blurred studio backdrop, gold/obsidian HUD, mandatory `@credit` + license badge, and optional Arabic voiceover mixing via FFmpeg.
