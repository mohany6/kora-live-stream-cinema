# -*- coding: utf-8 -*-
"""Unit tests for pre/post-match Blogger article generation, trending cap, and deduplication."""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import scripts.auto_blogger_publisher as publisher
from live_score.domain.models import League, Match, MatchDetail, MatchEvent, MatchStatus, Team
from src.live_score.domain.article_generator import generate_blogger_article


def _strip_html(raw_html: str) -> str:
    return re.sub(r"<[^>]+>", " ", raw_html)


def test_generate_blogger_article_pre_match_full_details():
    match = {
        "id": "match_100",
        "home_team": "ريال مدريد",
        "away_team": "برشلونة",
        "competition": "الدوري الإسباني",
        "kickoff_time": "2026-11-26T20:00:00Z",
        "venue": "سانتياغو برنابيو",
        "referee": "خيسوس خيل مانزانو",
        "channel": "beIN Sports 1 HD",
        "commentator": "عصام الشوالي",
        "home_formation": "4-3-3",
        "away_formation": "4-2-3-1",
        "home_lineup": [
            {"name": "Thibaut Courtois", "number": 1, "position": "GK"},
            {"name": "Kylian Mbappe", "number": 9, "position": "FW"},
        ],
        "away_lineup": [
            {"name": "Marc-Andre ter Stegen", "number": 1, "position": "GK"},
            {"name": "Robert Lewandowski", "number": 9, "position": "FW"},
        ],
    }

    article = generate_blogger_article(
        match,
        platform_base_url="https://stream.koralive.pages.dev",
        stage="pre_match",
    )

    assert (
        article["title"]
        == "مباراة ريال مدريد ضد برشلونة مباشر اليوم — الموعد والقنوات الناقلة والتشكيل | مدرج 360"
    )
    assert article["labels"] == [
        "مباريات اليوم مباشر",
        "الدوري الإسباني",
        "مباريات اليوم",
        "نتائج المباريات",
    ]

    content = article["content"]
    assert '"@type": "SportsEvent"' in content
    assert "سانتياغو برنابيو" in content
    assert "خيسوس خيل مانزانو" in content
    assert "beIN Sports 1 HD" in content
    assert "عصام الشوالي" in content
    assert "Thibaut Courtois" in content
    assert "Robert Lewandowski" in content
    assert "4-3-3" in content
    assert "https://stream.koralive.pages.dev/match/match_100" in content
    assert 'rel="noopener noreferrer"' in content
    # Anti-takedown: pre-match must never leak raw streams or video iframes
    assert ".m3u8" not in content
    assert "<iframe" not in content.lower()


def test_generate_blogger_article_post_match_with_video_embed_timeline_and_poll():
    match = {
        "id": "match_101",
        "home_team": "ريال مدريد",
        "away_team": "برشلونة",
        "home_team_id": "rm",
        "away_team_id": "fcb",
        "home_score": 3,
        "away_score": 1,
        "status": "FINISHED",
        "competition": "الدوري الإسباني",
        "kickoff_time": "2026-11-26T20:00:00Z",
        "venue": "سانتياغو برنابيو",
        "referee": "خيل مانزانو",
        "channel": "beIN Sports 1 HD",
        "commentator": "حفيظ دراجي",
        "highlight_embed_url": "https://www.youtube.com/embed/dQw4w9WgXcQ",
        "home_formation": "4-3-3",
        "away_formation": "4-2-3-1",
        "events": [
            {"minute": 15, "player_name": "فينيسيوس جونيور", "type": "goal", "team_name_ar": "ريال مدريد"},
            {"minute": 32, "player_name": "أراوخو", "type": "yellow_card", "team_name_ar": "برشلونة"},
            {"minute": 42, "player_name": "ليفاندوفسكي", "type": "goal", "team_name_ar": "برشلونة"},
            {"minute": 68, "player_name": "جافي", "type": "red_card", "team_name_ar": "برشلونة"},
            {"minute": 75, "player_name": "لامين يامال", "type": "substitution", "team_name_ar": "برشلونة"},
        ],
        "stats": {
            "possession": {"label_ar": "الاستحواذ", "home": 56, "away": 44, "unit": "%"},
            "shots": {"label_ar": "التسديدات", "home": 16, "away": 8, "unit": ""},
        },
        "standings": [
            {"position": 1, "team_name_ar": "ريال مدريد", "played": 14, "points": 34, "is_home": True, "is_away": False},
            {"position": 2, "team_name_ar": "برشلونة", "played": 14, "points": 30, "is_home": False, "is_away": True},
        ],
    }

    article = generate_blogger_article(
        match,
        platform_base_url="https://stream.koralive.pages.dev",
        stage="post_match",
    )

    assert (
        article["title"]
        == "نتيجة وملخص وأهداف مباراة ريال مدريد ضد برشلونة (3 - 1) اليوم في الدوري الإسباني"
    )
    assert article["labels"] == ["ملخص وأهداف", "نتائج المباريات", "أهداف اليوم", "الدوري الإسباني"]

    content = article["content"]
    # 16:9 responsive highlight iframe with sandbox and no-referrer
    assert "<iframe" in content
    assert "padding-bottom: 56.25%" in content
    assert "https://www.youtube.com/embed/dQw4w9WgXcQ" in content
    assert 'referrerpolicy="no-referrer"' in content
    assert "sandbox=" in content

    # Visual match timeline icons
    assert "⚽" in content
    assert "🟨" in content
    assert "🟥" in content
    assert "🔄" in content
    assert "فينيسيوس جونيور" in content
    assert "ليفاندوفسكي" in content

    # Comprehensive 800+ word tactical review section
    tactical_match = re.search(r'<article id="kora-tactical-review".*?</article>', content, re.S)
    assert tactical_match is not None
    tactical_words = _strip_html(tactical_match.group(0)).split()
    assert len(tactical_words) >= 800

    # Interactive POTM poll widget
    assert "من هو رجل المباراة؟" in content
    assert "kora-poll-option" in content
    assert "localStorage" in content


