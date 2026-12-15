# -*- coding: utf-8 -*-
"""Comprehensive tests for Modaraj 360 Editorial Blogger System, Zero-Ads Mode & 2026 SEO."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml

from scripts.auto_news_publisher import render_news_article_html
from scripts.build_modern_blogger_theme import (
    build_blogger_xml,
    build_post_preview_html,
    build_preview_html,
)
from scripts.cleanup_old_blogger_posts import cleanup_blogger_posts
from scripts.indexnow_ping import submit_bing_webmaster_urls
from scripts.run_librecrawl_audit import audit_html_document
from src.live_score.domain.article_generator import generate_blogger_article
from src.live_score.domain.blogger_post_layout import (
    DEFAULT_DISCOVER_HERO_IMAGE,
    render_ad_slot,
)
from src.live_score.domain.matchday_hub_generator import generate_matchday_hub
from src.live_score.domain.news_rewriter import rewrite_news_to_arabic
from src.live_score.domain.seo_engine import score_article_seo
from src.live_score.domain.standings_publisher import generate_standings_article

ROOT = Path(__file__).resolve().parents[1]


def test_ad_slot_toggle_off_vs_on():
    assert render_ad_slot("post-top", ads_enabled=False) == ""
    enabled = render_ad_slot("post-top", ads_enabled=True)
    assert "m360-ad-slot--post-top" in enabled
    assert "إعلان" in enabled
    assert "budgetezy" not in enabled


def test_theme_and_post_previews_pass_strict_seo_audit_with_zero_ads():
    home_html = build_preview_html(ads_enabled=False)
    post_html = build_post_preview_html(ads_enabled=False)
    xml = build_blogger_xml(ads_enabled=False)

    ET.fromstring(xml)
    home_audit = audit_html_document(home_html, url="https://modaraj360.blogspot.com/", expect_ads_disabled=True)
    post_audit = audit_html_document(post_html, url="https://modaraj360.blogspot.com/2026/12/post.html", expect_ads_disabled=True)

    assert home_audit["passed"], f"Home audit failed: {home_audit}"
    assert post_audit["passed"], f"Post audit failed: {post_audit}"
    assert "blog-pager" in xml
    assert "data:view.description.escaped" in xml
    assert "isSearchCrawler" not in xml


def test_all_four_generators_zero_ads_and_high_seo_score():
    match = {
        "id": "401999200",
        "home_team": "ريال مدريد",
        "away_team": "برشلونة",
        "competition": "الدوري الإسباني",
        "kickoff_time": "2026-12-15T20:00:00+00:00",
        "channel": "beIN SPORTS 1 HD",
        "venue": "سانتياغو برنابيو",
    }
    inv = [{"title": "ترتيب الدوري الإسباني", "url": "https://modaraj360.blogspot.com/2026/12/la-liga.html", "kind": "standings", "keywords": ["الدوري الإسباني"]}]

    art = generate_blogger_article(match, stage="pre_match", ads_enabled=False)
    hub = generate_matchday_hub([match], date_str="2026-12-15", inventory=inv, ads_enabled=False)
    st = generate_standings_article(
        league_slug="esp.1",
        league_ar="الدوري الإسباني",
        rows=[{"position": 1, "team_name_ar": "ريال مدريد", "played": 15, "won": 12, "drawn": 2, "lost": 1, "goals_for": 35, "goals_against": 10, "points": 38}],
        inventory=inv,
        ads_enabled=False,
    )
    news_html = render_news_article_html(
        {
            "title": "ريال مدريد يحسم الكلاسيكو بثنائية في الدوري الإسباني",
            "slug": "2026-12-15-real-madrid-clasico",
            "lead": "حقق ريال مدريد فوزاً مهماً في الدوري الإسباني على ملعب سانتياغو برنابيو.",
            "sections": [{"heading": "تفاصيل المواجهة", "body": "قدم ريال مدريد أداءً قوياً طوال الشوطين " * 25}],
            "faqs": [{"q": "من سجل؟", "a": "سجل ثنائية الفوز."}],
            "entities": ["ريال مدريد", "الدوري الإسباني"],
        },
        published_iso="2026-12-15T20:00:00+00:00",
        inventory=inv,
        ads_enabled=False,
    )

    for label, html_doc in [("article", art["content"]), ("hub", hub["content"]), ("standings", st["content"]), ("news", news_html)]:
        assert "favicon.ico" not in html_doc, f"{label} leaked favicon.ico"
        for bad in ("budgetezy.org", "asiafilm.org", "czernik.org", "capitalhospitals.org"):
            assert bad not in html_doc, f"{label} leaked {bad}"
        assert DEFAULT_DISCOVER_HERO_IMAGE in html_doc or "a.espncdn.com" in html_doc

    res_hub = score_article_seo(title=hub["title"], slug=hub["slug"], html_content=hub["content"], entities=hub["entities"], min_words=50)
    assert res_hub["passed"] and not res_hub["critical_failures"], res_hub


def test_news_rewriter_blocks_stale_year_hallucinations():
    class _FakeResp:
        def __init__(self, txt):
            self._txt = txt
        def raise_for_status(self):
            return None
        def json(self):
            return {"candidates": [{"content": {"parts": [{"text": self._txt}]}}]}

    stale_payload = json.dumps({
        "title": "آرسنال يضع قائمة صيف 2024 لتعزيز الفريق",
        "slug": "2026-12-15-arsenal-plan",
        "lead": "خطة آرسنال لصيف 2024.",
        "sections": [],
    })
    out = rewrite_news_to_arabic(
        {"title": "Arsenal summer transfer plan", "summary": "Arsenal targets new striker", "source": "BBC"},
        env_vars={"GEMINI_API_KEY": "fake"},
        post_fn=lambda *a, **kw: _FakeResp(stale_payload),
    )
    assert out is None


def test_bing_submit_urlbatch_handles_missing_key_and_success():
    skip = submit_bing_webmaster_urls(["https://modaraj360.blogspot.com/2026/12/a.html"], api_key="")
    assert not skip["ok"] and skip["reason"] == "missing_bing_api_key"

    class _Ok:
        status_code = 200
    res = submit_bing_webmaster_urls(
        ["https://modaraj360.blogspot.com/2026/12/a.html", "https://other.example.com/x"],
        api_key="bing-secret",
        post_fn=lambda *a, **kw: _Ok(),
    )
    assert res["ok"] and res["submitted_count"] == 1


def test_cleanup_old_blogger_posts_preserves_standings_and_dry_run(tmp_path):
    standings_file = tmp_path / "published_standings.json"
    standings_file.write_text(json.dumps({"leagues": {"esp.1": {"post_id": "st_1"}}}), encoding="utf-8")
    articles_file = tmp_path / "published_articles.json"
    articles_file.write_text(json.dumps({"articles": {"1:pre": {"id": "1"}}}), encoding="utf-8")
    news_file = tmp_path / "published_news.json"
    news_file.write_text(json.dumps({"items": {"n1": {"id": "2"}}}), encoding="utf-8")
    hubs_file = tmp_path / "published_hubs.json"
    hubs_file.write_text(json.dumps({"hubs": {"2026-12-12": {"id": "3"}}}), encoding="utf-8")

    class _Resp:
        def __init__(self, data):
            self._d = data
        def raise_for_status(self):
            return None
        def json(self):
            return self._d

    posts_payload = {
        "items": [
            {"id": "st_1", "title": "جدول ترتيب الدوري الإسباني 2026", "url": "https://modaraj360.blogspot.com/2026/12/la-liga-standings-table-live.html"},
            {"id": "old_1", "title": "مباراة قديمة", "url": "https://modaraj360.blogspot.com/2026/11/0-0.html"},
        ]
    }
    mutations = []
    dry = cleanup_blogger_posts(
        mode="dry-run",
        env_vars={"BLOGGER_BLOG_ID": "123", "BLOGGER_ACCESS_TOKEN": "tok"},
        standings_path=standings_file,
        articles_path=articles_file,
        news_path=news_file,
        hubs_path=hubs_file,
        get_fn=lambda *a, **kw: _Resp(posts_payload),
        post_fn=lambda u, **kw: mutations.append(u) or _Resp({}),
    )
    assert dry["ok"] and dry["preserved_count"] == 1 and dry["target_count"] == 1 and not mutations

    rev = cleanup_blogger_posts(
        mode="revert",
        reset_caches=True,
        env_vars={"BLOGGER_BLOG_ID": "123", "BLOGGER_ACCESS_TOKEN": "tok"},
        standings_path=standings_file,
        articles_path=articles_file,
        news_path=news_file,
        hubs_path=hubs_file,
        get_fn=lambda *a, **kw: _Resp(posts_payload),
        post_fn=lambda u, **kw: mutations.append(u) or _Resp({}),
    )
    assert rev["ok"] and rev["acted_count"] == 1 and "old_1/revert" in mutations[0]
    assert json.loads(articles_file.read_text(encoding="utf-8")) == {"articles": {}}


def test_cleanup_workflow_yaml_valid():
    wf = yaml.safe_load((ROOT / ".github" / "workflows" / "cleanup_blogger_posts.yml").read_text(encoding="utf-8"))
    assert "workflow_dispatch" in wf[True] or "workflow_dispatch" in wf.get("on", {})


def test_option2_arabic_seo_keyword_expansion_coverage():
    from scripts.measure_arabic_keywords import score_suggestion_list

    match = {
        "id": "401999300",
        "home_team": "ريال مدريد",
        "away_team": "برشلونة",
        "competition": "الدوري الإسباني",
        "kickoff_time": "2026-12-16T20:00:00+00:00",
        "channel": "beIN SPORTS 1 HD",
        "venue": "سانتياغو برنابيو",
    }
    pre = generate_blogger_article(match, stage="pre_match", ads_enabled=False)
    assert "ضد" in pre["title"] and "مباشر" in pre["title"]
    assert "بث مباشر" not in pre["labels"]
    assert "بث مباشر" not in pre["content"]
    assert "تشكيل" in pre["content"] and "تشكيلة" in pre["content"]
    assert "القنوات المفتوحة" in pre["content"]
    assert "الساعة كام" in pre["content"]
    assert "Real Madrid vs Barcelona" in pre["content"]

    post = generate_blogger_article({**match, "home_score": 2, "away_score": 1}, stage="post_match", ads_enabled=False)
    assert "نتيجة وملخص وأهداف مباراة" in post["title"] and "ضد" in post["title"]

    rows = [
        {"position": 1, "team_name_ar": "ليفربول", "played": 15, "won": 12, "drawn": 2, "lost": 1, "goals_for": 38, "goals_against": 12, "points": 38},
        {"position": 2, "team_name_ar": "أرسنال", "played": 15, "won": 10, "drawn": 3, "lost": 2, "goals_for": 31, "goals_against": 14, "points": 33},
    ]
    st_fallback = generate_standings_article(league_slug="eng.1", league_ar="الدوري الإنجليزي الممتاز", rows=rows, season=2026, ads_enabled=False)
    assert "ترتيب هدافي" in st_fallback["content"]
    assert "2026/2027" in st_fallback["title"]

    st_scorers = generate_standings_article(
        league_slug="eng.1",
        league_ar="الدوري الإنجليزي الممتاز",
        rows=rows,
        season=2026,
        top_scorers=[{"rank": 1, "player": "Mohamed Salah", "value": "Matches: 15, Goals: 14"}],
        ads_enabled=False,
    )
    assert "Mohamed Salah" in st_scorers["content"]
    assert "ترتيب هدافي" in st_scorers["content"]

    xml = build_blogger_xml(ads_enabled=False)
    ET.fromstring(xml)
    assert "/p/dmca.html" in xml
    assert "مباريات اليوم مباشر" in xml
    assert "ماتشات اليوم" in xml

    assert score_suggestion_list(["مباريات اليوم مباشر", "مباريات اليوم مباشر مصر"], "مباريات اليوم مباشر") > 0.4
    assert score_suggestion_list([], "مباريات اليوم مباشر") == 0.0


def test_brand_favicons_discover_cards_sameas_and_dmca_page():
    from src.live_score.domain.discover_card_generator import (
        build_discover_card_cdn_url,
        build_discover_match_card_html,
    )

    assets_dir = ROOT / "blogger_theme" / "assets"
    for size in (48, 96, 192):
        png_path = assets_dir / f"modaraj360-icon-{size}.png"
        assert png_path.exists(), f"Missing {png_path}"
        assert png_path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    ico_path = assets_dir / "favicon.ico"
    assert ico_path.exists() and ico_path.read_bytes()[:4] == b"\x00\x00\x01\x00"

    xml = build_blogger_xml(ads_enabled=False)
    ET.fromstring(xml)
    assert "modaraj360-icon-192.png" in xml
    assert "application/rss+xml" in xml
    assert "https://www.facebook.com/profile.php?id=61597175710150" in xml
    assert "sameAs" in xml
    assert "t.me" not in xml.lower()

    card_html = build_discover_match_card_html(
        {
            "home_team": "ريال مدريد",
            "away_team": "برشلونة",
            "competition": "الدوري الإسباني",
            "channel": "beIN SPORTS 1 HD",
        },
        stage="pre_match",
    )
    assert "1200px" in card_html and "675px" in card_html
    assert "ريال مدريد" in card_html and "برشلونة" in card_html
    cdn_url = build_discover_card_cdn_url("401915295.png")
    assert cdn_url.endswith("/assets/discover/401915295.png")

    art = generate_blogger_article(
        {
            "id": "401999400",
            "home_team": "الأهلي",
            "away_team": "الزمالك",
            "competition": "الدوري المصري الممتاز",
            "discover_image_url": cdn_url,
        },
        stage="pre_match",
        ads_enabled=False,
    )
    assert '<figure class="m360-hero-media">' in art["content"]
    assert cdn_url in art["content"]

    dmca_doc = (ROOT / "docs" / "blogger_dmca_page.html").read_text(encoding="utf-8")
    assert "DMCA" in dmca_doc and "مدرج 360" in dmca_doc
