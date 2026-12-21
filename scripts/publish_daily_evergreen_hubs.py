# -*- coding: utf-8 -*-
"""Morning Publisher for the 2 Living Evergreen Blogger Hubs + Daily SEO Pack + Bing Push."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from live_score.adapters.livescore_v2 import EspnSoccerClient
from live_score.domain.blogger_post_layout import DEFAULT_BLOG_URL
from live_score.domain.daily_seo_keywords import build_daily_seo_pack
from live_score.domain.evergreen_hubs_generator import (
    DEFAULT_CINEMA_URL,
    filter_verified_fresh_news,
    generate_evergreen_matches_stats_hub,
    generate_evergreen_verified_news_hub,
)
from live_score.domain.news_aggregator import fetch_rss_feeds
from live_score.domain.standings_publisher import PRIORITY_LEAGUES
from scripts.auto_blogger_publisher import (
    blogger_api_is_configured,
    get_top_trending_matches,
    load_env_vars,
    publish_article_via_blogger_api,
)
from scripts.indexnow_ping import submit_bing_webmaster_urls

EVERGREEN_HUBS_CACHE_PATH = ROOT / "data" / "evergreen_hubs.json"
DAILY_SEO_PACK_PATH = ROOT / "data" / "daily_seo_pack.json"
STATIC_PAGES = ("/p/360.html", "/p/blog-page.html", "/p/blog-page_08.html")


def _load_json(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        return dict(default)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except (OSError, ValueError, TypeError):
        pass
    return dict(default)


def _save_json_atomic(path: Path, data: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def _load_fallback_matches(path: Path = ROOT / "data" / "matches.json") -> list[dict[str, Any]]:
    if not path.exists():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            return [dict(m) for m in raw if isinstance(m, Mapping)]
        if isinstance(raw, dict) and isinstance(raw.get("matches"), list):
            return [dict(m) for m in raw["matches"] if isinstance(m, Mapping)]
    except (OSError, ValueError, TypeError):
        pass
    return []


def _fetch_standings_and_scorers(
    leagues: Sequence[tuple[str, str]],
    *,
    season: int,
    max_leagues: int = 8,
    fetch_standings_fn: Callable[[str, int], list[dict[str, Any]]] | None = None,
    fetch_scorers_fn: Callable[[str], list[dict[str, Any]]] | None = None,
) -> tuple[dict[str, dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    standings_by_league: dict[str, dict[str, Any]] = {}
    scorers_by_league: dict[str, list[dict[str, Any]]] = {}
    adapter = None if (fetch_standings_fn and fetch_scorers_fn) else EspnSoccerClient()

    for slug, league_ar in list(leagues)[: max(0, int(max_leagues))]:
        try:
            if fetch_standings_fn is not None:
                rows = fetch_standings_fn(slug, season)
            else:
                assert adapter is not None
                rows = adapter.fetch_standings(slug, season)
                if not rows and season > 2020:
                    rows = adapter.fetch_standings(slug, season - 1)
            if rows:
                standings_by_league[slug] = {"league_ar": league_ar, "rows": rows}
        except Exception:
            continue
        try:
            if fetch_scorers_fn is not None:
                scorers = fetch_scorers_fn(slug)
            else:
                assert adapter is not None
                scorers = adapter.fetch_top_scorers(slug, limit=10)
            if scorers:
                scorers_by_league[slug] = scorers
        except Exception:
            continue
    return standings_by_league, scorers_by_league


def _upsert_hub(
    *,
    hub_key: str,
    hub_payload: Mapping[str, Any],
    cache: dict[str, Any],
    today_str: str,
    now_iso: str,
    publish_fn: Callable[..., bool | None],
    soft_fail: bool,
) -> dict[str, Any]:
    existing = cache.get(hub_key) if isinstance(cache.get(hub_key), Mapping) else {}
    existing_post_id = str(existing.get("post_id") or "").strip()
    existing_url = str(existing.get("url") or "").strip()

    if existing and existing.get("content_hash") == hub_payload["content_hash"] and existing_post_id:
        return {
            "action": "unchanged_skipped",
            "post_id": existing_post_id,
            "url": existing_url,
            "title": hub_payload["title"],
        }

    out_meta: dict[str, Any] = {}
    ok = publish_fn(
        hub_payload["title"],
        hub_payload["content"],
        labels=list(hub_payload["labels"]),
        out_meta=out_meta,
        slug=hub_payload["slug"],
        existing_post_id=existing_post_id or None,
    )
    if not ok:
        if soft_fail:
            return {"action": "publish_failed", "post_id": existing_post_id, "url": existing_url}
        raise RuntimeError(f"Blogger API publish failed for {hub_key}")

    new_post_id = str(out_meta.get("post_id") or existing_post_id or "").strip()
    new_url = str(out_meta.get("url") or existing_url or DEFAULT_BLOG_URL).strip()
    action = "updated_in_place" if existing_post_id else "created"

    cache[hub_key] = {
        "slug": hub_payload["slug"],
        "post_id": new_post_id,
        "url": new_url,
        "title": hub_payload["title"],
        "content_hash": hub_payload["content_hash"],
        "last_date": today_str,
        "updated_at": now_iso,
    }
    return {"action": action, "post_id": new_post_id, "url": new_url, "title": hub_payload["title"]}


def run_daily_evergreen_hubs(
    *,
    matches: Sequence[Mapping[str, Any]] | None = None,
    news_items: Sequence[Mapping[str, Any]] | None = None,
    standings_by_league: Mapping[str, Any] | None = None,
    scorers_by_league: Mapping[str, Sequence[Mapping[str, Any]]] | None = None,
    leagues: Sequence[tuple[str, str]] = PRIORITY_LEAGUES,
    max_leagues: int = 8,
    max_age_hours: int = 24,
    cache_path: Path = EVERGREEN_HUBS_CACHE_PATH,
    seo_pack_path: Path = DAILY_SEO_PACK_PATH,
    env_vars: Mapping[str, str] | None = None,
    blog_url: str = DEFAULT_BLOG_URL,
    cinema_url: str = DEFAULT_CINEMA_URL,
    dry_run: bool = False,
    soft_fail: bool = False,
    skip_bing: bool = False,
    now: datetime | None = None,
    blogger_publish_fn: Callable[..., bool | None] | None = None,
    bing_submit_fn: Callable[..., dict[str, Any]] | None = None,
    fetch_standings_fn: Callable[[str, int], list[dict[str, Any]]] | None = None,
    fetch_scorers_fn: Callable[[str], list[dict[str, Any]]] | None = None,
    fetch_news_fn: Callable[[], list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    """Build daily SEO pack, update the 2 permanent evergreen Blogger hubs, and push URLs to Bing."""
    resolved_env = dict(env_vars) if env_vars is not None else {**load_env_vars(), **os.environ}
    current_now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    today_str = current_now.strftime("%Y-%m-%d")
    now_iso = current_now.isoformat()

    if matches is not None:
        match_list = [dict(m) for m in matches if isinstance(m, Mapping)]
    else:
        try:
            match_list = list(get_top_trending_matches(limit=24, now=current_now))
        except Exception:
            match_list = []
        if not match_list:
            match_list = _load_fallback_matches()

    if standings_by_league is not None:
        standings_map = dict(standings_by_league)
        scorers_map = {k: list(v) for k, v in (scorers_by_league or {}).items()}
    else:
        standings_map, scorers_map = _fetch_standings_and_scorers(
            leagues,
            season=current_now.year,
            max_leagues=max_leagues,
            fetch_standings_fn=fetch_standings_fn,
            fetch_scorers_fn=fetch_scorers_fn,
        )

    if news_items is not None:
        raw_news = [dict(i) for i in news_items if isinstance(i, Mapping)]
    elif fetch_news_fn is not None:
        raw_news = fetch_news_fn()
    else:
        raw_news = fetch_rss_feeds()

    fresh_verified_news = filter_verified_fresh_news(raw_news, now=current_now, max_age_hours=max_age_hours)

    seo_pack = build_daily_seo_pack(
        match_list,
        fresh_verified_news,
        standings_map,
        date_str=today_str,
    )
    if not dry_run:
        _save_json_atomic(seo_pack_path, seo_pack)

    cache = _load_json(cache_path, {"matches_hub": {}, "news_hub": {}})
    prev_matches_url = str((cache.get("matches_hub") or {}).get("url") or "")
    prev_news_url = str((cache.get("news_hub") or {}).get("url") or "")

    matches_hub = generate_evergreen_matches_stats_hub(
        match_list,
        standings_map,
        scorers_map,
        date_str=today_str,
        seo_pack=seo_pack,
        blog_url=blog_url,
        cinema_url=cinema_url,
        news_hub_url=prev_news_url,
        modified_iso=now_iso,
    )
    news_hub = generate_evergreen_verified_news_hub(
        fresh_verified_news,
        date_str=today_str,
        seo_pack=seo_pack,
        blog_url=blog_url,
        cinema_url=cinema_url,
        matches_hub_url=prev_matches_url,
        now=current_now,
        max_age_hours=max_age_hours,
        modified_iso=now_iso,
    )

    if dry_run:
        return {
            "ok": True,
            "action": "dry_run",
            "date": today_str,
            "matches_count": matches_hub["match_count"],
            "leagues_count": matches_hub["leagues_count"],
            "verified_news_count": news_hub["news_count"],
            "news_sources_used": news_hub["sources_used"],
            "matches_hub_title": matches_hub["title"],
            "news_hub_title": news_hub["title"],
            "matches_labels": matches_hub["labels"],
            "news_labels": news_hub["labels"],
        }

    if blogger_publish_fn is None and not blogger_api_is_configured(resolved_env):
        msg = "Blogger API v3 OAuth not configured; skipping evergreen hubs (email fallback disabled)."
        if soft_fail:
            print(f"::warning title=Evergreen Hubs Skipped::{msg}")
            return {"ok": True, "action": "skipped_no_blogger_oauth", "date": today_str}
        raise RuntimeError(msg)

    pub_fn = blogger_publish_fn or publish_article_via_blogger_api
    matches_res = _upsert_hub(
        hub_key="matches_hub",
        hub_payload=matches_hub,
        cache=cache,
        today_str=today_str,
        now_iso=now_iso,
        publish_fn=pub_fn,
        soft_fail=soft_fail,
    )
    news_res = _upsert_hub(
        hub_key="news_hub",
        hub_payload=news_hub,
        cache=cache,
        today_str=today_str,
        now_iso=now_iso,
        publish_fn=pub_fn,
        soft_fail=soft_fail,
    )
    _save_json_atomic(cache_path, cache)

    bing_res: dict[str, Any] = {"ok": False, "reason": "skipped"}
    if not skip_bing:
        base = blog_url.rstrip("/")
        core_urls = [
            f"{base}/",
            matches_res.get("url") or "",
            news_res.get("url") or "",
            *[f"{base}{p}" for p in STATIC_PAGES],
        ]
        submit_fn = bing_submit_fn or submit_bing_webmaster_urls
        bing_res = submit_fn(
            [u for u in core_urls if u],
            site_url=base,
            api_key=resolved_env.get("BING_WEBMASTER_API_KEY", ""),
        )

    ok = matches_res.get("action") != "publish_failed" and news_res.get("action") != "publish_failed"
    return {
        "ok": ok,
        "date": today_str,
        "matches_hub": matches_res,
        "news_hub": news_res,
        "bing_submission": bing_res,
        "seo_pack_date": seo_pack["date"],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Publish/update daily evergreen SEO hubs on Blogger.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--soft-fail", action="store_true")
    parser.add_argument("--skip-bing", action="store_true")
    parser.add_argument("--max-leagues", type=int, default=8)
    args = parser.parse_args(argv)
    res = run_daily_evergreen_hubs(
        dry_run=args.dry_run,
        soft_fail=args.soft_fail,
        skip_bing=args.skip_bing,
        max_leagues=args.max_leagues,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