@pytest.mark.parametrize(
    ("raw_url", "expected_src"),
    [
        ("https://www.youtube.com/watch?v=abc123XYZ", "https://www.youtube.com/embed/abc123XYZ?rel=0"),
        ("https://youtu.be/abc123XYZ", "https://www.youtube.com/embed/abc123XYZ?rel=0"),
        ("https://www.dailymotion.com/video/x8abcde_highlights", "https://www.dailymotion.com/embed/video/x8abcde"),
        ("https://x.com/realmadrid/status/1234567890", "https://twitframe.com/show?url="),
    ],
)
def test_post_match_normalizes_video_highlight_embeds(raw_url: str, expected_src: str):
    match = {
        "id": "match_norm",
        "home_team": "الأهلي",
        "away_team": "الزمالك",
        "competition": "الدوري المصري",
        "home_score": 2,
        "away_score": 0,
        "highlight_embed_url": raw_url,
    }
    article = generate_blogger_article(match, stage="post_match")
    assert expected_src in article["content"]


def test_post_match_fallback_youtube_wrapper_and_min_word_count():
    match = {
        "id": "match_fallback",
        "home_team": "الأهلي",
        "away_team": "الزمالك",
        "competition": "الدوري",
        "home_score": 1,
        "away_score": 1,
    }
    article = generate_blogger_article(match, stage="post_match")
    content = article["content"]
    assert "kora-highlights-player" in content
    assert "https://www.youtube.com/results?search_query=" in content
    assert "listType=search" not in content
    assert "https://www.youtube.com/results?search_query=" in content

    tactical_match = re.search(r'<article id="kora-tactical-review".*?</article>', content, re.S)
    assert tactical_match is not None
    assert len(_strip_html(tactical_match.group(0)).split()) >= 800


def test_post_match_blocks_javascript_highlight_url_xss():
    match = {
        "id": "match_xss",
        "home_team": "Team <script>alert(1)</script>",
        "away_team": "Away",
        "competition": "League",
        "highlight_embed_url": "javascript:alert(1)",
    }
    article = generate_blogger_article(match, stage="post_match")
    assert "javascript:alert(1)" not in article["content"]
    assert "<script>alert(1)</script>" not in article["content"]


def test_invalid_stage_raises_value_error():
    with pytest.raises(ValueError, match="Unsupported article stage"):
        generate_blogger_article({"id": "m1"}, stage="invalid_stage")


# ---------------------------------------------------------------------------
# Auto-publisher: Top 3-5 capping & `published_articles.json` deduplication
# ---------------------------------------------------------------------------

