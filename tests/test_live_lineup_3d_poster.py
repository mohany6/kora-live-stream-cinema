# -*- coding: utf-8 -*-
"""TDD tests for 3D-Pitch Stadium Lineup Posters & Live Lineups Workflow."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from live_score.domain.facebook_poster import (
    _layout_players_by_formation,
    build_official_lineup_poster_html,
)
from live_score.domain.lineup_fetcher import parse_espn_summary_lineups
from scripts.auto_facebook_publisher import run_facebook_publisher


def _make_players(prefix: str) -> list[dict[str, Any]]:
    positions = ["GK", "DF", "DF", "DF", "DF", "MF", "MF", "AM", "AM", "AM", "FW"]
    return [
        {
            "name": f"{prefix}_{i}",
            "number": str(i),
            "position": positions[i - 1],
            "formation_place": i,
            "athlete_id": str(1000 + i),
            "headshot_url": f"https://a.espncdn.com/combiner/i?img=/i/headshots/soccer/players/full/{1000 + i}.png&w=180&h=130",
        }
        for i in range(1, 12)
    ]


def test_parse_espn_summary_lineups_extracts_athlete_headshot_url() -> None:
    def _roster(prefix: str, side: str) -> dict[str, Any]:
        entries = []
        for i in range(1, 12):
            entries.append(
                {
                    "starter": True,
                    "formationPlace": i,
                    "athlete": {
                        "id": str(5000 + i),
                        "displayName": f"{prefix}{i}",
                        "jersey": str(i),
                    },
                    "position": {"abbreviation": "GK" if i == 1 else "MF"},
                }
            )
        return {"homeAway": side, "formation": "4-2-3-1", "team": {"id": side, "displayName": side}, "roster": entries}

    parsed = parse_espn_summary_lineups({"rosters": [_roster("H", "home"), _roster("A", "away")]})
    assert parsed["confirmed"] is True
    first = parsed["home"]["starters"][0]
    assert first["athlete_id"] == "5001"
    assert "5001.png" in first["headshot_url"]


def test_layout_players_by_formation_handles_4231_433_352_and_fallback() -> None:
    players = _make_players("P")
    rows_4231 = _layout_players_by_formation(players, "4-2-3-1")
    assert [len(r) for r in rows_4231] == [1, 4, 2, 3, 1]

    rows_433 = _layout_players_by_formation(players, "4-3-3")
    assert [len(r) for r in rows_433] == [1, 4, 3, 3]

    rows_352 = _layout_players_by_formation(players, "3-5-2")
    assert [len(r) for r in rows_352] == [1, 3, 5, 2]

    rows_fallback = _layout_players_by_formation(players, "")
    assert [len(r) for r in rows_fallback] == [1, 4, 3, 3]


def test_build_team_3d_pitch_lineup_poster_html_renders_4x5_3d_pitch_and_11_players() -> None:
    match = {
        "id": "401915367",
        "home_team": "أرسنال",
        "away_team": "ريال مدريد",
        "competition": "دوري أبطال أوروبا",
        "home_formation": "4-2-3-1",
        "away_formation": "4-2-3-1",
        "home_lineup": _make_players("ARS"),
        "away_lineup": _make_players("RMA"),
    }
    html_home = build_official_lineup_poster_html(match, focus_side="home")
    assert "1080px" in html_home
    assert "1350px" in html_home
    assert "perspective: 1100px" in html_home
    assert "MODARAJ 360" in html_home
    assert "أرسنال" in html_home
    assert "ARS_11" in html_home

    html_away = build_official_lineup_poster_html(match, focus_side="away")
    assert "ريال مدريد" in html_away
    assert "RMA_11" in html_away


def test_run_live_lineups_mode_publishes_separate_home_and_away_posters_with_fb_seo(
    tmp_path: Path, monkeypatch: Any
) -> None:
    now = datetime(2026, 12, 9, 18, 30, tzinfo=timezone.utc)
    kickoff = (now + timedelta(minutes=60)).isoformat()
    fake_match = {
        "id": "401915367",
        "home_team": "أرسنال",
        "away_team": "ريال مدريد",
        "competition": "دوري أبطال أوروبا",
        "kickoff_time": kickoff,
        "status": "SCHEDULED",
        "lineups_confirmed": True,
        "home_formation": "4-2-3-1",
        "away_formation": "4-2-3-1",
        "home_lineup": _make_players("ARS"),
        "away_lineup": _make_players("RMA"),
    }

    fb_calls: list[dict[str, Any]] = []

    monkeypatch.setattr("scripts.auto_facebook_publisher.get_top_trending_matches", lambda **kw: [fake_match])
    monkeypatch.setattr("scripts.auto_facebook_publisher.hydrate_match_lineups", lambda m: dict(m))
    monkeypatch.setattr(
        "scripts.auto_facebook_publisher.render_poster_png",
        lambda html_s, out_p: (out_p.parent.mkdir(parents=True, exist_ok=True), out_p.write_bytes(b"\x89PNG\r\n\x1a\n"))[1] and out_p,
    )

    def _fake_fb_pub(*, page_id: str, access_token: str, image_path: Path, caption: str, first_comment: str, **kw: Any) -> dict[str, Any]:
        fb_calls.append({"image_path": image_path.name, "caption": caption, "first_comment": first_comment})
        return {"post_id": f"fb_lu_{len(fb_calls)}", "comment_id": "c1", "photo_id": "ph1"}

    monkeypatch.setattr("scripts.auto_facebook_publisher.publish_photo_with_first_comment", _fake_fb_pub)

    fb_cache = tmp_path / "published_facebook.json"
    res1 = run_facebook_publisher(
        mode="lineups",
        fb_cache_path=fb_cache,
        out_dir=tmp_path / "assets",
        env_vars={"FB_PAGE_ID": "p1", "FB_PAGE_ACCESS_TOKEN": "tok"},
        now=now,
    )
    assert res1["ok"] is True
    assert len(fb_calls) == 2
    for call in fb_calls:
        assert "https://" not in call["caption"]
        assert "utm_source=facebook" in call["first_comment"]

    saved = json.loads(fb_cache.read_text(encoding="utf-8"))
    assert "lineup:401915367:home:2026-12-09" in saved["posts"]
    assert "lineup:401915367:away:2026-12-09" in saved["posts"]

    # Second run -> deduplicated, 0 new FB calls
    res2 = run_facebook_publisher(
        mode="lineups",
        fb_cache_path=fb_cache,
        out_dir=tmp_path / "assets",
        env_vars={"FB_PAGE_ID": "p1", "FB_PAGE_ACCESS_TOKEN": "tok"},
        now=now,
    )
    assert res2["ok"] is True
    assert len(fb_calls) == 2


def test_daily_news_and_tables_workflow_runs_live_lineups_mode() -> None:
    wf_path = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "daily_news_and_tables.yml"
    content = wf_path.read_text(encoding="utf-8")
    assert "scripts/auto_facebook_publisher.py --mode lineups --soft-fail" in content
