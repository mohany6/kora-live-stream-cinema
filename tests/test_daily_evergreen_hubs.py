# -*- coding: utf-8 -*-
"""Tests for the 2 daily evergreen SEO hubs, daily SEO pack, publisher, verifier, and theme OG fix."""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from live_score.domain.daily_seo_keywords import build_daily_seo_pack
from live_score.domain.evergreen_hubs_generator import (
    MATCHES_HUB_SLUG,
    NEWS_HUB_SLUG,
    filter_verified_fresh_news,
    generate_evergreen_matches_stats_hub,
    generate_evergreen_verified_news_hub,
)
from live_score.domain.news_aggregator import DEFAULT_RSS_FEEDS, VERIFIED_TIER1_SOURCES
from scripts.publish_daily_evergreen_hubs import run_daily_evergreen_hubs
from scripts.verify_search_indexing import audit_head_og_and_robots

ROOT = Path(__file__).resolve().parents[1]
THEME_PATH = ROOT / "blogger_theme" / "kora_pro_blogger_theme.xml"


def _sample_matches() -> list[dict[str, Any]]:
    return [
        {
            "id": "m-101",
            "home_team": "Real Madrid",
            "home_team_ar": "ريال مدريد",
            "away_team": "Barcelona",
            "away_team_ar": "برشلونة",
            "competition": "La Liga",
            "competition_ar": "الدوري الإسباني",
            "kickoff": "2026-12-21T19:00:00+00:00",
            "channel": "beIN Sports 1",
            "status": "scheduled",
        },
        {
            "id": "m-102",
            "home_team": "Liverpool",
            "home_team_ar": "ليفربول",
            "away_team": "Arsenal",
            "away_team_ar": "أرسنال",
            "competition": "Premier League",
            "competition_ar": "الدوري الإنجليزي الممتاز",
            "kickoff": "2026-12-21T16:30:00+00:00",
            "channel": "beIN Sports 2",
            "status": "live",
            "home_score": 2,
            "away_score": 1,
        },
    ]


def _sample_standings() -> dict[str, dict[str, Any]]:
    return {
        "eng.1": {
            "league_ar": "الدوري الإنجليزي الممتاز",
            "rows": [
                {"position": 1, "team_name_ar": "ليفربول", "played": 16, "won": 12, "drawn": 3, "lost": 1, "goals_for": 36, "goals_against": 12, "points": 39},
                {"position": 2, "team_name_ar": "أرسنال", "played": 16, "won": 10, "drawn": 4, "lost": 2, "goals_for": 30, "goals_against": 15, "points": 34},
            ],
        }
    }


def _sample_scorers() -> dict[str, list[dict[str, Any]]]:
    return {
        "eng.1": [
            {"rank": 1, "player": "Mohamed Salah", "value": "15"},
            {"rank": 2, "player": "Erling Haaland", "value": "13"},
        ]
    }


def _sample_news(now: datetime) -> list[dict[str, Any]]:
    return [
        {
            "title": "Salah leads Liverpool training ahead of Arsenal clash",
            "link": "https://www.bbc.com/sport/football/1",
            "summary": "Mohamed Salah looked sharp ahead of the weekend fixture.",
            "published_at": (now - timedelta(hours=3)).isoformat(),
            "source": "BBC Sport",
            "category": "match_preview",
            "entities": ["محمد صلاح", "ليفربول"],
        },
        {
            "title": "FIFA announces updated Club World Cup schedule",
            "link": "https://www.fifa.com/news/club-wc-2026",
            "summary": "Official FIFA matchday schedule update.",
            "published_at": (now - timedelta(hours=6)).isoformat(),
            "source": "FIFA",
            "category": "general",
            "entities": ["كأس العالم للأندية"],
        },
        {
            "title": "Old ESPN rumor from 3 days ago",
            "link": "https://www.espn.com/soccer/old-story",
            "summary": "Stale story that must be filtered out.",
            "published_at": (now - timedelta(hours=72)).isoformat(),
            "source": "ESPN",
            "category": "transfer",
        },
        {
            "title": "Unverified blog rumor published 1 hour ago",
            "link": "https://random-rumor-blog.example/post",
            "summary": "Must be rejected because source is not Tier-1 verified.",
            "published_at": (now - timedelta(hours=1)).isoformat(),
            "source": "RandomBlog",
            "category": "transfer",
        },
    ]


