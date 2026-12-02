# -*- coding: utf-8 -*-
"""TDD tests for Slice 4: Clean 4:5 FB Engine, Official Lineup Gate, Anti-Burst Pacing & Quiet-Day Cards."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone


def test_clean_facebook_sanitizer_strips_piracy_and_urls():
    from src.live_score.domain.facebook_caption import sanitize_clean_facebook_text

    dirty = "مشاهدة البث المباشر يلا شوت سيرفرات VIP https://evil.com/stream قمة الهلال والنصر"
    clean = sanitize_clean_facebook_text(dirty)
    for banned in ("بث مباشر", "البث المباشر", "يلا شوت", "سيرفرات", "https://"):
        assert banned not in clean
    assert "الهلال والنصر" in clean


def test_official_lineup_poster_html_is_4x5_and_lists_both_formations_and_starters():
    from src.live_score.domain.facebook_poster import build_official_lineup_poster_html

    match = {
        "id": "401999111",
        "home_team": "الهلال",
        "away_team": "النصر",
        "competition": "دوري روشن السعودي",
        "home_formation": "4-2-3-1",
        "away_formation": "4-3-3",
        "lineups_confirmed": True,
        "home_lineup": [{"name": f"هلال {i}", "number": str(i), "position": "MF"} for i in range(1, 12)],
        "away_lineup": [{"name": f"نصر {i}", "number": str(i), "position": "MF"} for i in range(1, 12)],
    }
    html = build_official_lineup_poster_html(match)
    assert "1350px" in html
    assert "التشكيلة الرسمية" in html
    assert "4-2-3-1" in html
    assert "4-3-3" in html
    assert "هلال 1" in html
    assert "نصر 11" in html


def test_official_lineup_gate_timing_and_fallback():
    from scripts.auto_facebook_publisher import _is_match_due_for_auto_post

    now = datetime(2026, 12, 2, 18, 0, tzinfo=timezone.utc)

    # 60 min before kickoff WITH confirmed lineups -> DUE!
    confirmed_60m = {
        "id": "401999111",
        "status": "SCHEDULED",
        "stage": "pre_match",
        "kickoff_time": (now + timedelta(minutes=60)).isoformat(),
        "lineups_confirmed": True,
    }
    assert _is_match_due_for_auto_post(confirmed_60m, now) is True

    # 60 min before kickoff WITHOUT confirmed lineups -> WAIT for lineups!
    unconfirmed_60m = dict(confirmed_60m, lineups_confirmed=False)
    assert _is_match_due_for_auto_post(unconfirmed_60m, now) is False

    # 20 min before kickoff WITHOUT confirmed lineups -> SAFE FALLBACK DUE!
    unconfirmed_20m = dict(unconfirmed_60m, kickoff_time=(now + timedelta(minutes=20)).isoformat())
    assert _is_match_due_for_auto_post(unconfirmed_20m, now) is True

    # Already kicked off (15 min ago) pre_match -> NOT DUE!
    already_started = dict(confirmed_60m, kickoff_time=(now - timedelta(minutes=15)).isoformat())
    assert _is_match_due_for_auto_post(already_started, now) is False


def test_anti_burst_cooldown_helper():
    from scripts.auto_facebook_publisher import _is_within_cooldown

    now = datetime(2026, 12, 2, 18, 0, tzinfo=timezone.utc)
    recent_cache = {"posts": {"match:1:pre_match:2026-12-02": {"published_at": (now - timedelta(minutes=15)).isoformat()}}}
    old_cache = {"posts": {"match:1:pre_match:2026-12-02": {"published_at": (now - timedelta(minutes=60)).isoformat()}}}

    assert _is_within_cooldown(recent_cache, now, cooldown_minutes=45) is True
    assert _is_within_cooldown(old_cache, now, cooldown_minutes=45) is False


def test_explicit_unconfirmed_lineups_with_11_predicted_starters_blocked_from_gate_and_headline():
    from scripts.auto_facebook_publisher import _is_match_due_for_auto_post
    from src.live_score.domain.facebook_caption import build_match_copy

    now = datetime(2026, 12, 2, 18, 0, tzinfo=timezone.utc)
    predicted_match = {
        "id": "401999222",
        "home_team": "الأهلي",
        "away_team": "الزمالك",
        "competition": "الدوري المصري",
        "status": "SCHEDULED",
        "stage": "pre_match",
        "kickoff_time": (now + timedelta(minutes=60)).isoformat(),
        "lineups_confirmed": False,
        "home_lineup": [{"name": f"أهلي {i}", "number": str(i), "position": "MF"} for i in range(1, 12)],
        "away_lineup": [{"name": f"زمالك {i}", "number": str(i), "position": "MF"} for i in range(1, 12)],
    }

    assert _is_match_due_for_auto_post(predicted_match, now) is False

    copy = build_match_copy(predicted_match, stage="pre_match")
    assert "التشكيلة الرسمية نزلت!" not in copy["caption"]
    assert "قمة منتظرة اليوم" in copy["caption"]


def test_quiet_day_copy_and_poster_are_clean_xss_safe_and_4x5():
    from src.live_score.domain.facebook_caption import _BANNED_FB_PHRASES, build_quiet_day_copy
    from src.live_score.domain.facebook_poster import build_quiet_day_evergreen_poster_html

    xss_title = "صراع الصدارة <script>alert(1)</script> بث مباشر يلا شوت https://evil.test"
    xss_rows = [
        "1. الهلال — 42 نقطة <img src=x onerror=alert(2)> سيرفرات VIP",
        "2. النصر — 40 نقطة",
    ]
    xss_question = "من يحسم اللقب؟ https://spam.example مشاهدة البث المباشر"

    copy = build_quiet_day_copy(
        title=xss_title,
        rows=xss_rows,
        debate_question=xss_question,
    )
    assert "https://" not in copy["caption"]
    assert "http://" not in copy["caption"]
    for banned in _BANNED_FB_PHRASES:
        assert banned not in copy["caption"]
    assert "utm_campaign=quiet_day_evergreen" in copy["first_comment"]

    clean_title = "صراع الصدارة <script>alert(1)</script>"
    clean_rows = ["1. الهلال — 42 نقطة <img src=x onerror=alert(2)>", "2. النصر — 40 نقطة"]
    poster_html = build_quiet_day_evergreen_poster_html(
        title=clean_title,
        rows=clean_rows,
        subtitle="تحليل <b>كورة لايف</b>",
    )
    assert "1080px" in poster_html
    assert "1350px" in poster_html
    assert "<script>alert(1)</script>" not in poster_html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in poster_html
    assert "<img src=x onerror=alert(2)>" not in poster_html
    assert "&lt;b&gt;كورة لايف&lt;/b&gt;" in poster_html
    for banned in _BANNED_FB_PHRASES:
        assert banned not in poster_html


def test_demo_matches_strictly_blocked_by_auto_post_gate():
    from scripts.auto_facebook_publisher import _is_match_due_for_auto_post

    now = datetime(2026, 12, 2, 18, 0, tzinfo=timezone.utc)
    for demo_id in ("match_clasico", "match_liverpool_city"):
        demo_pre = {
            "id": demo_id,
            "status": "SCHEDULED",
            "stage": "pre_match",
            "kickoff_time": (now + timedelta(minutes=15)).isoformat(),
            "lineups_confirmed": True,
        }
        demo_post = {
            "id": demo_id,
            "status": "FINISHED",
            "stage": "post_match",
            "kickoff_time": (now - timedelta(hours=2)).isoformat(),
        }
        assert _is_match_due_for_auto_post(demo_pre, now) is False
        assert _is_match_due_for_auto_post(demo_post, now) is False


def test_stale_post_match_over_6h_old_is_not_due():
    from scripts.auto_facebook_publisher import _is_match_due_for_auto_post

    now = datetime(2026, 12, 2, 18, 0, tzinfo=timezone.utc)
    stale_post = {
        "id": "401999333",
        "status": "FINISHED",
        "stage": "post_match",
        "kickoff_time": (now - timedelta(hours=6, minutes=1)).isoformat(),
    }
    fresh_post = dict(stale_post, kickoff_time=(now - timedelta(hours=3)).isoformat())

    assert _is_match_due_for_auto_post(stale_post, now) is False
    assert _is_match_due_for_auto_post(fresh_post, now) is True
