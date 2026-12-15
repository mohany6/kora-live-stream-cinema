# -*- coding: utf-8 -*-
"""Tests for Blogger Blog1 single-post rendering, editorial layout, pagination, and AI-crawler robots.txt."""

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


def test_article_post_body_supports_dark_and_light_editorial_theme():
    xml_text = THEME_PATH.read_text(encoding="utf-8")
    assert ".article-post-body .post-body-content" in xml_text
    assert ".m360-article" in xml_text
    assert "body.light-theme .m360-article" in xml_text


def test_single_post_has_zero_ads_and_no_cloaking_by_default():
    xml_text = THEME_PATH.read_text(encoding="utf-8")
    for forbidden in ("isSearchCrawler", "budgetezy.org", "asiafilm.org", "czernik.org", "capitalhospitals.org"):
        assert forbidden not in xml_text


def test_blogger_robots_txt_allows_labels_search_and_ai_crawlers():
    assert ROBOTS_PATH.exists(), "docs/blogger_robots.txt must exist"
    txt = ROBOTS_PATH.read_text(encoding="utf-8")
    for bot in ("Googlebot", "GPTBot", "PerplexityBot", "ClaudeBot", "Google-Extended"):
        assert bot in txt, f"Missing crawler rule for {bot}"
    assert "Allow: /search/label/" in txt
    assert "Disallow: /search?" in txt
    assert "Sitemap: https://modaraj360.blogspot.com/sitemap.xml" in txt


def test_homepage_internal_post_links_pagination_and_single_h1():
    xml_text = THEME_PATH.read_text(encoding="utf-8")
    assert "<section class='home-articles-section'" in xml_text
    assert "<a class='home-article-card' expr:href='data:post.url'>" in xml_text
    assert "id='blog-pager'" in xml_text
    assert "data:view.isHomepage" in xml_text
    assert "<h1>مدرج 360</h1>" in xml_text
    assert "<span class='brand-title'>مدرج 360</span>" in xml_text
    assert "/p/360.html" in xml_text
    assert "/p/blog-page.html" in xml_text
    assert "/p/blog-page_08.html" in xml_text
