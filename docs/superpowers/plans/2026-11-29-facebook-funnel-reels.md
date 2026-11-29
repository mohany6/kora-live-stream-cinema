# Phase 1: Facebook Funnel, Reels Retention, Captions & Attribution Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix broken Blogger match deep-linking, missing Facebook Reel first comments, stripped TTS scores, missing synced Arabic Reel captions, missing UTM attribution, and add Reels Insights + a feature-flagged Comment-to-DM Cloudflare Worker.

**Architecture:** Incremental vertical slices across existing Python scripts/domain modules (`scripts/auto_blogger_publisher.py`, `src/live_score/domain/facebook_caption.py`, `src/live_score/domain/facebook_reel_script.py`, `scripts/auto_facebook_publisher.py`, `scripts/auto_facebook_reels_publisher.py`, `scripts/fetch_facebook_insights.py`), Remotion (`video_reels/src/MatchReel.tsx`), and an isolated zero-dependency ESM Cloudflare Worker (`cloudflare/comment_dm_worker/`). Every slice follows strict Red-Green-Refactor TDD.

**Tech Stack:** Python 3.12, `pytest`, `requests`, `edge-tts>=7.0`, Node 22 (`node:test`), Remotion `^4.0.280`, Cloudflare Workers ESM.

**Spec:** `docs/superpowers/specs/2026-11-29-facebook-funnel-reels-design.md`

## Global Constraints

- Python 3.12+, Node 22+, Remotion `^4.0.280`.
- Zero outbound URLs in Facebook post/Reel captions (`_strip_urls` & `ValueError` guard remain enforced).
- All existing backend and frontend tests must remain passing after every increment.
- Backward-compatible schemas for `published_articles.json`, `published_facebook.json`, `published_facebook_reels.json`, and `MatchReelProps`.
- No secrets committed; feature flag `FB_PRIVATE_REPLIES_ENABLED` defaults to `"false"`.

---

### Task 1: Blogger Feed URL Resolver & Cache Backfill

**Files:**
- Modify: `scripts/auto_blogger_publisher.py`
- Test: `tests/test_blogger_feed_resolver.py`

**Interfaces:**
- Produces: `resolve_blogger_post_urls_from_feed(cache_data: dict[str, Any], *, feed_url: str = DEFAULT_BLOGGER_FEED_URL, session: Any = None, timeout: int = 15) -> int`

- [ ] **Step 1: Write the failing test**

```python
from unittest.mock import MagicMock
from scripts.auto_blogger_publisher import resolve_blogger_post_urls_from_feed

def test_resolve_blogger_post_urls_from_feed_backfills_missing_urls():
    cache_data = {
        "articles": {
            "401900874:pre_match": {
                "match_id": "401900874",
                "stage": "pre_match",
                "title": "مشاهدة مباراة الفتح والرياض بث مباشر اليوم في دوري روشن السعودي | يلا شوت كورة لايف",
                "method": "email",
            },
            "999:pre_match": {
                "match_id": "999",
                "stage": "pre_match",
                "title": "Already Has URL",
                "url": "https://kora-live-to.blogspot.com/2026/11/existing.html",
            },
        }
    }
    mock_session = MagicMock()
    mock_resp = MagicMock(status_code=200)
    mock_resp.json.return_value = {
        "feed": {
            "entry": [
                {
                    "title": {"$t": "مشاهدة مباراة الفتح   والرياض بث مباشر اليوم في دوري روشن السعودي | يلا شوت كورة لايف"},
                    "link": [
                        {"rel": "self", "href": "https://www.blogger.com/feeds/1/posts/default/2"},
                        {"rel": "alternate", "href": "https://kora-live-to.blogspot.com/2026/11/fath-riyadh.html"},
                    ],
                }
            ]
        }
    }
    mock_session.get.return_value = mock_resp

    updated = resolve_blogger_post_urls_from_feed(cache_data, session=mock_session)
    assert updated == 1
    assert cache_data["articles"]["401900874:pre_match"]["url"] == "https://kora-live-to.blogspot.com/2026/11/fath-riyadh.html"
    assert cache_data["articles"]["999:pre_match"]["url"] == "https://kora-live-to.blogspot.com/2026/11/existing.html"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_blogger_feed_resolver.py -v`
