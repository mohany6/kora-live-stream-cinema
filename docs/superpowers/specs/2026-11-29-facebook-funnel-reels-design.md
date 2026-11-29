# Phase 1 Design Spec: Facebook → Website Funnel, Reels Retention, Captions & Attribution

**Date:** 2026-11-29  
**Repo:** `kora-live-stream-cinema`  
**Status:** Approved for Implementation

---

## 1. Problem Statement & Goals

Observed telemetry shows two major breaks in the Facebook-to-website traffic funnel:
1. Facebook photo posts link to the Blogger homepage (`https://kora-live-to.blogspot.com/`) instead of the specific match article because `data/published_articles.json` records published via Mail-to-Blogger (`method: "email"`) lack a `"url"` field.
2. Published Facebook Reels in `data/published_facebook_reels.json` all have `"comment_id": ""` because `auto_facebook_reels_publisher.py` posts to `/{post_id}/comments` before the uploaded Reel finishes asynchronous Graph API processing and silently ignores non-200 responses.
3. `_sanitize_tts_text()` in `src/live_score/domain/facebook_reel_script.py` strips `[A-Za-z0-9_]+`, erasing match scores (`0-9`) from post-match Edge-TTS audio.
4. Reels lack synced Arabic burned-in captions, outbound links lack UTM parameters (causing `"Other"` traffic blindness in Blogger Stats), no Reels retention metrics are pulled, and there is no Comment-to-DM automation path.

**Goal:** Deliver an end-to-end, algorithm-safe Facebook → Blogger/Pages funnel with reliable match deep-linking, UTM attribution, accurate Edge-TTS voiceovers + synced Arabic captions in Remotion, Reels retention insights, and a feature-flagged Cloudflare Worker for Comment-to-DM (`pages_feed` → `POST /{page-id}/messages`).

---

## 2. Architecture & Units

### Unit A: Blogger Feed URL Resolver & Cache Backfill (`scripts/auto_blogger_publisher.py`)
- **Function:** `resolve_blogger_post_urls_from_feed(cache_data, feed_url=..., session=None, timeout=15) -> int`
  - Fetches Blogger's public JSON feed (`https://kora-live-to.blogspot.com/feeds/posts/default?alt=json&max-results=50`).
  - Parses `feed.entry[]`, extracting each entry's `title.$t` and canonical `link` where `rel == "alternate"` (`href`).
  - Matches any entry in `cache_data["articles"]` missing a truthy `"url"` by normalized title (casefold, collapsed whitespace), sets `entry["url"]`, and returns the count of newly resolved URLs.
  - Wired into `auto_blogger_publisher.py` after email publishing (best-effort, non-fatal on network error) AND callable standalone/before Facebook publishers run.

### Unit B: UTM Attribution Helper & Facebook Copy Integration (`src/live_score/domain/facebook_caption.py`)
- **Function:** `build_utm_url(base_url: str, *, source: str = "facebook", medium: str, campaign: str, content: str | None = None) -> str`
  - Uses `urllib.parse.urlsplit` / `parse_qsl` / `urlencode` to append/update `utm_source`, `utm_medium`, `utm_campaign`, and optional `utm_content` without clobbering existing query parameters or fragments.
- **Integration:**
  - `build_daily_schedule_copy()`, `build_daily_results_copy()`, and `build_match_copy()` accept optional `utm_medium` / `utm_campaign` (with sensible defaults like `photo_comment` and `daily_slate` / `match_{id}`) and tag the `first_comment` URL while keeping captions 100% URL-free.
  - `build_match_copy()` and `build_reel_script()` include a clean natural Arabic Comment-to-DM prompt option when `dm_keyword` is provided (without spammy engagement bait).

### Unit C: Edge-TTS Score Preservation & Word-Boundary Captions (`src/live_score/domain/facebook_reel_script.py` + `video_reels/src/MatchReel.tsx`)
- **Sanitizer Fix (`_sanitize_tts_text`):**
  - Preserve ASCII and Arabic-Indic digits (`0-9`, `٠-٩`) so match scores (`3 مقابل 1`) and minutes are spoken naturally.
  - Transliterate common Latin channel/club tokens before stripping remaining ASCII noise (`[A-Za-z_]+`, not `0-9`).
- **Word-Boundary Caption Extraction (`synthesize_reel_voiceover` / `extract_edge_tts_captions`):**
  - Stream `edge_tts.Communicate(text, voice, boundary="WordBoundary").stream()`, writing audio bytes to `out_mp3_path` and collecting `WordBoundary` events (`offset` and `duration` converted from 100ns ticks to milliseconds).
  - Group individual words into short, readable RTL phrase chunks (3–5 words or max ~1.8s per chunk) stored as `[{ "text": str, "startMs": int, "endMs": int, "words": [{ "text": str, "startMs": int, "endMs": int }] }]`.
  - Write sidecar `<mp3>.captions.json` alongside the MP3 and return/pass `captions` into `render_match_reel_mp4` props.