def _make_detail(
    match_id: str,
    home_ar: str,
    away_ar: str,
    league_ar: str,
    kickoff: datetime,
    status: MatchStatus = MatchStatus.SCHEDULED,
    home_score: int = 0,
    away_score: int = 0,
) -> MatchDetail:
    match = Match(
        id=match_id,
        home_team=Team(id=f"{match_id}_h", name_ar=home_ar, name_en=home_ar),
        away_team=Team(id=f"{match_id}_a", name_ar=away_ar, name_en=away_ar),
        league=League(id=f"{match_id}_l", name_ar=league_ar, name_en=league_ar),
        status=status,
        kickoff_time=kickoff,
        home_score=home_score,
        away_score=away_score,
        events=[],
    )
    events = (
        [MatchEvent(minute=22, type="goal", player_name="Test Scorer", team_id=f"{match_id}_h")]
        if status == MatchStatus.FINISHED
        else []
    )
    return MatchDetail(match=match, events=events)


class _StubCatalog:
    def __init__(self, details: list[MatchDetail]) -> None:
        self._map = {d.match.id: d for d in details}

    def fixture_map(self, now=None):
        return dict(self._map)

    def get_detail(self, match_id: str, now=None):
        return self._map.get(match_id)


def test_get_top_trending_matches_strictly_caps_to_5_today(monkeypatch):
    now = datetime(2026, 11, 26, 14, 0, tzinfo=timezone.utc)
    yesterday = now - timedelta(days=1)
    tomorrow = now + timedelta(days=1)

    details = [
        _make_detail("m1", "ريال مدريد", "برشلونة", "الدوري الإسباني", now + timedelta(hours=2), MatchStatus.IN_PLAY),
        _make_detail("m2", "ليفربول", "مانشستر سيتي", "الدوري الإنجليزي الممتاز", now + timedelta(hours=3)),
        _make_detail("m3", "بايرن ميونخ", "بوروسيا دورتموند", "دوري أبطال أوروبا", now + timedelta(hours=4)),
        _make_detail("m4", "الهلال", "النصر", "دوري أبطال أوروبا", now + timedelta(hours=1), MatchStatus.FINISHED, 2, 1),
        _make_detail("m5", "الأهلي", "الزمالك", "الدوري المصري", now + timedelta(hours=5)),
        _make_detail("m6", "فياريال", "جيرونا", "الدوري الإسباني", now + timedelta(hours=6)),
        _make_detail("m7", "إيفرتون", "برينتفورد", "الدوري الإنجليزي الممتاز", now + timedelta(hours=6)),
        # Out-of-date or postponed matches must be excluded
        _make_detail("m_yest", "ريال مدريد", "أرسنال", "دوري أبطال أوروبا", yesterday, MatchStatus.IN_PLAY),
        _make_detail("m_tom", "برشلونة", "تشيلسي", "دوري أبطال أوروبا", tomorrow, MatchStatus.SCHEDULED),
        _make_detail("m_post", "نابولي", "ميلان", "الدوري الإيطالي", now + timedelta(hours=1), MatchStatus.POSTPONED),
    ]

    monkeypatch.setattr(publisher, "create_catalog", lambda _now=None: _StubCatalog(details))
    monkeypatch.setattr(publisher, "MAX_DAILY_MATCHES", 5)

    # Even if caller passes limit=10, hard cap is MAX_DAILY_MATCHES and only today's active/finished matches qualify
    top = publisher.get_top_trending_matches(limit=10, now=now)
    assert len(top) == 5
    returned_ids = {item["id"] for item in top}
    assert returned_ids.isdisjoint({"m_yest", "m_tom", "m_post"})

    # Finished match today gets stage="post_match"
    m4_item = next((item for item in top if item["id"] == "m4"), None)
    assert m4_item is not None
    assert m4_item["stage"] == "post_match"
    assert m4_item["home_score"] == 2
    assert m4_item["away_score"] == 1


