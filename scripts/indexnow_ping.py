# -*- coding: utf-8 -*-
"""IndexNow Instant Indexing Client & Dynamic Sitemap Generator for Cloudflare Pages."""

from __future__ import annotations

import argparse
import os
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Sequence
from urllib.parse import urlsplit

import requests

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_HOST = "kora-stream-cinema.pages.dev"
DEFAULT_SITEMAP_PATH = ROOT / "frontend" / "public" / "sitemap.xml"
INDEXNOW_ENDPOINT = "https://api.indexnow.org/indexnow"


def submit_indexnow_urls(
    urls: Sequence[str],
    *,
    host: str = DEFAULT_HOST,
    key: str = "",
    key_location: str | None = None,
    post_fn: Callable[..., Any] | None = None,
    timeout: int = 20,
) -> dict[str, Any]:
    """Submit a batch of same-host URLs to IndexNow (Bing, Yandex, Seznam, Naver)."""
    clean_key = str(key or "").strip()
    if not clean_key:
        return {"ok": False, "reason": "missing_key", "submitted_count": 0}

    clean_host = host.strip().lower()
    filtered_urls: list[str] = []
    seen: set[str] = set()
    for raw_url in urls:
        u = str(raw_url or "").strip()
        if not u or u in seen:
            continue
        parsed = urlsplit(u)
        if parsed.scheme in ("http", "https") and parsed.netloc.lower() == clean_host:
            filtered_urls.append(u)
            seen.add(u)

    if not filtered_urls:
        return {"ok": False, "reason": "no_matching_host_urls", "submitted_count": 0}

    resolved_key_loc = key_location or f"https://{clean_host}/{clean_key}.txt"
    payload = {
        "host": clean_host,
        "key": clean_key,
        "keyLocation": resolved_key_loc,
        "urlList": filtered_urls,
    }

    poster = post_fn or requests.post
    try:
        resp = poster(
            INDEXNOW_ENDPOINT,
            json=payload,
            headers={"Content-Type": "application/json; charset=utf-8"},
            timeout=timeout,
        )
        status = int(getattr(resp, "status_code", 0))
        ok = status in (200, 202)
        return {
            "ok": ok,
            "status_code": status,
            "submitted_count": len(filtered_urls),
            "urls": filtered_urls,
        }
    except Exception as exc:
        return {"ok": False, "reason": str(exc), "submitted_count": 0}


BING_SUBMIT_URLBATCH_ENDPOINT = "https://ssl.bing.com/webmaster/api.svc/json/SubmitUrlbatch"


def submit_bing_webmaster_urls(
    urls: Sequence[str],
    *,
    site_url: str = "https://modaraj360.blogspot.com",
    api_key: str = "",
    post_fn: Callable[..., Any] | None = None,
    timeout: int = 20,
) -> dict[str, Any]:
    """Submit Blogger URLs directly to Bing Webmaster SubmitUrlbatch API (up to 500/batch)."""
    clean_key = str(api_key or os.environ.get("BING_WEBMASTER_API_KEY") or "").strip()
    if not clean_key:
        return {"ok": False, "reason": "missing_bing_api_key", "submitted_count": 0}

    clean_site = site_url.strip().rstrip("/")
    site_host = urlsplit(clean_site).netloc.lower()
    batch: list[str] = []
    seen: set[str] = set()
    for raw_url in urls:
        u = str(raw_url or "").strip()
        if not u or u in seen:
            continue
        parsed = urlsplit(u)
        if parsed.scheme in ("http", "https") and parsed.netloc.lower() == site_host:
            batch.append(u)
            seen.add(u)
        if len(batch) >= 500:
            break

    if not batch:
        return {"ok": False, "reason": "no_matching_site_urls", "submitted_count": 0}

    poster = post_fn or requests.post
    try:
        resp = poster(
            f"{BING_SUBMIT_URLBATCH_ENDPOINT}?apikey={clean_key}",
            json={"siteUrl": clean_site, "urlList": batch},
            headers={"Content-Type": "application/json; charset=utf-8"},
            timeout=timeout,
        )
        status = int(getattr(resp, "status_code", 0))
        return {
            "ok": status in (200, 202),
            "status_code": status,
            "submitted_count": len(batch),
            "urls": batch,
        }
    except Exception as exc:
        return {"ok": False, "reason": str(exc), "submitted_count": 0}


def generate_sitemap_xml(
    urls: Sequence[str],
    output_path: Path = DEFAULT_SITEMAP_PATH,
    *,
    lastmod: str | None = None,
) -> Path:
    """Write a valid Sitemaps 0.9 XML file for the given URLs."""
    ns = "http://www.sitemaps.org/schemas/sitemap/0.9"
    ET.register_namespace("", ns)
    urlset = ET.Element(f"{{{ns}}}urlset")
    stamp = lastmod or datetime.now(timezone.utc).strftime("%Y-%m-%d")

    seen: set[str] = set()
    for raw_url in urls:
        u = str(raw_url or "").strip()
        if not u or u in seen:
            continue
        seen.add(u)
        url_el = ET.SubElement(urlset, f"{{{ns}}}url")
        loc_el = ET.SubElement(url_el, f"{{{ns}}}loc")
        loc_el.text = u
        lm_el = ET.SubElement(url_el, f"{{{ns}}}lastmod")
        lm_el.text = stamp
        cf_el = ET.SubElement(url_el, f"{{{ns}}}changefreq")
        cf_el.text = "hourly" if u.rstrip("/").endswith(DEFAULT_HOST) else "daily"

    output_path.parent.mkdir(parents=True, exist_ok=True)
    tree = ET.ElementTree(urlset)
    ET.indent(tree, space="  ")
    tree.write(output_path, encoding="utf-8", xml_declaration=True)
    return output_path


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ping IndexNow for updated Kora Live Stream Cinema URLs.")
    parser.add_argument("--host", default=os.environ.get("INDEXNOW_HOST", DEFAULT_HOST))
    parser.add_argument("--key", default=os.environ.get("INDEXNOW_KEY", ""))
    parser.add_argument("urls", nargs="*", help="URLs to submit")
    args = parser.parse_args(argv)

    target_urls = list(args.urls) or [f"https://{args.host}/"]
    res = submit_indexnow_urls(target_urls, host=args.host, key=args.key)
    print(res)
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