def _extract_json_ld(html_text: str) -> dict[str, Any]:
    match = re.search(r'<script type="application/ld\+json">(.*?)</script>', html_text, flags=re.DOTALL)
    assert match, "JSON-LD script missing"
    return json.loads(match.group(1).replace("<\\/", "</"))


def test_default_rss_feeds_include_verified_tier1_sources() -> None:
    names = {name for name, _ in DEFAULT_RSS_FEEDS}
    assert VERIFIED_TIER1_SOURCES.issubset(names)
    assert "FIFA" in names


def test_build_daily_seo_pack_caps_labels_and_injects_entities() -> None:
    now = datetime(2026, 12, 21, 4, 0, tzinfo=timezone.utc)
    pack = build_daily_seo_pack(
        _sample_matches(),
        _sample_news(now)[:2],
        _sample_standings(),
        date_str="2026-12-21",
    )
    assert pack["date"] == "2026-12-21"
    for key in ("matches_hub", "news_hub"):
        labels = pack[key]["blogger_labels"]
        assert len(labels) <= 4
        assert len(", ".join(labels).encode("utf-8")) <= 160
    assert "ريال مدريد" in pack["matches_hub"]["title"]
    assert any(h.startswith("#") for h in pack["matches_hub"]["social_hashtags"])
    assert any(h.startswith("#") for h in pack["news_hub"]["social_hashtags"])
    assert "2026-12-21" in pack["main_site"]["recommended_title"]


def test_generate_evergreen_matches_stats_hub_renders_tables_stats_and_safe_funnels() -> None:
    now = datetime(2026, 12, 21, 4, 0, tzinfo=timezone.utc)
    pack = build_daily_seo_pack(_sample_matches(), _sample_news(now)[:2], _sample_standings(), date_str="2026-12-21")
    hub = generate_evergreen_matches_stats_hub(
        _sample_matches(),
        _sample_standings(),
        _sample_scorers(),
        date_str="2026-12-21",
        seo_pack=pack,
        news_hub_url="https://modaraj360.blogspot.com/2026/12/today-football-news-verified-live.html",
        modified_iso=now.isoformat(),
    )
    assert hub["slug"] == MATCHES_HUB_SLUG
    assert hub["match_count"] == 2
    assert hub["leagues_count"] == 1
    body = hub["content"]
    assert "ريال مدريد × برشلونة" in body
    assert "جدول ترتيب الدوري الإنجليزي الممتاز" in body
    assert "Mohamed Salah" in body
    assert "أقوى هجوم" in body
    assert "أقوى دفاع" in body
    assert 'href="https://kora-stream-cinema.pages.dev/?match=m-101" rel="nofollow noopener"' in body
    assert "isSearchCrawler" not in body
    assert "czernik.org" not in body

    ld = _extract_json_ld(body)
    types = {node["@type"] for node in ld["@graph"]}
    assert {"CollectionPage", "BreadcrumbList", "ItemList"}.issubset(types)
    item_list = next(n for n in ld["@graph"] if n["@type"] == "ItemList")
    ev = item_list["itemListElement"][0]["item"]
    assert ev["@type"] == "SportsEvent"
    for req_field in ("endDate", "description", "eventStatus", "organizer", "performer", "image", "offers"):
        assert ev.get(req_field), f"Missing SportsEvent field: {req_field}"
    assert ev["location"]["address"]["@type"] == "PostalAddress"


def test_filter_and_generate_verified_news_hub_strictly_rejects_stale_and_unverified() -> None:
    now = datetime(2026, 12, 21, 4, 0, tzinfo=timezone.utc)
    raw = _sample_news(now)
    filtered = filter_verified_fresh_news(raw, now=now, max_age_hours=24)
    assert [i["source"] for i in filtered] == ["BBC Sport", "FIFA"]

    pack = build_daily_seo_pack(_sample_matches(), filtered, _sample_standings(), date_str="2026-12-21")
    hub = generate_evergreen_verified_news_hub(
        raw,
        date_str="2026-12-21",
        seo_pack=pack,
        matches_hub_url="https://modaraj360.blogspot.com/2026/12/today-matches-standings-stats-live.html",
        now=now,
        max_age_hours=24,
    )
    assert hub["slug"] == NEWS_HUB_SLUG
    assert hub["news_count"] == 2
    assert hub["sources_used"] == ["BBC Sport", "FIFA"]
    assert "Old ESPN rumor" not in hub["content"]
    assert "Unverified blog rumor" not in hub["content"]
    assert 'rel="nofollow noopener"' in hub["content"]

    ld = _extract_json_ld(hub["content"])
    item_list = next(n for n in ld["@graph"] if n["@type"] == "ItemList")
    assert item_list["itemListElement"][0]["item"]["@type"] == "NewsArticle"