Expected: FAIL with `ImportError: cannot import name 'resolve_blogger_post_urls_from_feed'`

- [ ] **Step 3: Write minimal implementation**

Add `DEFAULT_BLOGGER_FEED_URL = "https://kora-live-to.blogspot.com/feeds/posts/default?alt=json&max-results=50"`, `_normalize_feed_title(title: str) -> str`, and `resolve_blogger_post_urls_from_feed()` in `scripts/auto_blogger_publisher.py`, and call it after publishing/when loading articles in `run_auto_publisher()`.

- [ ] **Step 4: Run test to verify it passes**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_blogger_feed_resolver.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add tests/test_blogger_feed_resolver.py scripts/auto_blogger_publisher.py
git commit -m "feat(blogger): resolve and backfill article URLs from public JSON feed"
```

---

### Task 2: UTM Attribution Helper & Facebook Photo Deep-Link Comments

**Files:**
- Modify: `src/live_score/domain/facebook_caption.py`
- Modify: `scripts/auto_facebook_publisher.py`
- Test: `tests/test_facebook_publisher.py`

**Interfaces:**
- Produces: `build_utm_url(base_url: str, *, source: str = "facebook", medium: str, campaign: str, content: str | None = None) -> str`
- Consumes: `resolve_blogger_post_urls_from_feed` in `auto_facebook_publisher.py` before resolving match URLs.

- [ ] **Step 1: Write the failing test**

Add tests in `tests/test_facebook_publisher.py`:
- `test_build_utm_url_preserves_existing_query_and_appends_utm_params`
- `test_facebook_captions_tag_first_comment_with_utm_and_keep_caption_url_free`
- `test_resolve_blogger_link_uses_feed_backfill_when_cache_lacks_url`

- [ ] **Step 2: Run test to verify it fails**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_facebook_publisher.py -v`
Expected: FAIL with `ImportError` / assertion errors.

- [ ] **Step 3: Write minimal implementation**

Implement `build_utm_url()` in `src/live_score/domain/facebook_caption.py`, wire `utm_medium` / `utm_campaign` into `build_daily_schedule_copy()`, `build_daily_results_copy()`, and `build_match_copy()`, and call `resolve_blogger_post_urls_from_feed()` in `run_facebook_publisher()` when any cached Blogger article lacks `"url"`.

- [ ] **Step 4: Run test to verify it passes**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_facebook_publisher.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/live_score/domain/facebook_caption.py scripts/auto_facebook_publisher.py tests/test_facebook_publisher.py
git commit -m "feat(facebook): add UTM builder and Blogger feed URL resolution for post comments"
```

---

### Task 3: Edge-TTS Score Preservation & Word-Boundary Caption Extraction

**Files:**
- Modify: `src/live_score/domain/facebook_reel_script.py`
- Test: `tests/test_facebook_reels_publisher.py`

**Interfaces:**
- Produces:
  - `_sanitize_tts_text(text: str) -> str` (preserves `0-9` and `٠-٩`, transliterates club/channel abbreviations)
  - `group_word_boundaries_to_captions(word_events: Sequence[Mapping[str, Any]], *, max_words: int = 4, max_duration_ms: int = 1800) -> list[dict[str, Any]]`
  - `synthesize_reel_voiceover(text: str, out_mp3_path: Path, *, voice: str = DEFAULT_REEL_VOICE, captions_out_path: Path | None = None) -> Path | None` (saves `<mp3>.captions.json` sidecar when `WordBoundary` events arrive)

- [ ] **Step 1: Write the failing tests**

Add tests in `tests/test_facebook_reels_publisher.py`:
- `test_sanitize_tts_text_preserves_match_scores_and_transliterates_channels`
- `test_group_word_boundaries_to_captions_chunks_rtl_phrases`
- `test_build_reel_script_voiceover_contains_post_match_digits_and_utm_comment`

- [ ] **Step 2: Run tests to verify failure**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_facebook_reels_publisher.py -v`
Expected: FAIL (`"3"` and `"1"` stripped from `voiceover_text`, `group_word_boundaries_to_captions` missing).