def test_run_auto_publisher_deduplicates_across_cron_runs_and_transitions_stages(tmp_path, monkeypatch):
    now = datetime(2026, 11, 26, 14, 0, tzinfo=timezone.utc)
    details = [
        _make_detail("m1", "ريال مدريد", "برشلونة", "الدوري الإسباني", now + timedelta(hours=1), MatchStatus.SCHEDULED),
        _make_detail("m2", "ليفربول", "مانشستر سيتي", "الدوري الإنجليزي الممتاز", now + timedelta(hours=2), MatchStatus.SCHEDULED),
        _make_detail("m3", "الهلال", "النصر", "دوري روشن السعودي", now + timedelta(hours=3), MatchStatus.SCHEDULED),
        _make_detail("m4", "الأهلي", "الزمالك", "الدوري المصري", now + timedelta(hours=4), MatchStatus.SCHEDULED),
        _make_detail("m5", "بايرن ميونخ", "بوروسيا دورتموند", "دوري أبطال أوروبا", now + timedelta(hours=5), MatchStatus.SCHEDULED),
        _make_detail("m6", "أرسنال", "تشيلسي", "الدوري الإنجليزي الممتاز", now + timedelta(hours=6), MatchStatus.SCHEDULED),
    ]

    catalog = _StubCatalog(details)
    monkeypatch.setattr(publisher, "create_catalog", lambda _now=None: catalog)
    monkeypatch.setattr(publisher, "MAX_DAILY_MATCHES", 5)
    monkeypatch.setattr(
        publisher,
        "load_env_vars",
        lambda: {"SMTP_USER": "bot@example.com", "SMTP_PASSWORD": "secret", "BLOGGER_PUBLISH_EMAIL": "pub@blogger.com"},
    )

    sent_emails: list[tuple[str, str]] = []
    monkeypatch.setattr(
        publisher,
        "publish_article_via_email",
        lambda title, html_content: sent_emails.append((title, html_content)) or True,
    )
    monkeypatch.setattr(publisher, "publish_article_via_blogger_api", lambda *args, **kwargs: None)

    cache_path = tmp_path / "published_articles.json"
    out_dir = tmp_path / "daily_articles"

    # Run 1: publishes top MAX_DAILY_MATCHES pre_match articles
    first_run = publisher.run_auto_publisher(
        limit=5,
        cache_path=cache_path,
        output_dir=out_dir,
        platform_base_url="https://stream.example.pages.dev",
        now=now,
        open_browser=False,
    )
    expected_cap = publisher.MAX_DAILY_MATCHES
    assert len(first_run) == expected_cap
    assert len(sent_emails) == expected_cap
    assert cache_path.exists()

    # Run 2 (20 minutes later, same state): deduplication blocks all duplicates
    second_run = publisher.run_auto_publisher(
        limit=5,
        cache_path=cache_path,
        output_dir=out_dir,
        platform_base_url="https://stream.example.pages.dev",
        now=now + timedelta(minutes=20),
        open_browser=False,
    )
    assert second_run == []
    assert len(sent_emails) == expected_cap

    # Transition the first published match from SCHEDULED -> FINISHED
    first_published_id = first_run[0]["match_id"]
    idx = next(i for i, d in enumerate(details) if str(d.match.id) == first_published_id)
    m_obj = details[idx].match
    details[idx] = _make_detail(
        first_published_id,
        m_obj.home_team.name_ar,
        m_obj.away_team.name_ar,
        m_obj.league.name_ar,
        now + timedelta(hours=1),
        MatchStatus.FINISHED,
        3,
        1,
    )
    catalog._map[first_published_id] = details[idx]

    # Run 3: publishes ONLY m1 post_match article; m2..m5 pre_match remain deduplicated; m6 still capped
    third_run = publisher.run_auto_publisher(
        limit=5,
        cache_path=cache_path,
        output_dir=out_dir,
        platform_base_url="https://stream.example.pages.dev",
        now=now + timedelta(hours=3),
        open_browser=False,
    )
    assert len(third_run) == 1
    assert third_run[0]["match_id"] == first_published_id
    assert third_run[0]["stage"] == "post_match"
    assert len(sent_emails) == 6
    assert "ملخص وأهداف مباراة" in sent_emails[-1][0]
    assert "(3 - 1)" in sent_emails[-1][0]

    cached = json.loads(cache_path.read_text(encoding="utf-8"))
    assert f"{first_published_id}:pre_match" in cached["articles"]
    assert f"{first_published_id}:post_match" in cached["articles"]


def test_run_auto_publisher_does_not_cache_on_delivery_failure(tmp_path, monkeypatch):
    now = datetime(2026, 11, 26, 14, 0, tzinfo=timezone.utc)
    details = [
        _make_detail("m1", "ريال مدريد", "برشلونة", "الدوري الإسباني", now + timedelta(hours=1)),
    ]
    monkeypatch.setattr(publisher, "create_catalog", lambda _now=None: _StubCatalog(details))
    monkeypatch.setattr(
        publisher,
        "load_env_vars",
        lambda: {"SMTP_USER": "bot@example.com", "SMTP_PASSWORD": "secret", "BLOGGER_PUBLISH_EMAIL": "pub@blogger.com"},
    )
    monkeypatch.setattr(publisher, "publish_article_via_blogger_api", lambda *args, **kwargs: None)
    monkeypatch.setattr(publisher, "publish_article_via_email", lambda *args, **kwargs: False)

    cache_path = tmp_path / "published_articles.json"
    out_dir = tmp_path / "daily_articles"
    results = publisher.run_auto_publisher(
        cache_path=cache_path,
        output_dir=out_dir,
        now=now,
        open_browser=False,
    )
    assert len(results) == 1
    assert results[0]["published"] is False
    assert not publisher.is_article_published(publisher.load_published_articles(cache_path), "m1", "pre_match")


