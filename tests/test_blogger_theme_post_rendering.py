# -*- coding: utf-8 -*-
"""TDD tests for Slice 1: Blogger Blog1 single-post rendering, dark contrast, in-post Adsterra 3-zone slots & AI-crawler robots.txt."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME_PATH = ROOT / "blogger_theme" / "kora_pro_blogger_theme.xml"
ROBOTS_PATH = ROOT / "docs" / "blogger_robots.txt"


def test_theme_xml_is_well_formed():
    xml_text = THEME_PATH.read_text(encoding="utf-8")
    root = ET.fromstring(xml_text)
    assert root.tag.endswith("html")


def test_blog1_widget_forces_visibility_and_renders_single_post_and_preview():
    xml_text = THEME_PATH.read_text(encoding="utf-8")
    assert "b:layoutsVersion='3'" in xml_text
    assert "b:defaultwidgetversion='2'" in xml_text
    assert "id='Blog1'" in xml_text
    assert "visible='true'" in xml_text
    assert "version='2'" in xml_text
    assert "data:view.isSingleItem or data:view.isPreview" in xml_text
    assert "<data:post.title/>" in xml_text
    assert "<data:post.body/>" in xml_text


def test_article_post_body_overrides_legacy_dark_inline_text():
    xml_text = THEME_PATH.read_text(encoding="utf-8")
    assert ".article-post-body .post-body-content" in xml_text
    assert "color: #e2e8f0 !important;" in xml_text


def test_single_post_has_three_crawler_safe_lazy_adsterra_slots():
    xml_text = THEME_PATH.read_text(encoding="utf-8")
    assert "id='adsterra-post-top'" in xml_text
    assert "id='adsterra-post-mid'" in xml_text
    assert "id='adsterra-post-bottom'" in xml_text
    assert "IntersectionObserver" in xml_text
    assert "window.__koraIsCrawler" in xml_text


def test_blogger_robots_txt_allows_search_and_ai_crawlers():
    assert ROBOTS_PATH.exists(), "docs/blogger_robots.txt must exist"
    txt = ROBOTS_PATH.read_text(encoding="utf-8")
    for bot in ("Googlebot", "GPTBot", "PerplexityBot", "ClaudeBot", "Google-Extended"):
        assert bot in txt, f"Missing crawler rule for {bot}"
    assert "Sitemap: https://modaraj360.blogspot.com/sitemap.xml" in txt


def test_homepage_internal_post_links_60_30_10_and_valid_inpost_ad_keys():
    xml_text = THEME_PATH.read_text(encoding="utf-8")
    # Fixes 1-indexed-page issue: homepage must link directly to Blogger articles
    assert "<section class='home-articles-section'" in xml_text
    assert "<a class='home-article-card' expr:href='data:post.url'>" in xml_text
    # Fixes Desktop 0 clicks / wrong banner keys in mountBanner
    assert "c120fb98254b000476cf5fd62278607a" in xml_text
    assert "5a60b9dbe6f8414f7fa7c9192d98f170" in xml_text
    assert "11755eeb66118e0296eb874eef66bfa2" in xml_text
    assert "f26ab4ebda7f2ba9c84e021112691952" in xml_text
    assert "s.src = 'https://czernik.org/22/' + key;" in xml_text
    # 60:30:10 beIN/UCL Broadcast palette + Modaraj 360 brand
    assert "--bg-void: #070812;" in xml_text
    assert "--bg-surface: #121528;" in xml_text
    assert "--accent-emerald: #f5b700;" in xml_text
    assert "<h1>مدرج 360</h1>" in xml_text
