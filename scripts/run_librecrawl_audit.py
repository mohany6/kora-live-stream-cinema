# -*- coding: utf-8 -*-
"""Technical SEO & LibreCrawl-Compatible Auditor for Modaraj 360.

Audits `https://modaraj360.blogspot.com/` (or local preview HTML files) for Google
Search/Discover readiness, zero ad/cloaking leaks, single H1, meta description,
valid JSON-LD, nav/footer trust links, and verifies `kora-stream-cinema.pages.dev`
preserves `noindex`.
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

_ROBOTS_RE = re.compile(
    r'<meta[^>]+name=["\']robots["\'][^>]+content=["\']([^"\']+)["\']'
    r'|<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']robots["\']',
    re.IGNORECASE,
)
_META_DESC_RE = re.compile(
    r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)["\']'
    r'|<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']description["\']',
    re.IGNORECASE,
)
_CANONICAL_RE = re.compile(
    r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']+)["\']'
    r'|<link[^>]+href=["\']([^"\']+)["\'][^>]+rel=["\']canonical["\']',
    re.IGNORECASE,
)
_OG_TITLE_RE = re.compile(r'property=["\']og:title["\']', re.IGNORECASE)
_OG_IMG_RE = re.compile(
    r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']'
    r'|<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
    re.IGNORECASE,
)
_JSON_LD_BLOCK_RE = re.compile(
    r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.IGNORECASE | re.DOTALL,
)
_H1_RE = re.compile(r"<h1\b", re.IGNORECASE)
_H2_RE = re.compile(r"<h2\b", re.IGNORECASE)
_UMAMI_RE = re.compile(r"data-website-id", re.IGNORECASE)

_AD_LEAK_TOKENS = (
    "budgetezy.org",
    "asiafilm.org",
    "czernik.org",
    "capitalhospitals.org",
    "adsbygoogle",
)
_CLOAKING_TOKENS = (
    "issearchcrawler",
    "__koraiscrawler",
    "koraantiadblockmodal",
)


def _validate_all_json_ld(html_text: str) -> bool:
    blocks = _JSON_LD_BLOCK_RE.findall(html_text)
    if not blocks:
        return False
    for raw in blocks:
        try:
            parsed = json.loads(raw.strip())
        except ValueError:
            return False
        if not isinstance(parsed, (dict, list)):
            return False
    return True


def audit_html_document(
    html_text: str,
    *,
    url: str,
    expect_ads_disabled: bool = False,
) -> dict[str, Any]:
    """Run technical SEO & Google Discover checks on a Blogger HTML page."""
    robots_match = _ROBOTS_RE.search(html_text)
    robots_val = (robots_match.group(1) or robots_match.group(2) or "").lower() if robots_match else ""
    desc_match = _META_DESC_RE.search(html_text)
    desc_val = (desc_match.group(1) or desc_match.group(2) or "").strip() if desc_match else ""
    og_img_match = _OG_IMG_RE.search(html_text)
    og_img_val = (og_img_match.group(1) or og_img_match.group(2) or "").strip() if og_img_match else ""
    h1_count = len(_H1_RE.findall(html_text))
    lower_html = html_text.lower()

    checks = {
        "has_robots": bool(robots_match),
        "index_follow": "index" in robots_val and "noindex" not in robots_val,
        "max_image_preview_large": "max-image-preview:large" in robots_val,
        "canonical": bool(_CANONICAL_RE.search(html_text)),
        "og_title": bool(_OG_TITLE_RE.search(html_text)),
        "og_image": bool(og_img_val),
        "no_favicon_og_image": bool(og_img_val) and "favicon.ico" not in og_img_val.lower(),
        "json_ld": bool(_JSON_LD_BLOCK_RE.search(html_text)),
        "valid_json_ld": _validate_all_json_ld(html_text),
        "has_heading": bool(h1_count > 0 or _H2_RE.search(html_text)),
        "single_h1": h1_count == 1,
        "has_meta_description": bool(desc_val),
        "has_nav_and_footer": (
            "<nav" in lower_html
            and "<footer" in lower_html
            and "/p/360.html" in lower_html
            and "/p/blog-page.html" in lower_html
            and "/p/blog-page_08.html" in lower_html
        ),
        "zero_ad_leaks": not any(tok in lower_html for tok in _AD_LEAK_TOKENS),
        "zero_cloaking": not any(tok in lower_html for tok in _CLOAKING_TOKENS),
        "umami_present": bool(_UMAMI_RE.search(html_text)),
    }
    required = [
        "max_image_preview_large",
        "canonical",
        "og_title",
        "has_heading",
    ]
    if expect_ads_disabled:
        required.extend(
            [
                "index_follow",
                "single_h1",
                "has_meta_description",
                "valid_json_ld",
                "has_nav_and_footer",
                "no_favicon_og_image",
                "zero_ad_leaks",
                "zero_cloaking",
            ]
        )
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
    expect_ads_disabled: bool = False,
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
        report["blogger"] = audit_html_document(
            b_resp.text,
            url=blogger_url,
            expect_ads_disabled=expect_ads_disabled,
        )
        if expect_ads_disabled and not report["blogger"]["passed"]:
            report["ok"] = False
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
    parser.add_argument("--local-file", default="", help="Audit a local HTML preview file instead of live URLs.")
    parser.add_argument("--expect-ads-disabled", action="store_true")
    parser.add_argument("--soft-fail", action="store_true")
    args = parser.parse_args(argv)

    if args.local_file:
        path = Path(args.local_file)
        html_text = path.read_text(encoding="utf-8")
        res = audit_html_document(
            html_text,
            url=str(path),
            expect_ads_disabled=args.expect_ads_disabled,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res.get("passed") else 1

    res = run_audit(
        blogger_url=args.blogger_url,
        pages_url=args.pages_url,
        soft_fail=args.soft_fail,
        expect_ads_disabled=args.expect_ads_disabled,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