- [ ] **Step 3: Write minimal implementation**

Update `_sanitize_tts_text()` to keep `0-9` and `٠-٩` (`re.sub(r"[A-Za-z_]+", " ", cleaned)`), implement `group_word_boundaries_to_captions()`, and update `_synthesize_async()` in `src/live_score/domain/facebook_reel_script.py` to stream `edge_tts.Communicate(text=text, voice=voice, boundary="WordBoundary").stream()`, writing MP3 chunks and saving `<mp3>.captions.json` when word boundaries exist. Tag Reel `first_comment` using `build_utm_url(..., medium="reel_comment", campaign=f"match_{mid}")`.

- [ ] **Step 4: Run tests to verify pass**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_facebook_reels_publisher.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/live_score/domain/facebook_reel_script.py tests/test_facebook_reels_publisher.py
git commit -m "fix(reels): preserve scores in Edge-TTS voiceover and capture word-boundary captions"
```

---

### Task 4: Remotion Synced Arabic Captions Overlay

**Files:**
- Modify: `video_reels/src/MatchReel.tsx`
- Test: `video_reels/src/__tests__/captions.test.mjs` (Node built-in test runner)

**Interfaces:**
- Consumes: `captions?: CaptionChunk[]` in `MatchReelProps`
- Produces: Pure helper `findActiveCaption(captions: CaptionChunk[], currentMs: number)` exported from `video_reels/src/captions.ts` and rendered inside `MatchReel.tsx`.

- [ ] **Step 1: Write the failing test**

Create `video_reels/src/captions.ts` stub or test in `video_reels/test/captions.test.mjs` verifying `findActiveCaption(chunks, currentMs)` selects the active chunk and active word index cleanly (and handles empty arrays).

- [ ] **Step 2: Run test to verify it fails**

Run: `node --test video_reels/test/captions.test.mjs`
Expected: FAIL (module/function missing).

- [ ] **Step 3: Write minimal implementation**

Create `video_reels/src/captions.ts` with `CaptionWord`, `CaptionChunk`, and `findActiveCaption()` + `MatchReel.tsx` overlay rendering the active RTL chunk above the bottom progress bar (`bottom: 112`), plus TypeScript check (`npx tsc --noEmit`).

- [ ] **Step 4: Run tests & typecheck**

Run: `node --test video_reels/test/captions.test.mjs` and `cd video_reels && npx tsc --noEmit`
Expected: PASS, 0 TypeScript errors.

- [ ] **Step 5: Commit**

```bash
git add video_reels/src/captions.ts video_reels/src/MatchReel.tsx video_reels/test/captions.test.mjs
git commit -m "feat(reels): render synced RTL word-highlighted captions in MatchReel"
```

---

### Task 5: Reels Graph API Polling, First-Comment Reliability, Backfill & Insights Collector

**Files:**
- Modify: `scripts/auto_facebook_reels_publisher.py`
- Create: `scripts/fetch_facebook_insights.py`
- Test: `tests/test_facebook_reels_publisher.py`
- Test: `tests/test_facebook_insights.py`

**Interfaces:**
- Produces:
  - `_resolve_reel_post_id(...) -> str`
  - `_post_first_comment_with_fallback(...) -> str`
  - `backfill_missing_reel_comments(...) -> dict[str, Any]`
  - `fetch_reel_video_insights(...) -> dict[str, Any]` and `collect_all_reel_insights(...) -> dict[str, Any]`

- [ ] **Step 1: Write failing tests**

Add tests in `tests/test_facebook_reels_publisher.py` for:
- `finish` omitting `post_id` -> polls `GET /v25.0/{video_id}?fields=status,post_id,permalink_url` -> resolves `{page_id}_{post_id}` -> posts comment -> returns non-empty `comment_id`.
- `render_match_reel_mp4` forwarding `captions` loaded from `.captions.json` sidecar into `props.json`.
- `backfill_missing_reel_comments` updating `"comment_id": ""` entries in cache.
Create `tests/test_facebook_insights.py` testing `fetch_reel_video_insights` & `collect_all_reel_insights`.

- [ ] **Step 2: Run tests to verify failure**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_facebook_reels_publisher.py tests/test_facebook_insights.py -v`
Expected: FAIL.