def test_publish_article_via_blogger_api_sends_labels(monkeypatch):
    captured: dict = {}

    class _FakeResp:
        def raise_for_status(self):
            return None

    def _fake_post(url, headers=None, json=None, timeout=None):
        captured["url"] = url
        captured["headers"] = headers
        captured["json"] = json
        return _FakeResp()

    monkeypatch.setattr(
        publisher,
        "load_env_vars",
        lambda: {"BLOGGER_BLOG_ID": "blog123", "BLOGGER_ACCESS_TOKEN": "tok-abc"},
    )
    monkeypatch.setattr(publisher.requests, "post", _fake_post)

    ok = publisher.publish_article_via_blogger_api(
        "Test Title",
        "<p>Body</p>",
        labels=["أهداف وملخصات", "أهداف اليوم", "الدوري الإسباني"],
    )
    assert ok is True
    assert captured["url"] == "https://www.googleapis.com/blogger/v3/blogs/blog123/posts/"
    assert captured["headers"]["Authorization"] == "Bearer tok-abc"
    assert captured["json"]["labels"] == ["أهداف وملخصات", "أهداف اليوم", "الدوري الإسباني"]


def test_load_published_articles_handles_corrupt_json(tmp_path):
    bad_path = tmp_path / "published_articles.json"
    bad_path.write_text("{corrupt json", encoding="utf-8")
    loaded = publisher.load_published_articles(bad_path)
    assert loaded == {"articles": {}}


def test_highlight_embed_normalizer_exact_domain_matching():
    match = {
        "id": "m_dropbox",
        "home_team": "Team A",
        "away_team": "Team B",
        "competition": "Cup",
        "highlight_embed_url": "https://www.dropbox.com/s/123/goal.mp4",
    }
    article = generate_blogger_article(match, stage="post_match")
    # Must NOT rewrite dropbox.com to twitframe
    assert "twitframe.com" not in article["content"]
    assert "https://www.dropbox.com/s/123/goal.mp4" in article["content"]


def test_resolve_blogger_access_token_prioritizes_refresh_token(monkeypatch):
    secrets = json.dumps({
        "token": "stale-token",
        "client_id": "cid",
        "client_secret": "csec",
        "refresh_token": "reftok",
    })

    class _Resp:
        def raise_for_status(self):
            return None
        def json(self):
            return {"access_token": "fresh-refreshed-token"}

    monkeypatch.setattr(publisher.requests, "post", lambda *a, **kw: _Resp())
    tok = publisher._resolve_blogger_access_token(
        env_vars={"BLOGGER_CLIENT_SECRETS": secrets}
    )
    assert tok == "fresh-refreshed-token"


def test_article_schema_includes_news_article_and_broadcast_or_video_object():
    pre_match = {
        "id": "m_seo_1",
        "home_team": "ريال مدريد",
        "away_team": "ليفربول",
        "competition": "دوري أبطال أوروبا",
        "kickoff_time": "2026-11-30T20:00:00Z",
        "venue": "سانتياغو برنابيو",
        "channel": "beIN Sports 1 HD",
    }
    pre = generate_blogger_article(pre_match, stage="pre_match")
    assert '"@type": "SportsEvent"' in pre["content"]
    assert '"@type": "NewsArticle"' in pre["content"]
    assert '"@type": "BroadcastEvent"' in pre["content"]

    post_match = dict(
        pre_match,
        home_score=2,
        away_score=1,
        status="FINISHED",
        highlight_embed_url="https://www.youtube.com/embed/dQw4w9WgXcQ",
    )
    post = generate_blogger_article(post_match, stage="post_match")
    assert '"@type": "SportsEvent"' in post["content"]
    assert '"@type": "NewsArticle"' in post["content"]
    assert '"@type": "VideoObject"' in post["content"]


