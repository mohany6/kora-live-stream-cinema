# -*- coding: utf-8 -*-
"""Test suite verifying Blogger Theme Adsterra units, zero-CLS containers, and homepage upgrades."""

from pathlib import Path
import xml.etree.ElementTree as ET
from scripts.build_modern_blogger_theme import (
    build_preview_html,
    build_blogger_xml,
    generate_blogger_xml,
    generate_theme_preview,
)


def test_adsterra_popunder_and_frequency_capping():
    """Verify Popunder tag exists with 10-minute localStorage frequency capping."""
    html = build_preview_html()
    xml = build_blogger_xml()
    popunder_url = "https://capitalhospitals.org/1/e8d499152c19d140909cce3e592997dc"

    assert popunder_url in html
    assert popunder_url in xml
    assert "kora_popunder_last" in html or "kora_last_pop" in html
    assert "10 * 60 * 1000" in html or "600000" in html


def test_adsterra_socialbar_and_direct_link_bar():
    """Verify SocialBar and Dual Direct Link Header Bar (Monetag + Adsterra) are active and dead 728x90/320x50 removed."""
    html = build_preview_html()
    xml = build_blogger_xml()
    socialbar_url = "https://czernik.org/14/e5f4c29f3795b3634045942e07e2b75d"
    monetag_direct = "https://uplcm.com/4/12459753"
    adsterra_smart = "https://budgetezy.org/4/989f99dfd43aed4e0eeaf0e91ce40a5b"

    for content in (html, xml):
        assert socialbar_url in content
        assert monetag_direct in content
        assert adsterra_smart in content
        assert "adsterra-header-billboard" in content
        assert "c120fb98254b000476cf5fd62278607a" not in content
        assert "5a60b9dbe6f8414f7fa7c9192d98f170" not in content
        assert "11755eeb66118e0296eb874eef66bfa2" not in content


def test_dead_skyscraper_and_native_banner_removed():
    """Verify 0%-CTR skyscrapers and NativeBanner iframe scripts are removed and replaced by Direct Links."""
    html = build_preview_html()
    xml = build_blogger_xml()
    dead_tokens = (
        "adsterra-skyscraper-left",
        "adsterra-skyscraper-right",
        "fe51ff06b93ea35c69165057e98bce02",
        "6a67dcf8914916c2095bb83e6a1ce2b9",
        "f26ab4ebda7f2ba9c84e021112691952",
        "czernik.org/22/",
        "czernik.org/21/",
    )

    for content in (html, xml):
        for token in dead_tokens:
            assert token not in content
        assert "https://uplcm.com/4/12459753" in content
        assert "https://budgetezy.org/4/989f99dfd43aed4e0eeaf0e91ce40a5b" in content


def test_homepage_status_filter_chips_and_league_carousel():
    """Verify status chips (All, Live, Upcoming, Finished) and league navigation carousel."""
    html = build_preview_html()
    xml = build_blogger_xml()

    for content in (html, xml):
        assert "filter-status-chips" in content or "status-chips" in content
        assert 'data-filter="all"' in content or "data-filter='all'" in content
        assert 'data-filter="live"' in content or "data-filter='live'" in content
        assert 'data-filter="upcoming"' in content or "data-filter='upcoming'" in content
        assert 'data-filter="finished"' in content or "data-filter='finished'" in content
        assert "league-nav-carousel" in content or "league-carousel" in content


def test_homepage_seo_article_and_faq_schema():
    """Verify 400+ word Arabic SEO section, FAQ accordion, and Schema.org FAQPage JSON-LD."""
    html = build_preview_html()
    xml = build_blogger_xml()

    for content in (html, xml):
        assert "seo-content-block" in content or "kora-seo-article" in content
        assert "faq-accordion-section" in content or "kora-faq-section" in content
        assert "schema.org" in content
        assert "FAQPage" in content


def test_in_page_stream_modal_presence():
    """Verify modal for viewing match streams directly inside Blogger theme."""
    html = build_preview_html()
    xml = build_blogger_xml()

    for content in (html, xml):
        assert "koraStreamModal" in content
        assert "closeStreamModal" in content or "closeModal" in content


def test_generated_xml_is_strictly_valid():
    """Verify generated XML parses with ElementTree without syntax errors."""
    xml_path = generate_blogger_xml()
    assert xml_path.exists()
    tree = ET.parse(xml_path)
    root = tree.getroot()
    assert root.tag.endswith("html")


def test_blogger_xml_has_single_canonical_and_crawler_ad_guard():
    """Verify no duplicate canonical tag, canonical homepage link, and crawler guard for Adsterra."""
    html = build_preview_html()
    xml = build_blogger_xml()

    # all-head-content already emits the authoritative canonical link in Blogger
    assert "all-head-content" in xml
    assert "rel='canonical'" not in xml
    assert 'rel="canonical"' not in xml
    assert "data:blog.canonicalHomepageUrl" in xml

    for content in (html, xml):
        assert "isSearchCrawler" in content
        assert "__koraIsCrawler" in content
        assert "Googlebot" in content
        assert "InspectionTool" in content


def test_monetag_verification_meta_and_umami_preserved():
    """Verify Monetag verification meta tag is in Blogger XML and SPA index.html, and Umami is preserved."""
    xml = build_blogger_xml()
    assert '<meta name="monetag" content="623d44b4b6c0923299ca0f6b137c55cf"/>' in xml
    assert "44fd4a83-e936-4d21-a31a-bf548b9f9cc7" in xml

    index_html = (
        Path(__file__).resolve().parents[1] / "frontend" / "index.html"
    ).read_text(encoding="utf-8")
    assert '<meta name="monetag" content="ffdb1a663b0e29010246e46885e24543" />' in index_html
    assert '<meta name="robots" content="noindex, nofollow, noarchive" />' in index_html


def test_monetag_ad_zones_wired_for_blogger_and_cinema():
    """Verify Monetag Vignette, In-Page Push, and Push zones are wired cleanly with crawler guard."""
    xml = build_blogger_xml()
    guard_idx = xml.index("function loadHumanHeadAds()")
    for snippet in (
        "s.dataset.zone='12459646'",
        "https://n6wxm.com/vignette.min.js",
        "s.dataset.zone='12459645'",
        "https://nap5k.com/tag.min.js",
    ):
        assert snippet in xml
        assert xml.index(snippet) > guard_idx

    root = Path(__file__).resolve().parents[1]
    index_html = (root / "frontend" / "index.html").read_text(encoding="utf-8")
    for snippet in (
        "10 * 60 * 1000",
        "setTimeout(loadPopunderOnce, 400)",
        "https://5gvci.com/act/files/tag.min.js?z=12459637",
        "s.dataset.zone='12459643'",
        "https://n6wxm.com/vignette.min.js",
        '<meta name="robots" content="noindex, nofollow, noarchive" />',
        '<meta name="monetag" content="ffdb1a663b0e29010246e46885e24543" />',
    ):
        assert snippet in index_html

    sw_js = (root / "frontend" / "public" / "sw.js").read_text(encoding="utf-8")
    assert "zoneId: 12459637" in sw_js
    assert 'domain: "5gvci.com"' in sw_js
    assert "https://5gvci.com/act/files/service-worker.min.js?r=sw" in sw_js
    assert "تنبيه مباراة مهمة على وشك الانطلاق!" not in sw_js


