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
    sitemap = PUBLIC_DIR / "sitemap.xml"
    ads_txt = PUBLIC_DIR / "ads.txt"

    assert robots.exists()
    robots_text = robots.read_text(encoding="utf-8")
    assert "User-agent: *" in robots_text
    assert "Sitemap: https://kora-stream-cinema.pages.dev/sitemap.xml" in robots_text

    assert sitemap.exists()
    tree = ET.parse(sitemap)
    assert tree.getroot().tag.endswith("urlset")

    assert ads_txt.exists()
    ads_content = ads_txt.read_text(encoding="utf-8")
    assert "<script" not in ads_content.lower()
    assert "adsterra.com" in ads_content.lower()
    assert "DIRECT" in ads_content