def test_publish_daily_evergreen_hubs_dry_run_create_patch_skip_and_bing(tmp_path: Path) -> None:
    now = datetime(2026, 12, 21, 4, 0, tzinfo=timezone.utc)
    cache_path = tmp_path / "evergreen_hubs.json"
    seo_pack_path = tmp_path / "daily_seo_pack.json"

    # 1. Dry run
    dry = run_daily_evergreen_hubs(
        matches=_sample_matches(),
        news_items=_sample_news(now),
        standings_by_league=_sample_standings(),
        scorers_by_league=_sample_scorers(),
        cache_path=cache_path,
        seo_pack_path=seo_pack_path,
        dry_run=True,
        now=now,
    )
    assert dry["ok"] is True
    assert dry["action"] == "dry_run"
    assert dry["verified_news_count"] == 2
    assert not cache_path.exists()

    # 2. First publish (creates both posts and pushes core URLs to Bing)
    calls: list[dict[str, Any]] = []
    bing_calls: list[list[str]] = []

    def fake_pub(title: str, content: str, labels=None, out_meta=None, *, slug=None, existing_post_id=None) -> bool:
        pid = existing_post_id or f"post-{len(calls) + 1}"
        calls.append({"title": title, "slug": slug, "existing_post_id": existing_post_id, "labels": labels})
        if out_meta is not None:
            out_meta["post_id"] = pid
            out_meta["url"] = f"https://modaraj360.blogspot.com/2026/12/{slug}.html"
        return True

    def fake_bing(urls, *, site_url, api_key):
        bing_calls.append(list(urls))
        return {"ok": True, "submitted_count": len(urls)}

    first = run_daily_evergreen_hubs(
        matches=_sample_matches(),
        news_items=_sample_news(now),
        standings_by_league=_sample_standings(),
        scorers_by_league=_sample_scorers(),
        cache_path=cache_path,
        seo_pack_path=seo_pack_path,
        env_vars={"BING_WEBMASTER_API_KEY": "test-key"},
        now=now,
        blogger_publish_fn=fake_pub,
        bing_submit_fn=fake_bing,
    )
    assert first["ok"] is True
    assert first["matches_hub"]["action"] == "created"
    assert first["news_hub"]["action"] == "created"
    assert calls[0]["existing_post_id"] is None
    assert calls[1]["existing_post_id"] is None
    assert len(bing_calls[0]) == 6
    assert seo_pack_path.exists()

    # 3. Same payload -> unchanged skipped
    second = run_daily_evergreen_hubs(
        matches=_sample_matches(),
        news_items=_sample_news(now),
        standings_by_league=_sample_standings(),
        scorers_by_league=_sample_scorers(),
        cache_path=cache_path,
        seo_pack_path=seo_pack_path,
        env_vars={"BING_WEBMASTER_API_KEY": "test-key"},
        now=now,
        blogger_publish_fn=fake_pub,
        bing_submit_fn=fake_bing,
    )
    assert second["matches_hub"]["action"] == "unchanged_skipped"
    assert second["news_hub"]["action"] == "unchanged_skipped"
    assert len(calls) == 2

    # 4. Next morning -> updates in-place reusing stored post_id
    next_day = now + timedelta(days=1)
    third = run_daily_evergreen_hubs(
        matches=_sample_matches(),
        news_items=_sample_news(next_day),
        standings_by_league=_sample_standings(),
        scorers_by_league=_sample_scorers(),
        cache_path=cache_path,
        seo_pack_path=seo_pack_path,
        env_vars={"BING_WEBMASTER_API_KEY": "test-key"},
        now=next_day,
        blogger_publish_fn=fake_pub,
        bing_submit_fn=fake_bing,
    )
    assert third["matches_hub"]["action"] == "updated_in_place"
    assert third["news_hub"]["action"] == "updated_in_place"
    assert calls[2]["existing_post_id"] == "post-1"
    assert calls[3]["existing_post_id"] == "post-2"


