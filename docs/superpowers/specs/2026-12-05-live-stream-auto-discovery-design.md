# Design: Live Stream Player Auto-Discovery & Mirror Rotation (Big Leagues)

**Date:** 2026-12-05  
**Scope:** Small reliability upgrade on `origin/main`  
**Trigger:** Upstream embed subdomains rotated (`24.`/`23.shootinggames1.com` and `ylp.akhbarnewscdn.store` now return `403`, `10blogssimo.blogspot.com` is `404`, while active channels moved to `26.shootinggames1.com`, `25.shootinggames1.com`, and `006blogssimo.blogspot.com` via `27.pinkshooters.com` 30m–60m before kickoff).

---

## 1. Intent & Goals

- **Primary Goal:** Automatically discover and serve clean, working live video players (`*.blogspot.com/p/live*.html` `<video>` embeds first, then active `26.shootinggames1.com` / `25.shootinggames1.com` embeds) for **big leagues and flagship matches** within **60 minutes before kickoff** (and while live).
- **Secondary Goal:** Replace dead `24.` / `23.shootinggames1.com` and `ylp.akhbarnewscdn.store` URLs across backend (`ChannelStreamMapper`) and frontend (`MatchDetailHybrid.jsx`) with active `26.` / `25.` mirrors, and remove expired `401932157` (`10blogssimo`) static override once finished.

### Non-Goals & Anti-Goals
- **Non-Goal:** Probing streams for minor leagues/second divisions (keep discovery fast by restricting live probing to major leagues: `eng.1`, `esp.1`, `ita.1`, `ger.1`, `fra.1`, `uefa.champions`, `uefa.europa`, `uefa.europa.conf`, `ksa.1`, `caf.champions`, `caf.confed`, `fifa.world`, or flagship clubs).
- **Non-Goal:** Embedding raw `27.pinkshooters.com` pages directly as Server 1 (because its WordPress header covers non-scrolling player iframes).
- **Anti-Goal:** Letting slow/failing upstream probes break `export_static_streams.py` or GitHub Actions CI (every probe uses a strict short timeout and degrades gracefully to mirror URLs).

---

## 2. Approaches Considered

1. **Approach 1 (Selected): Live Pre-Kickoff Auto-Discovery in CI + Rotated Mirror Fallback (`26.` / `25.`)**
   - Extract clean inner embeds from `27.pinkshooters.com/{slug}/` -> inner `shootinggames1.com` / `*.blogspot.com/p/live*.html` during the 15-minute `export_static_streams.py` run for big-league matches in the `[kickoff - 60m, FINISHED]` window, caching per-channel slug within each export run so duplicate channels (`beIN 1`, `beIN 4`, etc.) only probe once.
   - Update `ChannelStreamMapper.ALBA_MIRROR_URLS` & `ALBA_BASE_URL` (backend) and `buildChannelOverrideServers` (frontend) to `26.shootinggames1.com` & `25.shootinggames1.com`, remove stale `ylp.akhbarnewscdn.store`, and expand CI hydration window to 60 minutes for big leagues.
   - *Trade-off:* Slightly more code + mocked network tests vs a static domain swap, **but automatically adapts to daily `25.` -> `26.` and `blogssimo` domain rotations without manual intervention.**

2. **Approach 2: Static Mirror List Rotation Only**
   - Only replace `24.`/`23.` with `26.`/`25.` manually.
   - *Why skipped:* Breaks immediately on the next daily subdomain rotation and cannot unwrap clean `<video>` Blogger players.

3. **Approach 3: Direct Portal Embeds (`27.pinkshooters.com`)**
   - *Why skipped:* Renders article text/navigation over the non-scrolling video frame on mobile and desktop.

---

## 3. Architecture & Touched Files (on `origin/main`)

1. **`src/live_score/domain/resolver.py`**
   - Update `ChannelStreamMapper.ALBA_BASE_URL` = `"https://26.shootinggames1.com/albaplayer"` and `ALBA_MIRROR_URLS` = `("https://26.shootinggames1.com/albaplayer", "https://25.shootinggames1.com/albaplayer", "https://1.shootinggames1.com/albaplayer")`.
   - Clear dead `ylp.akhbarnewscdn.store` URLs from `KNOWN_M3U8` (only verified working HLS streams or dynamically discovered players should serve as Server 1).
   - Add `MAJOR_STREAM_LEAGUES` filter helper (`is_major_stream_match(match)`) covering `eng.1`, `esp.1`, `ita.1`, `ger.1`, `fra.1`, `uefa.champions`, `uefa.europa`, `uefa.europa.conf`, `ksa.1`, `caf.champions`, `caf.confed`, `fifa.world` (both Arabic names and slugs) plus flagship clubs.
2. **`src/live_score/domain/stream_discovery.py` (new small helper module)**
   - `discover_clean_channel_servers(channel_name, session=None, timeout=4.0) -> list[StreamServer]`:
     - Maps channel via `ChannelStreamMapper.normalize_slug(...)` (for `SSC` / `AD SPORTS` / `Starzplay` where dedicated Alba slugs return 404, skips dead slugs or routes cleanly when available).
     - Fetches `https://27.pinkshooters.com/{slug}/` -> extracts `iframe[src]` (`26.`/`25.shootinggames1.com`) -> fetches that player with `Referer: https://27.pinkshooters.com/` -> promotes any clean `*.blogspot.com/p/live*.html` embed (`200 OK`, `X-Frame-Options` non-blocking, `<video>`/HLS present) as Server 1, plus the discovered `shootinggames1.com` iframe as backup!
     - Never raises on timeout/HTTP error; falls back to `ChannelStreamMapper.get_servers(channel_name)`.
3. **`scripts/export_static_streams.py` & `data/match_overrides.json`**
   - When hydrating static `matches.json` for live or <= 60m imminent big-league matches (`is_major_stream_match`), deduplicate per normalized slug (`cache_by_slug`) and call `discover_clean_channel_servers` concurrently cleanly before writing `matches.json`.
   - Remove expired `2026-12-04` finished match `401932157` (`10blogssimo` 404) override from `data/match_overrides.json`.
4. **`frontend/src/components/MatchDetailHybrid.jsx` & frontend/backend tests**
   - Update `buildChannelOverrideServers` to `26.shootinggames1.com` (Server 1) & `25.shootinggames1.com` (Server 2) and widen fallback `resolveClientFallbackServers` window to `<= 3600s` (1h) for live/major fixtures.
   - Update tests in `tests/live_score/test_resolver.py`, `tests/test_static_stream_exporter.py`, `tests/live_score/test_stream_discovery.py`, `frontend/src/components/__tests__/MatchDetailHybrid.test.jsx`, and `StreamPlayerContainer.test.jsx`.

---

## 4. Verification Criteria

- All backend `pytest` suites (mocked discovery + exporter + resolver) and frontend `vitest` + `vite build` pass.
- Running `python scripts/export_static_streams.py` locally populates clean live servers (`006blogssimo` / `26.` / `25.shootinggames1.com`) for active/imminent big-league matches.
- Push to `origin/main` and verify live GitHub Actions deploy + `https://kora-stream-cinema.pages.dev/data/matches.json`.
