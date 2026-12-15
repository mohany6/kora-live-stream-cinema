# -*- coding: utf-8 -*-
"""Test suite verifying Blogger Theme zero-ads indexing mode, reserved ad positions, and SEO structure."""

import xml.etree.ElementTree as ET
from scripts.build_modern_blogger_theme import (
    build_post_preview_html,
    build_preview_html,
    build_blogger_xml,
    generate_blogger_xml,
    generate_theme_preview,
)


def test_zero_ads_by_default_and_no_cloaking_or_popunders():
    """Verify ads, popunders, SocialBar, Smartlinks, and crawler cloaking are completely disabled by default."""
    html = build_preview_html(ads_enabled=False)
    post_html = build_post_preview_html(ads_enabled=False)
    xml = build_blogger_xml(ads_enabled=False)

    forbidden = (
        "capitalhospitals.org",
        "czernik.org",
        "budgetezy.org",
        "asiafilm.org",
        "isSearchCrawler",
        "__koraIsCrawler",
        "koraAntiAdblockModal",
    )
    for content in (html, post_html, xml):
        for token in forbidden:
            assert token not in content


def test_reserved_ad_positions_render_cleanly_when_enabled():
    """Verify enabling BLOGGER_ADS_ENABLED activates only clean, non-cloaked reserved ad containers."""
    html = build_preview_html(ads_enabled=True)
    xml = build_blogger_xml(ads_enabled=True)

    for slot_id in ("adSlotHeader", "adSlotInfeed"):
        assert slot_id in html
        assert slot_id in xml
    for post_slot in ("adSlotPostTop", "adSlotPostMid", "adSlotPostBottom"):
        assert post_slot in xml
    assert "isSearchCrawler" not in xml
    assert "budgetezy.org" not in xml


def test_homepage_status_filter_chips_and_league_carousel():
    """Verify status chips (All, Live, Upcoming, Finished) and league navigation carousel."""
    html = build_preview_html()
    xml = build_blogger_xml()

    for content in (html, xml):
        assert "filter-status-chips" in content
        assert 'data-filter="all"' in content or "data-filter='all'" in content
        assert 'data-filter="live"' in content or "data-filter='live'" in content
        assert 'data-filter="upcoming"' in content or "data-filter='upcoming'" in content
        assert 'data-filter="finished"' in content or "data-filter='finished'" in content
        assert "league-nav-carousel" in content


def test_homepage_seo_article_and_website_schema():
    """Verify Arabic SEO section, FAQ accordion, and Schema.org WebSite + Organization JSON-LD."""
    html = build_preview_html()
    xml = build_blogger_xml()

    for content in (html, xml):
        assert "seo-content-block" in content
        assert "faq-accordion-section" in content
        assert "schema.org" in content
        assert "WebSite" in content
        assert "Organization" in content


def test_in_page_stream_modal_and_valid_xml():
    """Verify modal for viewing match streams and valid XML output."""
    html = build_preview_html()
    xml = build_blogger_xml()

    for content in (html, xml):
        assert "koraStreamModal" in content
        assert "closeStreamModal" in content

    ET.fromstring(xml)
    assert generate_theme_preview().exists()
    assert generate_blogger_xml().exists()