def test_theme_xml_has_no_duplicate_manual_og_tags() -> None:
    xml_text = THEME_PATH.read_text(encoding="utf-8")
    head = re.search(r"(?is)<head\b[^>]*>(.*?)</head>", xml_text).group(1)
    assert "<b:include data='blog' name='all-head-content'/>" in head
    assert "property='og:title'" not in head
    assert "property='og:url'" not in head
    assert "property='og:description'" not in head

    audit = audit_head_og_and_robots(
        "<html><head>"
        "<meta name='robots' content='index, follow, max-image-preview:large'/>"
        "<meta property='og:title' content='OK'/>"
        "<meta property='og:url' content='https://modaraj360.blogspot.com/'/>"
        "<meta property='og:description' content='OK'/>"
        "</head></html>"
    )
    assert audit["passed"] is True
    assert audit["duplicate_og"] == {}


def test_theme_live_fixes_league_grouping_date_picker_direct_stream_nav_and_cron() -> None:
    xml_text = THEME_PATH.read_text(encoding="utf-8")
    # 1. No hardcoded Champions League heading above all matches
    assert "<h3 class='league-group-title'>دوري أبطال أوروبا</h3>" not in xml_text
    assert 'class="league-group-section"' in xml_text
    # 2. Calendar date picker & handler present
    assert "id='matchDatePicker'" in xml_text
    assert "function filterMatchesByDate(" in xml_text
    # 3. Direct live-stream CTA replaces modal quick-watch on match cards
    assert "شاهد البث المباشر 📺" in xml_text
    assert "function handleDirectStream(" in xml_text
    assert "مشاهدة سريعة 📺" not in xml_text
    # 4. Nav links point directly to the 2 evergreen hubs instead of empty label searches
    assert "/2026/12/today-matches-standings-stats-live.html" in xml_text
    assert "/2026/12/today-football-news-verified-live.html" in xml_text
    assert "/search/label/مباريات%20اليوم%20مباشر" not in xml_text
    assert "/search/label/ترتيب%20الدوريات" not in xml_text
    # 5. Cache-busting + 60s live auto-refresh
    assert '"/data/matches.json?t=" + Date.now()' in xml_text
    assert "setInterval(refreshLiveScores, 60000);" in xml_text
    # 6. Cron worker targets the live-matches-only workflow
    wrangler_toml = (ROOT / "cloudflare" / "github_cron_worker" / "wrangler.toml").read_text(encoding="utf-8")
    assert 'GITHUB_WORKFLOW = "sync_live_matches_only.yml"' in wrangler_toml


def test_single_post_keyword_first_title_and_clean_description() -> None:
    xml_text = THEME_PATH.read_text(encoding="utf-8")
    assert "<title><data:view.title/> | مدرج 360</title>" in xml_text
    assert "data:view.description.escaped" not in xml_text
    assert "المواعيد بتوقيت القاهرة ومكة، القنوات الناقلة" in xml_text


def test_fetch_gsc_rank_report_aggregates_by_page_and_query() -> None:
    from scripts.verify_search_indexing import fetch_gsc_rank_report

    class _FakeResp:
        status_code = 200

        def json(self) -> dict[str, Any]:
            return {
                "rows": [
                    {
                        "keys": ["https://modaraj360.blogspot.com/", "مدرج 360"],
                        "clicks": 3,
                        "impressions": 10,
                        "ctr": 0.3,
                        "position": 1.5,
                    },
                    {
                        "keys": ["https://modaraj360.blogspot.com/", "مباريات اليوم"],
                        "clicks": 1,
                        "impressions": 20,
                        "ctr": 0.05,
                        "position": 6.0,
                    },
                    {
                        "keys": [
                            "https://modaraj360.blogspot.com/2026/12/today-matches-standings-stats-live.html",
                            "ترتيب الدوري الإنجليزي",
                        ],
                        "clicks": 2,
                        "impressions": 15,
                        "ctr": 0.1333,
                        "position": 4.2,
                    },
                ]
            }

    res = fetch_gsc_rank_report(
        site_url="https://modaraj360.blogspot.com",
        access_token="fake-token",
        days=28,
        post_fn=lambda *a, **kw: _FakeResp(),
        today=datetime(2026, 12, 21, tzinfo=timezone.utc),
    )
    assert res["ok"] is True
    assert res["total_clicks"] == 6
    assert res["total_impressions"] == 45
    home = res["by_page"]["https://modaraj360.blogspot.com/"]
    assert home["clicks"] == 4
    assert home["impressions"] == 30
    assert home["avg_position"] == 4.5
    assert home["top_queries"][0]["query"] == "مباريات اليوم"
    assert res["top_queries"][0]["query"] == "مباريات اليوم"


