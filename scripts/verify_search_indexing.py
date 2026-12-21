# -*- coding: utf-8 -*-
"""Verify live Blogger sitemaps, 3-page on-page SEO, GSC Index Status & Search Analytics rankings."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence
from urllib.parse import quote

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
GSC_SEARCH_ANALYTICS_BASE = "https://www.googleapis.com/webmasters/v3/sites"

CORE_TRACKED_PAGES: tuple[tuple[str, str], ...] = (
    ("main", f"{DEFAULT_SITE_URL}/"),
    ("matches_hub", f"{DEFAULT_SITE_URL}/2026/12/today-matches-standings-stats-live.html"),
    ("news_hub", f"{DEFAULT_SITE_URL}/2026/12/today-football-news-verified-live.html"),
)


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


def audit_page_seo(html_text: str, url: str) -> dict[str, Any]:
    """Audit on-page SEO signals for one live HTML page."""
    raw = html_text or ""
    title_match = re.search(r"(?is)<title\b[^>]*>(.*?)</title>", raw)
    title = re.sub(r"\s+", " ", title_match.group(1)).strip() if title_match else ""

    desc_match = re.search(
        r"""(?is)<meta[^>]*name=["']description["'][^>]*content=["']([^"']*)["']|<meta[^>]*content=["']([^"']*)["'][^>]*name=["']description["']""",
        raw,
    )
    description = ((desc_match.group(1) or desc_match.group(2) or "").strip()) if desc_match else ""

    h1_count = len(re.findall(r"(?is)<h1\b[^>]*>", raw))
    h2_count = len(re.findall(r"(?is)<h2\b[^>]*>", raw))
    json_ld_count = len(re.findall(r"""application/ld\+json""", raw, flags=re.IGNORECASE))

    body_match = re.search(r"(?is)<body\b[^>]*>(.*?)</body>", raw)
    body = body_match.group(1) if body_match else raw
    visible = re.sub(r"(?is)<script.*?</script>|<style.*?</style>|<[^>]+>", " ", body)
    word_count = len([w for w in re.split(r"\s+", visible.strip()) if w])

    head_audit = audit_head_og_and_robots(raw)
    return {
        "url": url,
        "title": title,
        "title_length": len(title),
        "description": description[:220],
        "word_count": word_count,
        "h1_count": h1_count,
        "h2_count": h2_count,
        "json_ld_count": json_ld_count,
        "head_audit": head_audit,
        "passed": bool(head_audit.get("passed")) and h1_count >= 1 and json_ld_count >= 1,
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
            index_res = (body.get("inspectionResult") or {}).get("indexStatusResult") or {}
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


def fetch_gsc_rank_report(
    *,
    site_url: str,
    access_token: str,
    days: int = 28,
    post_fn: Callable[..., Any] | None = None,
    timeout: int = 20,
    today: datetime | None = None,
) -> dict[str, Any]:
    """Fetch Search Console page + query rankings (clicks, impressions, CTR, position)."""
    end_dt = (today or datetime.now(timezone.utc)).date()
    start_dt = end_dt - timedelta(days=max(1, int(days)))
    encoded_site = quote(f"{site_url.rstrip('/')}/", safe="")
    endpoint = f"{GSC_SEARCH_ANALYTICS_BASE}/{encoded_site}/searchAnalytics/query"

    poster = post_fn or requests.post
    try:
        resp = poster(
            endpoint,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            },
            json={
                "startDate": start_dt.isoformat(),
                "endDate": end_dt.isoformat(),
                "dimensions": ["page", "query"],
                "rowLimit": 250,
            },
            timeout=timeout,
        )
        status = int(getattr(resp, "status_code", 0))
        if status >= 400:
            return {"ok": False, "status_code": status, "by_page": {}, "top_queries": []}
        body = resp.json() if hasattr(resp, "json") else {}
    except Exception as exc:
        return {"ok": False, "error": str(exc), "by_page": {}, "top_queries": []}

    rows = body.get("rows") or []
    by_page_acc: dict[str, dict[str, Any]] = {}
    query_acc: dict[str, dict[str, Any]] = {}
    total_clicks = 0
    total_impressions = 0

    for row in rows:
        keys = row.get("keys") or []
        if len(keys) < 2:
            continue
        page_url, query = str(keys[0]), str(keys[1])
        clicks = int(row.get("clicks") or 0)
        impressions = int(row.get("impressions") or 0)
        ctr = float(row.get("ctr") or 0.0)
        position = float(row.get("position") or 0.0)

        total_clicks += clicks
        total_impressions += impressions

        p_entry = by_page_acc.setdefault(
            page_url,
            {"clicks": 0, "impressions": 0, "weighted_pos": 0.0, "top_queries": []},
        )
        p_entry["clicks"] += clicks
        p_entry["impressions"] += impressions
        p_entry["weighted_pos"] += position * max(impressions, 1)
        p_entry["top_queries"].append(
            {
                "query": query,
                "clicks": clicks,
                "impressions": impressions,
                "ctr": round(ctr, 4),
                "position": round(position, 2),
            }
        )

        q_entry = query_acc.setdefault(
            query,
            {"clicks": 0, "impressions": 0, "weighted_pos": 0.0},
        )
        q_entry["clicks"] += clicks
        q_entry["impressions"] += impressions
        q_entry["weighted_pos"] += position * max(impressions, 1)

    by_page: dict[str, dict[str, Any]] = {}
    for page_url, acc in by_page_acc.items():
        denom = max(acc["impressions"], 1)
        sorted_q = sorted(acc["top_queries"], key=lambda x: (x["impressions"], x["clicks"]), reverse=True)[:10]
        by_page[page_url] = {
            "clicks": acc["clicks"],
            "impressions": acc["impressions"],
            "avg_position": round(acc["weighted_pos"] / denom, 2),
            "top_queries": sorted_q,
        }

    top_queries = [
        {
            "query": q,
            "clicks": acc["clicks"],
            "impressions": acc["impressions"],
            "avg_position": round(acc["weighted_pos"] / max(acc["impressions"], 1), 2),
        }
        for q, acc in query_acc.items()
    ]
    top_queries.sort(key=lambda x: (x["impressions"], x["clicks"]), reverse=True)

    return {
        "ok": True,
        "window_days": int(days),
        "start_date": start_dt.isoformat(),
        "end_date": end_dt.isoformat(),
        "total_clicks": total_clicks,
        "total_impressions": total_impressions,
        "by_page": by_page,
        "top_queries": top_queries[:25],
    }


def _format_summary_markdown(report: Mapping[str, Any]) -> str:
    lines = [
        "## Modaraj 360 — 3-Page Google Rank & Indexing Report",
        "",
        f"- **Generated:** `{report.get('checked_at', '')}`",
        f"- **sitemap.xml URLs:** `{(report.get('sitemaps', {}).get('sitemap.xml') or {}).get('url_count', 0)}`",
        "",
        "| Page | Words | Title Len | OG Clean | GSC Status | Clicks | Impr. | Avg Pos. |",
        "| :--- | :---: | :---: | :---: | :--- | :---: | :---: | :---: |",
    ]
    inspect_map = {
        str(item.get("url")): item
        for item in (report.get("gsc_inspection") or [])
        if isinstance(item, Mapping)
    }
    rank_by_page = ((report.get("gsc_rankings") or {}).get("by_page") or {})
    for key, page_url in CORE_TRACKED_PAGES:
        p = (report.get("pages_audit") or {}).get(key) or {}
        insp = inspect_map.get(page_url) or {}
        rnk = rank_by_page.get(page_url) or {}
        og_ok = "✅" if (p.get("head_audit") or {}).get("passed") else "❌"
        gsc_status = insp.get("coverage_state") or insp.get("verdict") or "n/a"
        lines.append(
            f"| `{key}` | {p.get('word_count', 0)} | {p.get('title_length', 0)} | {og_ok} | "
            f"{gsc_status} | {rnk.get('clicks', 0)} | {rnk.get('impressions', 0)} | {rnk.get('avg_position', '-')} |"
        )
    return "\n".join(lines) + "\n"


def verify_site_indexing(
    *,
    site_url: str = DEFAULT_SITE_URL,
    env_vars: Mapping[str, str] | None = None,
    get_fn: Callable[..., Any] | None = None,
    post_fn: Callable[..., Any] | None = None,
    extra_urls: Sequence[str] = (),
    days: int = 28,
) -> dict[str, Any]:
    resolved_env = dict(env_vars) if env_vars is not None else {**load_env_vars(), **os.environ}
    getter = get_fn or requests.get
    base = site_url.rstrip("/")

    report: dict[str, Any] = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "site_url": base,
        "sitemaps": {},
        "head_audit": {},
        "pages_audit": {},
        "gsc_inspection": None,
        "gsc_rankings": None,
    }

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

    for key, page_url in CORE_TRACKED_PAGES:
        target_url = f"{base}/" if key == "main" else page_url
        try:
            resp = getter(target_url, timeout=15)
            audit = audit_page_seo(getattr(resp, "text", ""), target_url)
            report["pages_audit"][key] = audit
            if key == "main":
                report["head_audit"] = audit["head_audit"]
        except Exception as exc:
            report["pages_audit"][key] = {"url": target_url, "passed": False, "error": str(exc)}
            if key == "main":
                report["head_audit"] = {"passed": False, "error": str(exc)}

    refresh_token = str(resolved_env.get("GSC_REFRESH_TOKEN") or "").strip()
    client_id = str(resolved_env.get("GSC_CLIENT_ID") or resolved_env.get("BLOGGER_CLIENT_ID") or "").strip()
    client_secret = str(resolved_env.get("GSC_CLIENT_SECRET") or resolved_env.get("BLOGGER_CLIENT_SECRET") or "").strip()
    if refresh_token and client_id and client_secret:
        token = _exchange_oauth_refresh_token(client_id, client_secret, refresh_token)
        if token:
            core_urls = [u for _, u in CORE_TRACKED_PAGES]
            targets = list(dict.fromkeys([*core_urls, *extra_urls]))
            report["gsc_inspection"] = inspect_gsc_urls(
                targets,
                site_url=base,
                access_token=token,
                post_fn=post_fn,
            )
            report["gsc_rankings"] = fetch_gsc_rank_report(
                site_url=base,
                access_token=token,
                days=days,
                post_fn=post_fn,
            )
        else:
            report["gsc_error"] = "oauth_refresh_failed"

    posts_count = int(report["sitemaps"].get("sitemap.xml", {}).get("url_count", 0))
    report["ok"] = bool(report["head_audit"].get("passed")) and posts_count > 0
    return report


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify Blogger sitemaps, 3-page SEO, and GSC rankings.")
    parser.add_argument("--site-url", default=DEFAULT_SITE_URL)
    parser.add_argument("--output", default="", help="Optional path to write JSON report")
    parser.add_argument("--days", type=int, default=28)
    args = parser.parse_args(argv)

    res = verify_site_indexing(site_url=args.site_url, days=args.days)
    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY", "").strip()
    if summary_path:
        try:
            with open(summary_path, "a", encoding="utf-8") as fh:
                fh.write(_format_summary_markdown(res))
        except OSError:
            pass

    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