- **Remotion Renderer (`video_reels/src/MatchReel.tsx`):**
  - Add optional `captions?: CaptionChunk[]` to `MatchReelProps` (defaults to `[]` for full backward compatibility).
  - Render a `dir="rtl"` bottom-safe caption bar using `useCurrentFrame()` and `fps` to highlight the currently spoken word inside each active chunk.

### Unit D: Reels Graph API Polling, Comment Reliability & Backfill (`scripts/auto_facebook_reels_publisher.py`)
- **Function:** `_resolve_reel_post_id(video_id: str, page_id: str, access_token: str, fin_data: Mapping[str, Any], *, api_version: str = "v25.0", max_attempts: int = 4, sleep_fn=time.sleep) -> str`
  - Uses `fin_data.get("post_id")` if present, otherwise polls `GET /v25.0/{video_id}?fields=status,post_id,permalink_url` until `post_id` is returned (with bounded sleep), normalizing `{page_id}_{post_id}` fallback if needed.
- **Reliable First Comment (`_post_first_comment_with_fallback`):**
  - Tries `POST /v25.0/{target_id}/comments` across candidate IDs (`post_id`, `{page_id}_{post_id}` if unprefixed, `video_id`). Raises/logs an informative warning/error detail if all attempts fail rather than silently swallowing errors, and records `comment_id` in `published_facebook_reels.json`.
- **Backfill Helper (`backfill_missing_reel_comments`):**
  - Scans `published_facebook_reels.json` for entries with `"comment_id": ""`, resolves their Blogger UTM link, and posts the missing first comment on existing Reels when run with `--backfill-comments`.
- **Insights Collector (`scripts/fetch_facebook_insights.py`):**
  - Queries `GET /v25.0/{video_id}/video_insights` (`fb_reels_play_count,fb_reels_total_plays,fb_reels_replays,fb_reels_avg_watch_time,post_video_retention_graph`) and writes summary metrics to `data/facebook_insights.json`.

### Unit E: Gated Comment-to-DM Cloudflare Worker (`cloudflare/comment_dm_worker/`)
- **Files:**
  - `cloudflare/comment_dm_worker/src/index.mjs` (pure ESM Worker, zero external runtime deps for fast deploy + easy Node test runner testing)
  - `cloudflare/comment_dm_worker/wrangler.toml`
  - `cloudflare/comment_dm_worker/test/worker.test.mjs`
- **Behavior:**
  - `GET /webhook`: Validates `hub.mode === "subscribe"` and `hub.verify_token === env.META_VERIFY_TOKEN`, returning `hub.challenge`.
  - `POST /webhook`: Verifies `X-Hub-Signature-256` against `env.META_APP_SECRET` using Web Crypto `HMAC-SHA256` (constant-time compare). Extracts `pages_feed` `comment` events (`verb === "add"`, ignores `from.id === env.FB_PAGE_ID`).
  - Matches trigger keywords (`لايف`, `مباشر`, `رابط`, `التشكيل`, `بث`, `ملخص`, `تم`) in `message`.
  - Resolves UTM-tagged Blogger/match link (`utm_source=facebook&utm_medium=private_reply&utm_campaign=comment_dm`).
  - **Feature Flag Gate:** When `env.FB_PRIVATE_REPLIES_ENABLED !== "true"`, returns `{ ok: true, dry_run: true, reason: "feature_flag_disabled" }` without calling Graph API. When enabled, enforces 1-reply-per-`comment_id` dedup via optional KV namespace `COMMENT_DM_DEDUP` and calls `POST https://graph.facebook.com/v25.0/${env.FB_PAGE_ID}/messages` with `{ recipient: { comment_id }, message: { text } }`.

---

## 3. Global Constraints
- Python 3.12+, Node 22+, Remotion `^4.0.280`.
- Zero outbound URLs in Facebook post/Reel captions (`_strip_urls` & `ValueError` guard remain enforced).
- All existing backend and frontend tests must remain passing after every increment.
- Backward-compatible schemas for `published_articles.json`, `published_facebook.json`, `published_facebook_reels.json`, and `MatchReelProps`.
- No secrets committed; feature flag `FB_PRIVATE_REPLIES_ENABLED` defaults to `"false"`.

---

## 4. Verification Plan
- Strict TDD (`pytest` + Node built-in `node:test` + Vitest/Remotion bundle check) for each slice.
- Independent verification by a newly created **Phase 1 Test Subagent** before moving to Phase 2.
