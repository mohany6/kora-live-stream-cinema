# -*- coding: utf-8 -*-
"""TDD tests for Slice 5: Link-Free Viral Remotion Reels, Follow CTA, Official Lineup Hook & Anti-Burst Cap."""

from __future__ import annotations


def test_reel_script_is_100_percent_link_free_and_has_follow_cta():
    from src.live_score.domain.facebook_reel_script import build_reel_script

    match = {
        "id": "401999111",
        "home_team": "الهلال",
        "away_team": "النصر",
        "competition": "دوري روشن السعودي",
        "kickoff_time": "2026-12-02T18:00:00+00:00",
        "channel": "SSC 1 HD",
        "lineups_confirmed": True,
        "home_formation": "4-2-3-1",
        "away_formation": "4-3-3",
    }
    payload = build_reel_script(match, stage="pre_match")
    assert "http://" not in payload["description"]
    assert "https://" not in payload["description"]
    assert "http://" not in payload["first_comment"]
    assert "https://" not in payload["first_comment"]
    assert "بث مباشر" not in payload["description"]
    assert "تابع" in payload["cta_text"]
    assert "التشكيلة الرسمية" in payload["hook_text"]


def test_post_match_reel_script_is_link_free_and_prompts_follow_and_debate():
    from src.live_score.domain.facebook_reel_script import build_reel_script

    match = {
        "id": "401999112",
        "home_team": "ريال مدريد",
        "away_team": "برشلونة",
        "competition": "الدوري الإسباني",
        "home_score": 2,
        "away_score": 1,
        "events": [{"type": "goal", "player": "مبابي", "minute": "88", "side": "home"}],
    }
    payload = build_reel_script(match, stage="post_match")
    assert "https://" not in payload["first_comment"]
    assert "تابع" in payload["cta_text"]
    assert "مبابي" in payload["voiceover_text"]