def test_article_has_no_keyword_stuffing_block():
    match = {
        "id": "m_seo_2",
        "home_team": "الأهلي",
        "away_team": "الزمالك",
        "competition": "الدوري المصري",
        "kickoff_time": "2026-11-30T19:00:00Z",
    }
    pre = generate_blogger_article(match, stage="pre_match")
    post = generate_blogger_article(dict(match, home_score=2, away_score=0), stage="post_match")
    assert "الكلمات الدلالية الرائجة" not in pre["content"]
    assert "الكلمات الدلالية الرائجة" not in post["content"]


def test_article_localizes_english_team_names_to_arabic():
    match = {
        "id": "m_seo_3",
        "home_team": "Real Madrid",
        "away_team": "Liverpool",
        "competition": "دوري أبطال أوروبا",
        "kickoff_time": "2026-11-30T20:00:00Z",
    }
    article = generate_blogger_article(match, stage="pre_match")
    assert "ريال مدريد" in article["title"]
    assert "ليفربول" in article["title"]
    assert "Real Madrid" not in article["title"]
    assert "Liverpool" not in article["title"]


def test_publish_article_via_email_sanitizes_scripts_and_ad_urls(monkeypatch):
    import smtplib

    captured: dict = {}

    class _FakeSMTP:
        def __init__(self, host, port, timeout=None):
            captured["host"] = host
            captured["port"] = port

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def ehlo(self):
            pass

        def starttls(self):
            pass

        def login(self, user, pwd):
            captured["user"] = user

        def sendmail(self, sender, recipients, raw_msg):
            captured["sender"] = sender
            captured["recipients"] = recipients
            captured["raw_msg"] = raw_msg

    monkeypatch.setattr(
        publisher,
        "load_env_vars",
        lambda: {
            "SMTP_USER": "sender@gmail.com",
            "SMTP_PASSWORD": "app-password",
            "BLOGGER_PUBLISH_EMAIL": "user.secret@blogger.com",
        },
    )
    monkeypatch.setattr(smtplib, "SMTP", _FakeSMTP)

    article = generate_blogger_article(
        {
            "id": "m_mail_clean",
            "home_team": "ليفربول",
            "away_team": "ريال مدريد",
            "competition": "دوري أبطال أوروبا",
            "kickoff_time": "2026-11-30T20:00:00Z",
        },
        platform_base_url="https://kora-stream-cinema.pages.dev",
        stage="pre_match",
    )

    ok = publisher.publish_article_via_email(article["title"], article["content"])
    assert ok is True
    import email as _email
    parsed = _email.message_from_string(captured["raw_msg"])
    assert parsed["Message-ID"]
    parts = {
        part.get_content_type(): part.get_payload(decode=True).decode("utf-8")
        for part in parsed.walk()
        if part.get_content_maintype() == "text"
    }
    assert "text/plain" in parts
    assert "text/html" in parts
    decoded_html = parts["text/html"]
    assert "budgetezy.org" not in decoded_html
    assert "czernik.org" not in decoded_html
    assert "<script" not in decoded_html.lower()
    assert "display:none" not in decoded_html.lower()
    assert "https://kora-stream-cinema.pages.dev/match/m_mail_clean" in decoded_html


def test_build_article_seo_slug_uses_english_or_arabic_lookup():
    from src.live_score.domain.article_generator import build_article_seo_slug

    pre = generate_blogger_article(
        {
            "id": "401879213",
            "home_team": "تشيلسي",
            "away_team": "ليفربول",
            "home_team_en": "Chelsea",
            "away_team_en": "Liverpool",
            "competition": "الدوري الإنجليزي الممتاز",
            "kickoff_time": "2026-12-05T15:30:00Z",
        },
        stage="pre_match",
    )
    assert pre["slug"] == "chelsea-vs-liverpool-live-401879213"

    post_slug = build_article_seo_slug(
        {"id": "401882783", "home_team": "برشلونة", "away_team": "ريال مدريد"},
        stage="post_match",
    )
    assert post_slug == "barcelona-vs-real-madrid-highlights-401882783"


