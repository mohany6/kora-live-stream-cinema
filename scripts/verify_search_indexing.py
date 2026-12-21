# -*- coding: utf-8 -*-
"""Verify live Blogger sitemaps, OG/robots head hygiene, and optional GSC URL Inspection."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import requests

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.auto_blogger_publisher import _exchange_oauth_refresh_token, load_env_vars

DEFAULT_SITE_URL = "https://modaraj360.blogspot.com"
GSC_INSPECT_ENDPOINT = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"


def _parse_sitemap_urls(xml_text: str) -> list[str]:
    if not xml_text or not xml_text.strip():
        return []
    try:
        root = ET.fromstring(xml_text.strip())
    except ET.ParseError:
        return []
    urls: list[str] = []
    for elem in root.iter():
        if elem.tag.rsplit("}", 1)[-1].lower() == "loc" and (elem.text or "").strip():
            urls.append(elem.text.strip())
    return urls


def audit_head_og_and_robots(html_text: str) -> dict[str, Any]:
    head_match = re.search(r"(?is)<head\b[^>]*>(.*?)</head>", html_text or "")
    head = head_match.group(1) if head_match else (html_text or "")

    og_counts: dict[str, int] = {}
    for prop in ("og:title", "og:url", "og:description"):
        pattern = rf"""property=["']{re.escape(prop)}["']"""
        og_counts[prop] = len(re.findall(pattern, head, flags=re.IGNORECASE))

    robots_match = re.search(r"""<meta[^>]*name=["']robots["'][^>]*>""", head, flags=re.IGNORECASE)
    robots_tag = robots_match.group(0) if robots_match else ""
    robots_low = robots_tag.lower()

    has_index_follow = "index" in robots_low and "noindex" not in robots_low and "follow" in robots_low
    has_max_img_large = "max-image-preview:large" in robots_low
    duplicate_og = {k: v for k, v in og_counts.items() if v > 1}

    return {
        "og_counts": og_counts,
        "duplicate_og": duplicate_og,
        "has_index_follow": has_index_follow,
        "has_max_image_preview_large": has_max_img_large,
        "passed": (not duplicate_og) and has_index_follow and has_max_img_large,
    }


def inspect_gsc_urls(
    urls: Sequence[str],
    *,
    site_url: str,
    access_token: str,
    post_fn: Callable[..., Any] | None = None,
    timeout: int = 20,
) -> list[dict[str, Any]]:
    poster = post_fn or requests.post
    results: list[dict[str, Any]] = []
    for url in urls:
        try:
            resp = poster(
                GSC_INSPECT_ENDPOINT,
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                },
                json={"inspectionUrl": url, "siteUrl": f"{site_url.rstrip('/')}/"},
                timeout=timeout,
            )
            status = int(getattr(resp, "status_code", 0))
            if status >= 400:
                results.append({"url": url, "ok": False, "status_code": status})
                continue
            body = resp.json() if hasattr(resp, "json") else {}
            index_res = ((body.get("inspectionResult") or {}).get("indexStatusResult") or {})
            results.append(
                {
                    "url": url,
                    "ok": True,
                    "verdict": index_res.get("verdict"),
                    "coverage_state": index_res.get("coverageState"),
                    "last_crawl_time": index_res.get("lastCrawlTime"),
                }
            )
        except Exception as exc:
            results.append({"url": url, "ok": False, "error": str(exc)})
    return results


def verify_site_indexing(
    *,
    site_url: str = DEFAULT_SITE_URL,
    env_vars: Mapping[str, str] | None = None,
    get_fn: Callable[..., Any] | None = None,
    post_fn: Callable[..., Any] | None = None,
    extra_urls: Sequence[str] = (),
) -> dict[str, Any]:
    resolved_env = dict(env_vars) if env_vars is not None else {**load_env_vars(), **os.environ}
    getter = get_fn or requests.get
    base = site_url.rstrip("/")

    report: dict[str, Any] = {"site_url": base, "sitemaps": {}, "head_audit": {}, "gsc_inspection": None}

    for sm_name in ("sitemap.xml", "sitemap-pages.xml"):
        try:
            r = getter(f"{base}/{sm_name}", timeout=15)
            urls = _parse_sitemap_urls(getattr(r, "text", ""))
            report["sitemaps"][sm_name] = {
                "status_code": int(getattr(r, "status_code", 0)),
                "url_count": len(urls),
                "urls": urls[:20],
            }
        except Exception as exc:
            report["sitemaps"][sm_name] = {"status_code": 0, "url_count": 0, "error": str(exc)}

    try:
        home_resp = getter(f"{base}/", timeout=15)
        report["head_audit"] = audit_head_og_and_robots(getattr(home_resp, "text", ""))
    except Exception as exc:
        report["head_audit"] = {"passed": False, "error": str(exc)}

    refresh_token = str(resolved_env.get("GSC_REFRESH_TOKEN") or "").strip()
    client_id = str(resolved_env.get("GSC_CLIENT_ID") or resolved_env.get("BLOGGER_CLIENT_ID") or "").strip()
    client_secret = str(resolved_env.get("GSC_CLIENT_SECRET") or resolved_env.get("BLOGGER_CLIENT_SECRET") or "").strip()
    if refresh_token and client_id and client_secret:
        token = _exchange_oauth_refresh_token(client_id, client_secret, refresh_token)
        if token:
            sm_urls = report["sitemaps"].get("sitemap.xml", {}).get("urls", [])
            page_urls = report["sitemaps"].get("sitemap-pages.xml", {}).get("urls", [])
            targets = list(dict.fromkeys([f"{base}/", *sm_urls[:4], *page_urls[:3], *extra_urls]))
            report["gsc_inspection"] = inspect_gsc_urls(
                targets,
                site_url=base,
                access_token=token,
                post_fn=post_fn,
            )

    posts_count = int(report["sitemaps"].get("sitemap.xml", {}).get("url_count", 0))
    report["ok"] = bool(report["head_audit"].get("passed")) and posts_count > 0
    return report


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify Blogger sitemaps, OG tags, robots, and GSC status.")
    parser.add_argument("--site-url", default=DEFAULT_SITE_URL)
    args = parser.parse_args(argv)
    res = verify_site_indexing(site_url=args.site_url)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
