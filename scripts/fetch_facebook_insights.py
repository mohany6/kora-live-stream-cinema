# -*- coding: utf-8 -*-
"""Facebook Reels Video Insights & Performance Analytics Collector.

Pulls retention, views, impressions, and watch time for published video reels
via Meta Graph API (v25.0) and persists them to data/facebook_insights.json.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping

import requests

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.auto_blogger_publisher import load_env_vars
from scripts.auto_facebook_publisher import FB_CACHE_PATH, load_fb_cache

DEFAULT_INSIGHTS_OUTPUT = ROOT / "data" / "facebook_insights.json"
DEFAULT_FB_SEO_FEEDBACK_OUTPUT = ROOT / "data" / "fb_seo_feedback.json"
REELS_CACHE_PATH = ROOT / "data" / "published_facebook_reels.json"

INSIGHT_METRICS = [
    "total_video_views",
    "total_video_impressions",
    "total_video_avg_time_watched",
    "total_video_view_total_time",
]

PAGE_POST_INSIGHT_METRICS = [
    "post_impressions",
    "post_impressions_unique",
    "post_clicks",
    "post_reactions_by_type_total",
]


def fetch_reel_video_insights(
    video_id: str,
    access_token: str,
    *,
    api_version: str = "v25.0",
    get_fn: Callable[..., Any] | None = None,
    timeout: int = 20,
) -> dict[str, Any]:
    """Fetch video-level lifetime insights for an uploaded Reel."""
    getter = get_fn or requests.get
    url = f"https://graph.facebook.com/{api_version}/{video_id}/video_insights"
    params = {
        "metric": ",".join(INSIGHT_METRICS),
        "access_token": access_token,
    }

    try:
        resp = getter(url, params=params, timeout=timeout)
        data = resp.json() if hasattr(resp, "json") else {}
    except Exception as exc:
        return {"video_id": video_id, "error": str(exc), "metrics": {}}

    metrics: dict[str, int | float] = {}
    for item in data.get("data", []):
        m_name = item.get("name")
        values = item.get("values", [])
        if values and isinstance(values, list):
            val = values[0].get("value", 0)
            metrics[m_name] = val

    return {
        "video_id": video_id,
        "metrics": metrics,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }


def collect_all_reel_insights(
    reels_cache: Mapping[str, Any],
    access_token: str,
    *,
    output_path: Path | None = None,
    api_version: str = "v25.0",
    fetch_video_fn: Callable[..., dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Iterate all published reels in cache, aggregate views/impressions, and save report."""
    fetcher = fetch_video_fn or fetch_reel_video_insights
    posts = reels_cache.get("posts", {})

    videos_report: dict[str, Any] = {}
    total_views = 0
    total_impressions = 0

    for key, info in posts.items():
        if not isinstance(info, Mapping):
            continue
        video_id = str(info.get("video_id") or "").strip()
        if not video_id:
            continue

        res = fetcher(video_id, access_token, api_version=api_version)
        videos_report[key] = res
        m = res.get("metrics", {})
        total_views += int(m.get("total_video_views") or 0)
        total_impressions += int(m.get("total_video_impressions") or 0)

    summary = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "total_videos": len(videos_report),
        "total_views": total_views,
        "total_impressions": total_impressions,
        "videos": videos_report,
    }

    out_file = output_path or DEFAULT_INSIGHTS_OUTPUT
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


def fetch_page_post_insights(
    post_id: str,
    access_token: str,
    *,
    api_version: str = "v25.0",
    get_fn: Callable[..., Any] | None = None,
    timeout: int = 20,
) -> dict[str, Any]:
    """Fetch Page post-level insights (impressions, reach, clicks, reactions) via Graph API."""
    getter = get_fn or requests.get
    url = f"https://graph.facebook.com/{api_version}/{post_id}/insights"
    params = {
        "metric": ",".join(PAGE_POST_INSIGHT_METRICS),
        "access_token": access_token,
    }
    try:
        resp = getter(url, params=params, timeout=timeout)
        data = resp.json() if hasattr(resp, "json") else {}
    except Exception as exc:
        return {"post_id": post_id, "error": str(exc), "metrics": {}}

    metrics: dict[str, Any] = {}
    for item in data.get("data", []):
        m_name = item.get("name")
        values = item.get("values", [])
        if m_name and isinstance(values, list) and values:
            metrics[m_name] = values[0].get("value", 0)
    return {
        "post_id": post_id,
        "metrics": metrics,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }


def collect_page_post_insights(
    fb_cache: Mapping[str, Any],
    access_token: str,
    *,
    output_path: Path | None = None,
    api_version: str = "v25.0",
    fetch_post_fn: Callable[..., dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Aggregate reach & clicks across published Facebook Page posts into data/fb_seo_feedback.json."""
    fetcher = fetch_post_fn or fetch_page_post_insights
    posts = fb_cache.get("posts", {})
    report: dict[str, Any] = {}
    total_impressions = 0
    total_clicks = 0

    for key, info in posts.items():
        if not isinstance(info, Mapping):
            continue
        post_id = str(info.get("post_id") or "").strip()
        if not post_id:
            continue
        res = fetcher(post_id, access_token, api_version=api_version)
        m = res.get("metrics", {})
        report[key] = {
            "kind": info.get("kind") or "match",
            "post_id": post_id,
            "metrics": m,
        }
        total_impressions += int(m.get("post_impressions") or 0)
        total_clicks += int(m.get("post_clicks") or 0)

    summary = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "total_posts": len(report),
        "total_impressions": total_impressions,
        "total_clicks": total_clicks,
        "posts": report,
    }
    out_file = output_path or DEFAULT_FB_SEO_FEEDBACK_OUTPUT
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Collect Facebook Reels and Page Post Insights.")
    parser.add_argument("--include-page-posts", action="store_true")
    parser.add_argument("--soft-fail", action="store_true")
    args = parser.parse_args(argv)

    env = load_env_vars()
    token = (os.environ.get("FB_PAGE_ACCESS_TOKEN") or env.get("FB_PAGE_ACCESS_TOKEN") or "").strip()
    if not token:
        msg = "FB_PAGE_ACCESS_TOKEN not found in environment."
        if args.soft_fail:
            print(f"::warning title=Facebook Insights Skipped::{msg}")
            return 0
        print(f"[!] {msg}")
        return 1

    cache = load_fb_cache(REELS_CACHE_PATH)
    print(f"[*] Collecting insights for {len(cache.get('posts', {}))} reels...")
    summary = collect_all_reel_insights(cache, token)
    print(
        f"[+] Done. Processed {summary['total_videos']} videos | "
        f"Total Views: {summary['total_views']} | Total Impressions: {summary['total_impressions']}"
    )
    if args.include_page_posts:
        fb_cache = load_fb_cache(FB_CACHE_PATH)
        p_summary = collect_page_post_insights(fb_cache, token)
        print(
            f"[+] Page Posts: {p_summary['total_posts']} | "
            f"Impressions: {p_summary['total_impressions']} | Clicks: {p_summary['total_clicks']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