def test_publish_article_via_blogger_api_two_step_slug_and_patch(monkeypatch):
    calls: list[dict] = []

    class _Resp:
        def __init__(self, payload: dict):
            self._payload = payload

        def raise_for_status(self):
            return None

        def json(self):
            return self._payload

    def _fake_post(url, headers=None, json=None, timeout=None):
        calls.append({"method": "POST", "url": url, "json": json})
        return _Resp({
            "id": "post-999",
            "url": "https://kora-live-to.blogspot.com/2026/12/chelsea-vs-liverpool-live-401879213.html",
        })

    def _fake_patch(url, headers=None, json=None, timeout=None):
        calls.append({"method": "PATCH", "url": url, "json": json})
        return _Resp({
            "id": "post-999",
            "title": json["title"],
            "url": "https://kora-live-to.blogspot.com/2026/12/chelsea-vs-liverpool-live-401879213.html",
        })

    monkeypatch.setattr(
        publisher,
        "load_env_vars",
        lambda: {"BLOGGER_BLOG_ID": "blog123", "BLOGGER_ACCESS_TOKEN": "tok-abc"},
    )
    monkeypatch.setattr(publisher.requests, "post", _fake_post)
    monkeypatch.setattr(publisher.requests, "patch", _fake_patch)

    meta: dict = {}
    ok = publisher.publish_article_via_blogger_api(
        "مشاهدة مباراة تشيلسي وليفربول بث مباشر اليوم",
        "<p>Body</p>",
        labels=["بث مباشر"],
        out_meta=meta,
        slug="chelsea-vs-liverpool-live-401879213",
    )
    assert ok is True
    assert len(calls) == 2
    assert calls[0]["method"] == "POST"
    assert calls[0]["json"]["title"] == "chelsea-vs-liverpool-live-401879213"
    assert calls[1]["method"] == "PATCH"
    assert calls[1]["url"] == "https://www.googleapis.com/blogger/v3/blogs/blog123/posts/post-999"
    assert calls[1]["json"] == {"title": "مشاهدة مباراة تشيلسي وليفربول بث مباشر اليوم"}
    assert meta["post_id"] == "post-999"
    assert meta["url"].endswith("chelsea-vs-liverpool-live-401879213.html")


def test_resolve_blogger_access_token_individual_client_secrets(monkeypatch):
    captured: dict = {}

    class _Resp:
        ok = True
        status_code = 200

        def raise_for_status(self):
            return None

        def json(self):
            return {"access_token": "tok-from-individual"}

    def _fake_post(url, data=None, timeout=None):
        captured["data"] = data
        return _Resp()

    monkeypatch.setattr(publisher.requests, "post", _fake_post)
    tok = publisher._resolve_blogger_access_token(
        {
            "BLOGGER_CLIENT_ID": "cid-1",
            "BLOGGER_CLIENT_SECRET": "csec-1",
            "BLOGGER_REFRESH_TOKEN": "rtok-1",
        }
    )
    assert tok == "tok-from-individual"
    assert captured["data"]["client_id"] == "cid-1"
    assert captured["data"]["refresh_token"] == "rtok-1"


def test_run_auto_publisher_reconciles_stale_unverified_email_when_api_enabled(tmp_path, monkeypatch):
    now = datetime(2026, 12, 5, 20, 0, tzinfo=timezone.utc)
    details = [
        _make_detail("401879214", "Brentford", "Manchester City", "الدوري الإنجليزي الممتاز", now + timedelta(hours=1)),
    ]
    monkeypatch.setattr(publisher, "create_catalog", lambda _now=None: _StubCatalog(details))
    monkeypatch.setattr(
        publisher,
        "load_env_vars",
        lambda: {
            "BLOGGER_BLOG_ID": "blog123",
            "BLOGGER_ACCESS_TOKEN": "tok-live",
        },
    )
    monkeypatch.setattr(publisher, "resolve_blogger_post_urls_from_feed", lambda *a, **kw: 0)

    api_calls: list[dict] = []

    def _fake_api(title, content, labels=None, out_meta=None, *, slug=None):
        api_calls.append({"title": title, "slug": slug})
        if out_meta is not None:
            out_meta["post_id"] = "live-777"
            out_meta["url"] = f"https://kora-live-to.blogspot.com/2026/12/{slug}.html"
        return True

    monkeypatch.setattr(publisher, "publish_article_via_blogger_api", _fake_api)

    cache_path = tmp_path / "published_articles.json"
    cache_path.write_text(
        json.dumps(
            {
                "articles": {
                    "401879214:pre_match": {
                        "match_id": "401879214",
                        "stage": "pre_match",
                        "date": "2026-12-05",
                        "title": "Old stuck email title",
                        "method": "email",
                        "published_at": "2026-12-05T00:01:00+00:00",
                    }
                }
            }
        ),
        encoding="utf-8",
    )

    res = publisher.run_auto_publisher(
        cache_path=cache_path,
        output_dir=tmp_path / "articles",
        platform_base_url="https://kora-stream-cinema.pages.dev",
        now=now,
        open_browser=False,
    )
    assert len(res) == 1
    assert res[0]["published"] is True
    assert res[0]["method"] == "blogger_api"
    assert len(api_calls) == 1
    assert api_calls[0]["slug"] == "brentford-vs-manchester-city-live-401879214"

    saved = json.loads(cache_path.read_text(encoding="utf-8"))
    entry = saved["articles"]["401879214:pre_match"]
    assert entry["method"] == "blogger_api"
    assert entry["post_id"] == "live-777"
    assert entry["url"].endswith("brentford-vs-manchester-city-live-401879214.html")


