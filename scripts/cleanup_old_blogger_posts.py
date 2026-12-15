# -*- coding: utf-8 -*-
"""Safe Old-Post Cleanup Utility for Modaraj 360 Blogger (Dry-Run Default)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import requests

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.auto_blogger_publisher import _get_setting, _resolve_blogger_access_token, load_env_vars

STANDINGS_CACHE_PATH = ROOT / "data" / "published_standings.json"
ARTICLES_CACHE_PATH = ROOT / "data" / "published_articles.json"
NEWS_CACHE_PATH = ROOT / "data" / "published_news.json"
HUBS_CACHE_PATH = ROOT / "data" / "published_hubs.json"


def load_preserved_standings_ids(standings_path: Path = STANDINGS_CACHE_PATH) -> set[str]:
    """Return post_id values for evergreen League Standings posts."""
    if not standings_path.exists():
        return set()
    try:
        data = json.loads(standings_path.read_text(encoding="utf-8"))
        leagues = data.get("leagues") if isinstance(data, dict) else {}
        if not isinstance(leagues, Mapping):
            return set()
        return {
            str(entry.get("post_id")).strip()
            for entry in leagues.values()
            if isinstance(entry, Mapping) and entry.get("post_id")
        }
    except (OSError, ValueError, TypeError):
        return set()


def is_standings_post(post: Mapping[str, Any], preserved_ids: set[str]) -> bool:
    """Return True if a Blogger post is an evergreen League Standings post."""
    pid = str(post.get("id") or "").strip()
    if pid and pid in preserved_ids:
        return True
    url = str(post.get("url") or "").lower()
    if "-standings-table-live.html" in url:
        return True
    title = str(post.get("title") or "")
    if "جدول ترتيب" in title:
        return True
    return False


def list_all_blogger_posts(
    blog_id: str,
    token: str,
    *,
    get_fn: Callable[..., Any] | None = None,
    timeout: int = 20,
) -> list[dict[str, Any]]:
    """List all published posts on the Blogger blog via paginated API v3 GET."""
    getter = get_fn or requests.get
    endpoint = f"https://www.googleapis.com/blogger/v3/blogs/{blog_id}/posts"
    headers = {"Authorization": f"Bearer {token}"}
    posts: list[dict[str, Any]] = []
    page_token: str | None = None

    while True:
        params: dict[str, Any] = {
            "fetchBodies": "false",
            "maxResults": 100,
            "status": "live",
        }
        if page_token:
            params["pageToken"] = page_token
        resp = getter(endpoint, headers=headers, params=params, timeout=timeout)
        resp.raise_for_status()
        payload = resp.json() or {}
        items = payload.get("items") or []
        if isinstance(items, list):
            posts.extend(p for p in items if isinstance(p, dict))
        page_token = payload.get("nextPageToken")
        if not page_token:
            break

    return posts


def reset_publish_caches(
    *,
    articles_path: Path = ARTICLES_CACHE_PATH,
    news_path: Path = NEWS_CACHE_PATH,
    hubs_path: Path = HUBS_CACHE_PATH,
) -> list[str]:
    """Reset match/news/hub publish caches while preserving evergreen standings cache."""
    reset_targets = [
        (articles_path, {"articles": {}}),
        (news_path, {"items": {}}),
        (hubs_path, {"hubs": {}}),
    ]
    touched: list[str] = []
    for path, empty_obj in reset_targets:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(empty_obj, ensure_ascii=False, indent=2), encoding="utf-8")
        touched.append(str(path))
    return touched


def cleanup_blogger_posts(
    *,
    mode: str = "dry-run",
    include_standings: bool = False,
    reset_caches: bool = False,
    env_vars: Mapping[str, str] | None = None,
    standings_path: Path = STANDINGS_CACHE_PATH,
    articles_path: Path = ARTICLES_CACHE_PATH,
    news_path: Path = NEWS_CACHE_PATH,
    hubs_path: Path = HUBS_CACHE_PATH,
    get_fn: Callable[..., Any] | None = None,
    post_fn: Callable[..., Any] | None = None,
    delete_fn: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    """Safely inspect, revert to draft, or delete old Blogger posts."""
    clean_mode = (mode or "dry-run").strip().lower()
    if clean_mode not in {"dry-run", "revert", "delete"}:
        raise ValueError(f"Unsupported cleanup mode: {mode}")

    resolved_env = dict(env_vars) if env_vars is not None else {**load_env_vars(), **os.environ}
    blog_id = _get_setting("BLOGGER_BLOG_ID", resolved_env)
    token = _resolve_blogger_access_token(resolved_env)
    if not blog_id or not token:
        return {"ok": False, "reason": "missing_blogger_credentials", "mode": clean_mode}

    posts = list_all_blogger_posts(blog_id, token, get_fn=get_fn)
    preserved_ids = load_preserved_standings_ids(standings_path)

    preserved: list[dict[str, str]] = []
    targets: list[dict[str, str]] = []
    for p in posts:
        entry = {
            "id": str(p.get("id") or ""),
            "title": str(p.get("title") or ""),
            "url": str(p.get("url") or ""),
        }
        if not include_standings and is_standings_post(p, preserved_ids):
            preserved.append(entry)
        else:
            targets.append(entry)

    acted: list[str] = []
    errors: list[dict[str, str]] = []
    headers = {"Authorization": f"Bearer {token}"}
    poster = post_fn or requests.post
    deleter = delete_fn or requests.delete

    if clean_mode in {"revert", "delete"}:
        for item in targets:
            pid = item["id"]
            if not pid:
                continue
            try:
                if clean_mode == "revert":
                    resp = poster(
                        f"https://www.googleapis.com/blogger/v3/blogs/{blog_id}/posts/{pid}/revert",
                        headers=headers,
                        timeout=20,
                    )
                else:
                    resp = deleter(
                        f"https://www.googleapis.com/blogger/v3/blogs/{blog_id}/posts/{pid}",
                        headers=headers,
                        timeout=20,
                    )
                resp.raise_for_status()
                acted.append(pid)
            except Exception as exc:
                errors.append({"id": pid, "error": str(exc)})

    caches_reset: list[str] = []
    if reset_caches and clean_mode in {"revert", "delete"}:
        caches_reset = reset_publish_caches(
            articles_path=articles_path,
            news_path=news_path,
            hubs_path=hubs_path,
        )

    return {
        "ok": len(errors) == 0,
        "mode": clean_mode,
        "total_live_posts": len(posts),
        "preserved_count": len(preserved),
        "target_count": len(targets),
        "acted_count": len(acted),
        "preserved": preserved,
        "targets": targets[:30],
        "errors": errors,
        "caches_reset": caches_reset,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Clean up old Blogger posts safely (dry-run by default).")
    parser.add_argument("--mode", choices=["dry-run", "revert", "delete"], default="dry-run")
    parser.add_argument("--include-standings", action="store_true")
    parser.add_argument("--reset-caches", action="store_true")
    args = parser.parse_args(argv)
    res = cleanup_blogger_posts(
        mode=args.mode,
        include_standings=args.include_standings,
        reset_caches=args.reset_caches,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
