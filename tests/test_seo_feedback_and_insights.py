# -*- coding: utf-8 -*-
"""TDD tests for $0 SEO Audit, GSC/Umami Feedback Collector & Facebook Page Post Insights."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from scripts.fetch_facebook_insights import collect_page_post_insights, fetch_page_post_insights
from scripts.run_librecrawl_audit import audit_html_document, verify_pages_noindex
from scripts.seo_feedback_collector import collect_seo_feedback, extract_gsc_opportunity_queries
from scripts.setup_gsc_oauth import GSC_SCOPE, _load_client_pair


class _FakeResp:
    def __init__(self, payload: dict[str, Any], status_code: int = 200) -> None:
        self._payload = payload
        self.status_code = status_code

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self) -> dict[str, Any]:
        return self._payload


def test_extract_gsc_opportunity_queries_filters_positions_5_to_20() -> None:
    rows = [
        {"keys": ["جدول ترتيب الدوري الإنجليزي"], "position": 8.4, "impressions": 2400, "clicks": 35, "ctr": 0.0145},
        {"keys": ["كلمة مهيمنة"], "position": 1.2, "impressions": 5000, "clicks": 1800, "ctr": 0.36},
        {"keys": ["مباريات اليوم ريال مدريد"], "position": 14.0, "impressions": 900, "clicks": 10, "ctr": 0.011},
    ]
    opps = extract_gsc_opportunity_queries(rows)
    assert len(opps) == 2
    assert opps[0]["query"] == "جدول ترتيب الدوري الإنجليزي"
    assert opps[0]["position"] == 8.4


def test_collect_seo_feedback_soft_fails_when_unconfigured(tmp_path: Path) -> None:
    out = tmp_path / "seo_feedback.json"
    res = collect_seo_feedback(output_path=out, env_vars={}, soft_fail=True)
    assert res["ok"] is True
    assert out.exists()
    saved = json.loads(out.read_text(encoding="utf-8"))
    assert saved["rising_queries"] == []
    assert saved["top_pages"] == []


def test_audit_html_document_checks_discover_robots_og_jsonld_and_headings() -> None:
    blogger_html = """<!DOCTYPE html><html lang="ar" dir="rtl"><head>
    <title>مدرج 360</title>
    <meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1"/>
    <link rel="canonical" href="https://modaraj360.blogspot.com/"/>
    <meta property="og:title" content="مدرج 360"/>
    <meta property="og:image" content="https://modaraj360.blogspot.com/hero.png"/>
    <script type="application/ld+json">{"@context":"https://schema.org","@type":"WebSite","name":"مدرج 360"}</script>
    </head><body><h1>مدرج 360</h1><h2>مباريات اليوم</h2></body></html>"""
    audit = audit_html_document(blogger_html, url="https://modaraj360.blogspot.com/")
    assert audit["passed"] is True
    assert audit["checks"]["max_image_preview_large"] is True
    assert audit["checks"]["canonical"] is True
    assert audit["checks"]["json_ld"] is True


def test_audit_html_document_matches_canonical_when_href_precedes_rel() -> None:
    blogger_live_style = """<!DOCTYPE html><html><head>
    <meta content='index, follow, max-image-preview:large' name='robots'/>
    <link href='https://modaraj360.blogspot.com/' rel='canonical'/>
    <meta content='مدرج 360' property='og:title'/>
    </head><body><h1>مدرج 360</h1></body></html>"""
    audit = audit_html_document(blogger_live_style, url="https://modaraj360.blogspot.com/")
    assert audit["checks"]["canonical"] is True
    assert audit["passed"] is True


def test_verify_pages_noindex_confirms_dmca_guard_preserved() -> None:
    root = Path(__file__).resolve().parents[1]
    index_html = (root / "frontend" / "index.html").read_text(encoding="utf-8")
    res = verify_pages_noindex(index_html)
    assert res["noindex_preserved"] is True

    bad = verify_pages_noindex('<html><head><meta name="robots" content="index, follow"/></head></html>')
    assert bad["noindex_preserved"] is False


def test_fetch_and_collect_page_post_insights_writes_fb_seo_feedback(tmp_path: Path) -> None:
    def _fake_get(url: str, **kwargs: Any) -> _FakeResp:
        assert "post_impressions" in kwargs["params"]["metric"]
        return _FakeResp(
            {
                "data": [
                    {"name": "post_impressions", "values": [{"value": 4200}]},
                    {"name": "post_impressions_unique", "values": [{"value": 3100}]},
                    {"name": "post_clicks", "values": [{"value": 185}]},
                ]
            }
        )

    single = fetch_page_post_insights("123_456", "tok", get_fn=_fake_get)
    assert single["metrics"]["post_impressions"] == 4200

    fb_cache = {
        "posts": {
            "news:abc": {"kind": "news", "post_id": "123_456"},
            "standings:eng.1": {"kind": "standings", "post_id": "123_789"},
        }
    }
    out_file = tmp_path / "fb_seo_feedback.json"
    summary = collect_page_post_insights(
        fb_cache,
        "tok",
        output_path=out_file,
        fetch_post_fn=lambda pid, tok, **kw: {"post_id": pid, "metrics": {"post_impressions": 4200, "post_impressions_unique": 3100, "post_clicks": 185}},
    )
    assert summary["total_posts"] == 2
    assert summary["total_impressions"] == 8400
    assert out_file.exists()


def test_setup_gsc_oauth_uses_webmasters_readonly_and_loads_client_pair(tmp_path: Path) -> None:
    assert GSC_SCOPE == "https://www.googleapis.com/auth/webmasters.readonly"
    secrets_file = tmp_path / "client_secret.json"
    secrets_file.write_text(
        json.dumps({"installed": {"client_id": "cid-1", "client_secret": "csec-1"}}),
        encoding="utf-8",
    )
    cid, csec = _load_client_pair(client_secrets_file=secrets_file)
    assert (cid, csec) == ("cid-1", "csec-1")
