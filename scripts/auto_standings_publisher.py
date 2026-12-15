# -*- coding: utf-8 -*-
"""Automated Evergreen League Standings Publisher (Blogger In-Place PATCH + 4:5 FB Poster)."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from live_score.adapters.livescore_v2 import EspnSoccerClient
from live_score.domain.facebook_poster import build_standings_poster_html, render_poster_png
from live_score.domain.facebook_seo import build_utm_url, optimize_facebook_caption, score_facebook_seo
from live_score.domain.seo_engine import collect_site_link_inventory, load_seo_feedback, score_article_seo
from live_score.domain.standings_publisher import (
    DEFAULT_BLOG_URL,
    PRIORITY_LEAGUES,
    generate_standings_article,
)
from scripts.auto_blogger_publisher import (
    _get_setting,
    blogger_api_is_configured,
    load_env_vars,
    publish_article_via_blogger_api,
)
from scripts.auto_facebook_publisher import FB_ASSETS_DIR, FB_CACHE_PATH, load_fb_cache, publish_photo_with_first_comment, save_fb_cache

STANDINGS_CACHE_PATH = ROOT / "data" / "published_standings.json"
FB_STANDINGS_COOLDOWN_HOURS = 12


def load_standings_cache(path: Path = STANDINGS_CACHE_PATH) -> dict[str, Any]:
    if not path.exists():
        return {"leagues": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("leagues"), dict):
            return data
    except (OSError, ValueError, TypeError):
        pass
    return {"leagues": {}}


def save_standings_cache(data: Mapping[str, Any], path: Path = STANDINGS_CACHE_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def _fb_league_cooldown_ok(fb_posts: Mapping[str, Any], league_slug: str, now: datetime) -> bool:
    entry = fb_posts.get(f"standings:{league_slug}")
    if not isinstance(entry, Mapping):
        return True
    raw = str(entry.get("published_at") or "").strip()
    if not raw:
        return True
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return (now - dt) >= timedelta(hours=FB_STANDINGS_COOLDOWN_HOURS)
    except ValueError:
        return True


def run_standings_publisher(
    *,
    leagues: Sequence[tuple[str, str]] = PRIORITY_LEAGUES,
    season: int | None = None,
    cache_path: Path = STANDINGS_CACHE_PATH,
    fb_cache_path: Path = FB_CACHE_PATH,
    assets_dir: Path = FB_ASSETS_DIR,
    env_vars: Mapping[str, str] | None = None,
    dry_run: bool = False,
    soft_fail: bool = False,
    now: datetime | None = None,
    fetch_standings_fn: Callable[[str, int], list[dict[str, Any]]] | None = None,
    fetch_scorers_fn: Callable[[str], list[dict[str, Any]]] | None = None,
    blogger_publish_fn: Callable[..., bool | None] | None = None,
    render_png_fn: Callable[[str, Path], Path] | None = None,
    fb_publish_fn: Callable[..., dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Update evergreen Blogger standings pages in-place and post 4:5 standings posters when changed."""
    resolved_env = dict(env_vars) if env_vars is not None else {**load_env_vars(), **os.environ}
    current_now = now or datetime.now(timezone.utc)
    if current_now.tzinfo is None:
        current_now = current_now.replace(tzinfo=timezone.utc)
    target_season = int(season or current_now.year)
    today_str = current_now.strftime("%Y-%m-%d")

    if not dry_run and blogger_publish_fn is None and not blogger_api_is_configured(resolved_env):
        msg = "Blogger API v3 OAuth not configured; skipping Evergreen Standings (email fallback disabled)."
        if soft_fail:
            print(f"::warning title=Standings Publisher Skipped::{msg}")
            return {"ok": True, "updated_count": 0, "reason": "skipped_no_blogger_oauth", "leagues": []}
        raise RuntimeError(msg)

    if fetch_standings_fn is not None:
        fetcher = fetch_standings_fn
        scorers_fetcher = fetch_scorers_fn or (lambda _slug: [])
    else:
        adapter = EspnSoccerClient()

        def fetcher(slug: str, s: int) -> list[dict[str, Any]]:
            rows = adapter.fetch_standings(slug, s)
            if not rows and s > 2020:
                rows = adapter.fetch_standings(slug, s - 1)
            return rows

        scorers_fetcher = fetch_scorers_fn or getattr(adapter, "fetch_top_scorers", None) or (lambda _slug: [])

    pub_fn = blogger_publish_fn or publish_article_via_blogger_api
    png_renderer = render_png_fn or render_poster_png
    fb_pub = fb_publish_fn or publish_photo_with_first_comment

    cache_data = load_standings_cache(cache_path)
    leagues_map = cache_data.setdefault("leagues", {})
    fb_cache = load_fb_cache(fb_cache_path)
    fb_posts = fb_cache.setdefault("posts", {})
    inventory = collect_site_link_inventory(ROOT / "data")
    seo_feedback = load_seo_feedback()

    updated_results: list[dict[str, Any]] = []
    fb_posts_this_run = 0
    max_fb_posts_per_run = 2
    blogger_writes_this_run = 0

    for league_slug, league_ar in leagues:
        try:
            rows = fetcher(league_slug, target_season)
        except Exception:
            rows = []
        if not rows:
            continue

        try:
            scorers = scorers_fetcher(league_slug)
        except Exception:
            scorers = []

        art = generate_standings_article(
            league_slug=league_slug,
            league_ar=league_ar,
            rows=rows,
            season=target_season,
            inventory=inventory,
            top_scorers=scorers,
        )
        existing = leagues_map.get(league_slug) if isinstance(leagues_map.get(league_slug), Mapping) else None
        blogger_unchanged = bool(existing and existing.get("standings_hash") == art["standings_hash"])
        needs_fb_catchup = f"standings:{league_slug}" not in fb_posts and fb_posts_this_run < max_fb_posts_per_run
        if blogger_unchanged and not needs_fb_catchup and not dry_run:
            continue

        seo_res = score_article_seo(
            title=art["title"],
            slug=art["slug"],
            html_content=art["content"],
            entities=art["entities"],
            seo_feedback=seo_feedback,
            min_words=80,
        )

        if dry_run:
            updated_results.append(
                {
                    "league_slug": league_slug,
                    "league_ar": league_ar,
                    "rows": len(rows),
                    "seo_score": seo_res["score"],
                    "dry_run": True,
                }
            )
            continue

        existing_post_id = str(existing.get("post_id") or "").strip() if existing else None
        out_meta: dict[str, Any] = {}
        if not blogger_unchanged:
            if blogger_publish_fn is None and blogger_writes_this_run > 0:
                time.sleep(2.0)
            ok = pub_fn(
                art["title"],
                art["content"],
                labels=["جدول الترتيب", league_ar],
                out_meta=out_meta,
                slug=art["slug"],
                existing_post_id=existing_post_id or None,
            )
            blogger_writes_this_run += 1
            if not ok:
                continue

        league_url = str(out_meta.get("url") or (existing or {}).get("url") or DEFAULT_BLOG_URL)
        post_id = str(out_meta.get("post_id") or existing_post_id or "")

        fb_posted = False
        page_id = _get_setting("FB_PAGE_ID", resolved_env)
        fb_token = _get_setting("FB_PAGE_ACCESS_TOKEN", resolved_env)
        if (
            page_id
            and fb_token
            and fb_posts_this_run < max_fb_posts_per_run
            and _fb_league_cooldown_ok(fb_posts, league_slug, current_now)
        ):
            fb_caption = optimize_facebook_caption(
                f"جدول ترتيب {league_ar} بعد مباريات اليوم — {art['leader']} في الصدارة!",
                entities=[league_ar, art["leader"], "جدول ترتيب"],
                cta_question=f"من سيتوج بلقب {league_ar} هذا الموسم برأيك؟",
                hashtags=[league_ar, "جدول_الترتيب", "مدرج_360", art["leader"]],
            )
            utm_link = build_utm_url(league_url, campaign=f"standings_{league_slug.replace('.', '_')}_{today_str.replace('-', '')}")
            first_comment = f"📊 شاهد جدول ترتيب {league_ar} الكامل وتفاصيل جميع المراكز عبر مدرج 360:\n🔗 {utm_link}"
            fb_seo = score_facebook_seo(fb_caption, entities=[league_ar, art["leader"]], first_comment=first_comment)
            if fb_seo["passed"]:
                try:
                    poster_html = build_standings_poster_html(league_ar=league_ar, rows=rows, date_label=today_str)
                    png_path = png_renderer(poster_html, assets_dir / f"standings_{league_slug.replace('.', '_')}.png")
                    fb_res = fb_pub(
                        page_id=page_id,
                        access_token=fb_token,
                        image_path=png_path,
                        caption=fb_caption,
                        first_comment=first_comment,
                    )
                    fb_posts[f"standings:{league_slug}"] = {
                        "kind": "standings",
                        "league_slug": league_slug,
                        "post_id": str((fb_res or {}).get("post_id") or ""),
                        "date": today_str,
                        "published_at": current_now.isoformat(),
                    }
                    save_fb_cache(fb_cache, fb_cache_path)
                    fb_posted = True
                    fb_posts_this_run += 1
                except Exception as exc:
                    if not soft_fail:
                        raise
                    print(f"::warning title=Facebook Standings Post Failed::{exc}")

        if not blogger_unchanged:
            leagues_map[league_slug] = {
                "league_ar": league_ar,
                "title": art["title"],
                "slug": art["slug"],
                "url": league_url,
                "post_id": post_id,
                "standings_hash": art["standings_hash"],
                "seo_score": seo_res["score"],
                "updated_at": current_now.isoformat(),
            }
            save_standings_cache(cache_data, cache_path)
            updated_results.append(
                {
                    "league_slug": league_slug,
                    "url": league_url,
                    "post_id": post_id,
                    "seo_score": seo_res["score"],
                    "fb_posted": fb_posted,
                }
            )

    return {"ok": True, "updated_count": len(updated_results), "leagues": updated_results}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Automated Evergreen League Standings Publisher.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--soft-fail", action="store_true")
    args = parser.parse_args(argv)
    res = run_standings_publisher(dry_run=args.dry_run, soft_fail=args.soft_fail)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