def test_setup_blogger_oauth_helpers(tmp_path):
    from scripts.setup_blogger_oauth import _load_client_pair, upsert_env_values

    secret_file = tmp_path / "client_secret_test.json"
    secret_file.write_text(
        json.dumps({"installed": {"client_id": "cid-json", "client_secret": "csec-json"}}),
        encoding="utf-8",
    )
    cid, csec = _load_client_pair(client_secrets_file=secret_file)
    assert (cid, csec) == ("cid-json", "csec-json")

    env_file = tmp_path / ".env"
    env_file.write_text("EXISTING=keep\nBLOGGER_REFRESH_TOKEN=old\n", encoding="utf-8")
    upsert_env_values(env_file, {"BLOGGER_REFRESH_TOKEN": "new_tok", "BLOGGER_CLIENT_ID": "cid-json"})
    text = env_file.read_text(encoding="utf-8")
    assert "EXISTING=keep" in text
    assert "BLOGGER_REFRESH_TOKEN=new_tok" in text
    assert "BLOGGER_CLIENT_ID=cid-json" in text


def test_article_localizes_asko_kara_to_arabic():
    art = generate_blogger_article(
        {
            "id": "401932119",
            "home_team": "ASKO Kara",
            "away_team": "Al Ahly",
            "competition": "كأس الكونفيدرالية الأفريقية",
            "kickoff_time": "2026-12-06T16:00:00Z",
        },
        stage="pre_match",
    )
    assert "أسكو كارا" in art["title"]
    assert "الأهلي" in art["title"]
    assert art["slug"] == "asko-kara-vs-al-ahly-live-401932119"


def test_goals_coverage_liveblog_schema_and_post_upsert(monkeypatch):
    from unittest.mock import MagicMock
    import scripts.auto_blogger_publisher as pub

    art = generate_blogger_article(
        {
            "id": "401882784",
            "home_team": "أتلتيكو مدريد",
            "away_team": "ريال بيتيس",
            "competition": "الدوري الإسباني",
            "home_score": 5,
            "away_score": 6,
            "kickoff_time": "2026-12-06T20:00:00Z",
            "events": [
                {"type": "goal", "minute": 6, "player_name": "Marc Pubill", "assist_player": "Koke"},
                {"type": "goal", "minute": 39, "player_name": "Isco"},
            ],
        },
        stage="post_match",
    )
    assert "goals-coverage-box" in art["content"]
    assert "Marc Pubill" in art["content"]
    assert "صناعة: Koke" in art["content"]
    assert '"@type": "LiveBlogPosting"' in art["content"]
    assert '"liveBlogUpdate"' in art["content"]
    assert "نتيجة وملخص وأهداف مباراة أتلتيكو مدريد ضد ريال بيتيس (5 - 6)" in art["title"]

    monkeypatch.setattr(pub, "load_env_vars", lambda: {"BLOGGER_BLOG_ID": "blog1", "BLOGGER_ACCESS_TOKEN": "tok"})
    patch_resp = MagicMock()
    patch_resp.json.return_value = {"id": "pre-999", "url": "https://modaraj360.blogspot.com/2026/12/atleti.html"}
    patch_resp.raise_for_status.return_value = None
    post_mock = MagicMock()
    patch_mock = MagicMock(return_value=patch_resp)
    monkeypatch.setattr(pub.requests, "post", post_mock)
    monkeypatch.setattr(pub.requests, "patch", patch_mock)

    out_meta: dict[str, object] = {}
    ok = pub.publish_article_via_blogger_api(
        art["title"],
        art["content"],
        labels=art["labels"],
        out_meta=out_meta,
        existing_post_id="pre-999",
    )
    assert ok is True
    assert patch_mock.call_count == 1
    assert post_mock.call_count == 0
    assert out_meta.get("updated_in_place") is True