- [ ] **Step 3: Write minimal implementation**

Update `scripts/auto_facebook_reels_publisher.py` and create `scripts/fetch_facebook_insights.py`.

- [ ] **Step 4: Run tests to verify pass**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_facebook_reels_publisher.py tests/test_facebook_insights.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add scripts/auto_facebook_reels_publisher.py scripts/fetch_facebook_insights.py tests/test_facebook_reels_publisher.py tests/test_facebook_insights.py
git commit -m "fix(reels): poll post_id before commenting, support backfill, and add insights collector"
```

---

### Task 6: Gated Comment-to-DM Cloudflare Worker (`pages_feed` → `private_replies`)

**Files:**
- Create: `cloudflare/comment_dm_worker/src/index.mjs`
- Create: `cloudflare/comment_dm_worker/wrangler.toml`
- Create: `cloudflare/comment_dm_worker/test/worker.test.mjs`

**Interfaces:**
- Exports default `{ fetch(request, env, ctx) }` and testable helpers `verifyMetaSignature`, `extractCommentEvents`, `matchesTriggerKeyword`, `buildPrivateReplyPayload`.

- [ ] **Step 1: Write failing Worker tests**

Test in `cloudflare/comment_dm_worker/test/worker.test.mjs`:
- `GET /webhook` challenge verification (`200` on valid token, `403` on invalid token).
- `POST /webhook` HMAC-SHA256 `X-Hub-Signature-256` rejection on bad signature (`401`).
- `POST /webhook` ignores comments authored by `env.FB_PAGE_ID`.
- `POST /webhook` with valid signature and trigger keyword (`لايف`) when `FB_PRIVATE_REPLIES_ENABLED !== "true"` returns `dry_run: true` and does NOT call `fetch`.
- `POST /webhook` when `FB_PRIVATE_REPLIES_ENABLED === "true"` calls `https://graph.facebook.com/v25.0/{page_id}/messages` once with `recipient: { comment_id }` and UTM-tagged link, and skips duplicate `comment_id` via KV mock.

- [ ] **Step 2: Run test to verify failure**

Run: `node --test cloudflare/comment_dm_worker/test/worker.test.mjs`
Expected: FAIL (file missing).

- [ ] **Step 3: Write minimal implementation**

Implement `cloudflare/comment_dm_worker/src/index.mjs` and `cloudflare/comment_dm_worker/wrangler.toml`.

- [ ] **Step 4: Run test to verify pass**

Run: `node --test cloudflare/comment_dm_worker/test/worker.test.mjs`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add cloudflare/comment_dm_worker/
git commit -m "feat(facebook): add feature-flagged Cloudflare Worker for Comment-to-DM private replies"
```

---

### Task 7: Dedicated Test Subagent Full Phase 1 Verification

- [ ] Dispatch a brand-new `self` test subagent to run:
  - Full Python test suite (`.\.venv\Scripts\python.exe -m pytest -q`)
  - Frontend Vitest suite (`cd frontend && npm test`)
  - Remotion TypeScript + bundle check (`cd video_reels && npx tsc --noEmit && node --test test/captions.test.mjs`)
  - Cloudflare Worker test suite (`node --test cloudflare/comment_dm_worker/test/worker.test.mjs`)
  - Edge-case and regression audit before proceeding to Phase 2.
