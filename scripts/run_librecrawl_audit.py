# -*- coding: utf-8 -*-
"""Technical SEO & LibreCrawl-Compatible Auditor for Modaraj 360.

Audits `https://modaraj360.blogspot.com/` for Google Search/Discover readiness
(`max-image-preview:large`, `canonical`, `og:*`, JSON-LD, headings, Umami) and
verifies `https://kora-stream-cinema.pages.dev/` preserves `noindex`.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Sequence

import requests

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BLOGGER_URL = "https://modaraj360.blogspot.com/"
DEFAULT_PAGES_URL = "https://kora-stream-cinema.pages.dev/"
DEFAULT_AUDIT_OUT = ROOT / "data" / "librecrawl_audit.json"

_ROBOTS_RE = re.compile(r'<meta[^>]+name=["\']robots["\'][^>]+content=["\']([^"\']+)["\']|<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']robots["\']', re.IGNORECASE)
_CANONICAL_RE = re.compile(
    r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']+)["\']'
    r'|<link[^>]+href=["\']([^"\']+)["\'][^>]+rel=["\']canonical["\']',
    re.IGNORECASE,
)
_OG_TITLE_RE = re.compile(r'property=["\']og:title["\']', re.IGNORECASE)
_OG_IMG_RE = re.compile(r'property=["\']og:image["\']', re.IGNORECASE)
_JSON_LD_RE = re.compile(r'<script[^>]+type=["\']application/ld\+json["\']', re.IGNORECASE)
_H1_RE = re.compile(r"<h1\b", re.IGNORECASE)
_H2_RE = re.compile(r"<h2\b", re.IGNORECASE)
_UMAMI_RE = re.compile(r"data-website-id", re.IGNORECASE)


def audit_html_document(html_text: str, *, url: str) -> dict[str, Any]:
    """Run technical SEO & Google Discover checks on a Blogger HTML page."""
    robots_match = _ROBOTS_RE.search(html_text)
    robots_val = (robots_match.group(1) or robots_match.group(2) or "").lower() if robots_match else ""
    checks = {
        "has_robots": bool(robots_match),
        "index_follow": "index" in robots_val and "noindex" not in robots_val,
        "max_image_preview_large": "max-image-preview:large" in robots_val,
        "canonical": bool(_CANONICAL_RE.search(html_text)),
        "og_title": bool(_OG_TITLE_RE.search(html_text)),
        "og_image": bool(_OG_IMG_RE.search(html_text)),
        "json_ld": bool(_JSON_LD_RE.search(html_text)),
        "has_heading": bool(_H1_RE.search(html_text) or _H2_RE.search(html_text)),
        "umami_present": bool(_UMAMI_RE.search(html_text)),
    }
    required = ("max_image_preview_large", "canonical", "og_title", "has_heading")
    passed = all(checks[k] for k in required)
    return {"url": url, "passed": passed, "checks": checks}


def verify_pages_noindex(html_text: str, *, url: str = DEFAULT_PAGES_URL) -> dict[str, Any]:
    """Confirm kora-stream-cinema.pages.dev preserves DMCA noindex protection."""
    robots_match = _ROBOTS_RE.search(html_text)
    robots_val = (robots_match.group(1) or robots_match.group(2) or "").lower() if robots_match else ""
    return {
        "url": url,
        "noindex_preserved": "noindex" in robots_val,
        "robots": robots_val,
    }


def run_audit(
    *,
    blogger_url: str = DEFAULT_BLOGGER_URL,
    pages_url: str = DEFAULT_PAGES_URL,
    output_path: Path = DEFAULT_AUDIT_OUT,
    get_fn: Callable[..., Any] | None = None,
    soft_fail: bool = False,
) -> dict[str, Any]:
    """Fetch live Blogger & CF Pages HTML (plus optional LibreCrawl server) and emit audit JSON."""
    getter = get_fn or requests.get
    report: dict[str, Any] = {
        "audited_at": datetime.now(timezone.utc).isoformat(),
        "blogger": None,
        "pages_noindex_guard": None,
        "librecrawl_external": None,
        "ok": True,
    }

    try:
        b_resp = getter(blogger_url, headers={"User-Agent": "Modaraj360-SEO-Audit/1.0"}, timeout=20)
        b_resp.raise_for_status()
        report["blogger"] = audit_html_document(b_resp.text, url=blogger_url)
    except Exception as exc:
        if not soft_fail:
            raise
        report["blogger"] = {"url": blogger_url, "passed": False, "error": str(exc)}

    try:
        p_resp = getter(pages_url, headers={"User-Agent": "Modaraj360-SEO-Audit/1.0"}, timeout=20)
        p_resp.raise_for_status()
        report["pages_noindex_guard"] = verify_pages_noindex(p_resp.text, url=pages_url)
    except Exception as exc:
        if not soft_fail:
            raise
        report["pages_noindex_guard"] = {"url": pages_url, "noindex_preserved": False, "error": str(exc)}

    librecrawl_url = os.environ.get("LIBRECRAWL_URL", "").strip()
    if librecrawl_url:
        try:
            lc_resp = getter(f"{librecrawl_url.rstrip('/')}/api/status", timeout=10)
            report["librecrawl_external"] = {"url": librecrawl_url, "status_code": getattr(lc_resp, "status_code", None)}
        except Exception as exc:
            report["librecrawl_external"] = {"url": librecrawl_url, "error": str(exc)}

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Technical SEO & LibreCrawl-compatible audit for Modaraj 360.")
    parser.add_argument("--blogger-url", default=DEFAULT_BLOGGER_URL)
    parser.add_argument("--pages-url", default=DEFAULT_PAGES_URL)
    parser.add_argument("--soft-fail", action="store_true")
    args = parser.parse_args(argv)
    res = run_audit(blogger_url=args.blogger_url, pages_url=args.pages_url, soft_fail=args.soft_fail)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
