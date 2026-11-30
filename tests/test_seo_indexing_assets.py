# -*- coding: utf-8 -*-
"""Tests for IndexNow submission, sitemap generation, robots.txt, and IAB ads.txt."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from scripts.indexnow_ping import generate_sitemap_xml, submit_indexnow_urls

REPO_ROOT = Path(__file__).resolve().parents[1]
PUBLIC_DIR = REPO_ROOT / "frontend" / "public"


def test_submit_indexnow_urls_filters_to_matching_host_and_posts_payload():
    captured = {}

    class MockResp:
        status_code = 200
        text = "OK"

    def fake_post(url, json=None, headers=None, timeout=None):
        captured["url"] = url
        captured["json"] = json
        return MockResp()

    res = submit_indexnow_urls(
        [
            "https://kora-stream-cinema.pages.dev/",
            "https://kora-stream-cinema.pages.dev/match/401879225",
            "https://kora-live-to.blogspot.com/2026/11/other.html",
        ],
        host="kora-stream-cinema.pages.dev",
        key="kora-indexnow-test-key-1234",
        post_fn=fake_post,
    )

    assert res["ok"] is True
    assert res["submitted_count"] == 2
    assert captured["url"] == "https://api.indexnow.org/indexnow"
    assert captured["json"]["host"] == "kora-stream-cinema.pages.dev"
    assert captured["json"]["key"] == "kora-indexnow-test-key-1234"
    assert captured["json"]["keyLocation"] == "https://kora-stream-cinema.pages.dev/kora-indexnow-test-key-1234.txt"
    assert captured["json"]["urlList"] == [
        "https://kora-stream-cinema.pages.dev/",
        "https://kora-stream-cinema.pages.dev/match/401879225",
    ]


def test_submit_indexnow_urls_skips_when_key_missing():
    res = submit_indexnow_urls(
        ["https://kora-stream-cinema.pages.dev/"],
        host="kora-stream-cinema.pages.dev",
        key="",
    )
    assert res["ok"] is False
    assert res["reason"] == "missing_key"


def test_generate_sitemap_xml_creates_valid_urlset(tmp_path: Path):
    out = tmp_path / "sitemap.xml"
    generate_sitemap_xml(
        [
            "https://kora-stream-cinema.pages.dev/",
            "https://kora-stream-cinema.pages.dev/match/101",
        ],
        out,
    )
    assert out.exists()
    tree = ET.parse(out)
    root = tree.getroot()
    assert root.tag.endswith("urlset")
    locs = [el.text for el in root.iter() if el.tag.endswith("loc")]
    assert locs == [
        "https://kora-stream-cinema.pages.dev/",
        "https://kora-stream-cinema.pages.dev/match/101",
    ]


def test_frontend_public_seo_assets_exist_and_are_valid():
    robots = PUBLIC_DIR / "robots.txt"
    headers = PUBLIC_DIR / "_headers"
    ads_txt = PUBLIC_DIR / "ads.txt"
    index_html = REPO_ROOT / "frontend" / "index.html"
    cinema_ads = REPO_ROOT / "frontend" / "src" / "components" / "AdsterraCinemaAds.jsx"

    # Anti-takedown triple noindex shield for streaming-only pages.dev
    assert robots.exists()
    robots_text = robots.read_text(encoding="utf-8")
    assert "User-agent: *" in robots_text
    assert "Disallow: /" in robots_text

    assert headers.exists()
    headers_text = headers.read_text(encoding="utf-8")
    assert "X-Robots-Tag: noindex, nofollow" in headers_text

    html_text = index_html.read_text(encoding="utf-8")
    assert 'name="robots" content="noindex, nofollow' in html_text
    assert "ad45cfd257d4c60c926bcc6fb4db7f25" in html_text  # SocialBar
    assert "4380b6c129d4da9cbc6b6e9231d7fdf1" in html_text  # Popunder

    # IAB-compliant ads.txt with publisher ID 3562839
    assert ads_txt.exists()
    ads_content = ads_txt.read_text(encoding="utf-8")
    assert "<script" not in ads_content.lower()
    assert "adsterra.com, 3562839, DIRECT" in ads_content

    # All 8 in-page Adsterra units mounted in AdsterraCinemaAds.jsx
    ads_jsx = cinema_ads.read_text(encoding="utf-8")
    for unit_key in (
        "afe112f7261d84594814c43048d77082",
        "de8d99155898f835951bc3067c4645db",
        "dbeda2ede69b7607aa4c6629cc26253b",
        "575806130fcce56bed34dd9fc88b4543",
        "d0ff1775a86df3f2aec6ec4fb7cd2f8c",
        "4c9417da7d5cb7ca587d52f75456a247",
        "4bebde0fd244becd6c12b116b5e307cc",
        "650d3c460151fee926ac4c54a92c2f8a",
    ):
        assert unit_key in ads_jsx
