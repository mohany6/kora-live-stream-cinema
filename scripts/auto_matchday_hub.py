# -*- coding: utf-8 -*-
"""Automated Daily Matchday News & Schedule Hub Publisher (In-Place PATCH, Zero Email Fallback)."""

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

from live_score.domain.facebook_seo import build_utm_url, optimize_facebook_caption, score_facebook_seo
from live_score.domain.matchday_hub_generator import DEFAULT_BLOG_URL, generate_matchday_hub
from live_score.domain.seo_engine import collect_site_link_inventory, load_seo_feedback, score_article_seo
from scripts.auto_blogger_publisher import (
    _get_setting,
    blogger_api_is_configured,
    get_top_trending_matches,
    load_env_vars,
    publish_article_via_blogger_api,
)

HUBS_CACHE_PATH = ROOT / "data" / "published_hubs.json"


def load_hubs_cache(path: Path = HUBS_CACHE_PATH) -> dict[str, Any]:
    if not path.exists():
        return {"hubs": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("hubs"), dict):
            return data
    except (OSError, ValueError, TypeError):
        pass
    return {"hubs": {}}


def save_hubs_cache(data: Mapping[str, Any], path: Path = HUBS_CACHE_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def run_matchday_hub_publisher(
    *,
    matches: Sequence[Mapping[str, Any]] | None = None,
    cache_path: Path = HUBS_CACHE_PATH,
    env_vars: Mapping[str, str] | None = None,
    dry_run: bool = False,
    soft_fail: bool = False,
    now: datetime | None = None,
    blogger_publish_fn: Callable[..., bool | None] | None = None,
) -> dict[str, Any]:
    """Generate and publish/update-in-place today's Daily Matchday Hub on Blogger."""
    resolved_env = dict(env_vars) if env_vars is not None else {**load_env_vars(), **os.environ}
    current_now = now or datetime.now(timezone.utc)
    if current_now.tzinfo is None:
        current_now = current_now.replace(tzinfo=timezone.utc)
    today_str = current_now.strftime("%Y-%m-%d")

    match_list = list(matches) if matches is not None else get_top_trending_matches(limit=12, now=current_now)
    if not match_list:
        return {"ok": True, "action": "no_matches_today", "date": today_str}

    inventory = collect_site_link_inventory(ROOT / "data")
    hub = generate_matchday_hub(match_list, date_str=today_str, inventory=inventory)
    seo_res = score_article_seo(
        title=hub["title"],
        slug=hub["slug"],
        html_content=hub["content"],
        entities=hub["entities"],
        seo_feedback=load_seo_feedback(),
        min_words=100,
    )

    fb_caption = optimize_facebook_caption(
        f"جدول مباريات اليوم {today_str}: {hub['title']}",
        entities=hub["entities"],
        cta_question="ما هي أقوى مواجهة في جدول مباريات اليوم برأيك؟",
        hashtags=["مباريات_اليوم", "مدرج_360", *hub["entities"]],
    )

    if dry_run:
        return {
            "ok": True,
            "action": "dry_run",
            "date": today_str,
            "title": hub["title"],
            "seo_score": seo_res["score"],
            "fb_caption_preview": fb_caption,
        }

    # Hard-disable email fallback: Hubs require Blogger API v3 PATCH (existing_post_id).
    if blogger_publish_fn is None and not blogger_api_is_configured(resolved_env):
        msg = "Blogger API v3 OAuth not configured; skipping Matchday Hub (email fallback disabled to prevent duplicate URLs)."
        if soft_fail:
            print(f"::warning title=Matchday Hub Skipped::{msg}")
            return {"ok": True, "action": "skipped_no_blogger_oauth", "date": today_str}
        raise RuntimeError(msg)

    cache_data = load_hubs_cache(cache_path)
    hubs = cache_data.setdefault("hubs", {})
    existing = hubs.get(today_str) if isinstance(hubs.get(today_str), Mapping) else None
    if existing and existing.get("hub_hash") == hub["hub_hash"]:
        return {"ok": True, "action": "unchanged_skipped", "date": today_str, "url": existing.get("url")}

    existing_post_id = str(existing.get("post_id") or "").strip() if existing else None
    out_meta: dict[str, Any] = {}
    pub_fn = blogger_publish_fn or publish_article_via_blogger_api
    ok = pub_fn(
        hub["title"],
        hub["content"],
        labels=["مباريات اليوم", "جدول المباريات"],
        out_meta=out_meta,
        slug=hub["slug"],
        existing_post_id=existing_post_id or None,
    )
    if not ok:
        if soft_fail:
            return {"ok": False, "action": "publish_failed", "date": today_str}
        raise RuntimeError("Blogger API publish failed for Matchday Hub.")

    hub_url = str(out_meta.get("url") or (existing or {}).get("url") or DEFAULT_BLOG_URL)
    post_id = str(out_meta.get("post_id") or existing_post_id or "")
    action = "updated_in_place" if existing_post_id else "created"

    hubs[today_str] = {
        "title": hub["title"],
        "slug": hub["slug"],
        "url": hub_url,
        "post_id": post_id,
        "hub_hash": hub["hub_hash"],
        "match_count": hub["match_count"],
        "seo_score": seo_res["score"],
        "utm_first_comment": build_utm_url(hub_url, campaign=f"hub_{today_str.replace('-', '')}"),
        "updated_at": current_now.isoformat(),
    }
    save_hubs_cache(cache_data, cache_path)
    fb_seo = score_facebook_seo(fb_caption, entities=hub["entities"], first_comment=hubs[today_str]["utm_first_comment"])

    return {
        "ok": True,
        "action": action,
        "date": today_str,
        "url": hub_url,
        "post_id": post_id,
        "seo_score": seo_res["score"],
        "fb_seo_score": fb_seo["score"],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Automated Daily Matchday Hub Publisher.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--soft-fail", action="store_true")
    args = parser.parse_args(argv)
    res = run_matchday_hub_publisher(dry_run=args.dry_run, soft_fail=args.soft_fail)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
