# -*- coding: utf-8 -*-
"""TDD tests for Slice 2: Demo-match guard, GCC priority weighting, and Official Lineup fetcher."""

from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace

import pytest


def test_is_demo_match_blocks_known_demo_fixtures():
    from src.live_score.domain.lineup_fetcher import is_demo_match

    assert is_demo_match({"id": "match_clasico", "home_team": "ريال مدريد"}) is True
    assert is_demo_match({"id": "match_liverpool_city"}) is True
    assert is_demo_match({"id": "demo_001"}) is True
    assert is_demo_match({"id": "401879225", "is_demo": True}) is True
    assert is_demo_match(SimpleNamespace(id="match_clasico")) is True
    assert is_demo_match({"id": "401888239", "home_team": "الهلال"}) is False


def test_parse_espn_summary_lineups_confirms_only_when_both_teams_have_11_starters():
    from src.live_score.domain.lineup_fetcher import parse_espn_summary_lineups

    def _mk_roster(prefix: str, count: int) -> list[dict]:
        return [
            {
                "starter": True,
                "formationPlace": i + 1,
                "position": {"abbreviation": "GK" if i == 0 else "MF"},
                "athlete": {"displayName": f"{prefix} Player {i + 1}", "jersey": str(i + 1)},
            }
            for i in range(count)
        ] + [
            {
                "starter": False,
                "position": {"abbreviation": "FW"},
                "athlete": {"displayName": f"{prefix} Sub 1", "jersey": "99"},
            }
        ]

    full_payload = {
        "rosters": [
            {"homeAway": "home", "formation": "4-3-3", "roster": _mk_roster("Home", 11)},
            {"homeAway": "away", "formation": "4-2-3-1", "roster": _mk_roster("Away", 11)},
        ]
    }
    res = parse_espn_summary_lineups(full_payload)
    assert res["confirmed"] is True
    assert res["source"] == "espn"
    assert res["home"]["formation"] == "4-3-3"
    assert len(res["home"]["starters"]) == 11
    assert len(res["home"]["bench"]) == 1
    assert res["away"]["formation"] == "4-2-3-1"
    assert len(res["away"]["starters"]) == 11

    # Partial (only 10 starters on away) MUST NOT be marked confirmed
    partial_payload = {
        "rosters": [
            {"homeAway": "home", "formation": "4-3-3", "roster": _mk_roster("Home", 11)},
            {"homeAway": "away", "formation": "4-2-3-1", "roster": _mk_roster("Away", 10)},
        ]
    }
    partial_res = parse_espn_summary_lineups(partial_payload)
    assert partial_res["confirmed"] is False


def test_parse_fotmob_match_lineups_fallback():
    from src.live_score.domain.lineup_fetcher import parse_fotmob_match_lineups

    def _mk_players(prefix: str, n: int) -> list[dict]:
        return [{"name": f"{prefix} {i}", "shirtNumber": str(i), "positionStringShort": "MF"} for i in range(1, n + 1)]

    payload = {
        "content": {
            "lineup": {
                "homeTeam": {"formation": "4-4-2", "starters": _mk_players("H", 11), "subs": _mk_players("HS", 3)},
                "awayTeam": {"formation": "3-5-2", "starters": _mk_players("A", 11), "subs": _mk_players("AS", 3)},
            }
        }
    }
    res = parse_fotmob_match_lineups(payload)
    assert res["confirmed"] is True
    assert res["source"] == "fotmob"
    assert res["home"]["formation"] == "4-4-2"
    assert res["away"]["formation"] == "3-5-2"
    assert len(res["home"]["starters"]) == 11
    assert len(res["away"]["starters"]) == 11


def test_score_match_trend_rejects_demo_and_prioritizes_saudi_pro_league():
    from scripts.auto_blogger_publisher import score_match_trend

    today = "2026-12-02"
    kickoff = datetime(2026, 12, 2, 18, 0, tzinfo=timezone.utc)

    demo = SimpleNamespace(
        id="match_clasico",
        kickoff_time=kickoff,
        status="SCHEDULED",
        league=SimpleNamespace(name_ar="الدوري الإسباني", name_en="La Liga"),
        home_team=SimpleNamespace(name_ar="ريال مدريد", name_en="Real Madrid"),
        away_team=SimpleNamespace(name_ar="برشلونة", name_en="Barcelona"),
    )
    assert score_match_trend(demo, today) == -9999

    saudi_match = SimpleNamespace(
        id="401999111",
        kickoff_time=kickoff,
        status="SCHEDULED",
        league=SimpleNamespace(name_ar="دوري روشن السعودي", name_en="Saudi Pro League"),
        home_team=SimpleNamespace(name_ar="الهلال", name_en="Al-Hilal"),
        away_team=SimpleNamespace(name_ar="النصر", name_en="Al-Nassr"),
    )
    epl_mid = SimpleNamespace(
        id="401999222",
        kickoff_time=kickoff,
        status="SCHEDULED",
        league=SimpleNamespace(name_ar="الدوري الإنجليزي", name_en="Premier League"),
        home_team=SimpleNamespace(name_ar="كوفنتري سيتي", name_en="Coventry"),
        away_team=SimpleNamespace(name_ar="إيبسويتش تاون", name_en="Ipswich"),
    )
    assert score_match_trend(saudi_match, today) > score_match_trend(epl_mid, today)


def test_parsers_handle_empty_none_and_malformed_payloads():
    from src.live_score.domain.lineup_fetcher import (
        parse_espn_summary_lineups,
        parse_fotmob_match_lineups,
    )

    bad_espn_payloads = [
        None,
        {},
        {"rosters": None},
        {"rosters": [None, None]},
        {"rosters": [{"homeAway": "home", "roster": [None, "bad", {}]}, {"homeAway": "away", "roster": []}]},
    ]
    for payload in bad_espn_payloads:
        res = parse_espn_summary_lineups(payload)
        assert res["confirmed"] is False
        assert res["source"] == "espn"

    bad_fotmob_payloads = [
        None,
        {},
        {"content": None},
        {"content": {"lineup": None}},
        {"lineup": {"homeTeam": None, "awayTeam": "bad"}},
    ]
    for payload in bad_fotmob_payloads:
        res = parse_fotmob_match_lineups(payload)
        assert res["confirmed"] is False
        assert res["source"] == "fotmob"


def test_fetch_match_lineups_blocks_demo_and_handles_non_numeric_ids():
    from src.live_score.domain.lineup_fetcher import fetch_match_lineups

    called = False

    def _fail_if_called(*args, **kwargs):
        nonlocal called
        called = True
        raise AssertionError("HTTP should not be called for demo or non-numeric IDs")

    assert fetch_match_lineups("match_clasico", get_fn=_fail_if_called)["source"] == "blocked_demo"
    assert fetch_match_lineups("demo_123", get_fn=_fail_if_called)["source"] == "blocked_demo"
    assert fetch_match_lineups("", get_fn=_fail_if_called)["source"] == "blocked_demo"
    assert fetch_match_lineups("abc_non_numeric", get_fn=_fail_if_called)["source"] == "unavailable"
    assert called is False


def test_fetch_match_lineups_falls_back_to_fotmob_on_espn_500_and_timeout():
    import requests
    from src.live_score.domain.lineup_fetcher import fetch_match_lineups, hydrate_match_lineups

    def _mk_fm_players(prefix: str, n: int) -> list[dict]:
        return [{"name": f"{prefix} {i}", "shirtNumber": str(i), "positionStringShort": "MF"} for i in range(1, n + 1)]

    fm_payload = {
        "content": {
            "lineup": {
                "homeTeam": {"formation": "4-3-3", "starters": _mk_fm_players("H", 11), "subs": _mk_fm_players("HS", 2)},
                "awayTeam": {"formation": "4-2-3-1", "starters": _mk_fm_players("A", 11), "subs": _mk_fm_players("AS", 2)},
            }
        }
    }

    # Case A: ESPN returns HTTP 500 -> FotMob fallback succeeds
    calls_500: list[str] = []

    def _espn_500_then_fotmob(url: str, **kwargs):
        calls_500.append(url)
        if "espn.com" in url:
            return SimpleNamespace(status_code=500, json=lambda: {"error": "server error"})
        return SimpleNamespace(status_code=200, json=lambda: fm_payload)

    res_500 = fetch_match_lineups(
        "401999111",
        competition="دوري روشن السعودي",
        fotmob_match_id="999888",
        get_fn=_espn_500_then_fotmob,
    )
    assert res_500["confirmed"] is True
    assert res_500["source"] == "fotmob"
    assert any("ksa.1" in u for u in calls_500)
    assert any("fotmob.com" in u for u in calls_500)

    # Case B: ESPN raises Timeout -> FotMob fallback succeeds
    def _espn_timeout_then_fotmob(url: str, **kwargs):
        if "espn.com" in url:
            raise requests.Timeout("ESPN timeout")
        return SimpleNamespace(status_code=200, json=lambda: fm_payload)

    hydrated = hydrate_match_lineups(
        {"id": "401999111", "competition": "دوري روشن السعودي", "fotmob_match_id": "999888"},
        get_fn=_espn_timeout_then_fotmob,
    )
    assert hydrated["lineups_confirmed"] is True
    assert hydrated["lineups_source"] == "fotmob"
    assert len(hydrated["home_lineup"]) == 11
    assert len(hydrated["away_lineup"]) == 11


def test_fetch_match_lineups_rejects_partial_10_starter_rosters_across_both_providers():
    from src.live_score.domain.lineup_fetcher import fetch_match_lineups

    def _partial_getter(url: str, **kwargs):
        if "espn.com" in url:
            mk = lambda p, n: [{"starter": True, "formationPlace": i + 1, "athlete": {"displayName": f"{p} {i}"}} for i in range(n)]
            return SimpleNamespace(
                status_code=200,
                json=lambda: {
                    "rosters": [
                        {"homeAway": "home", "formation": "4-3-3", "roster": mk("H", 11)},
                        {"homeAway": "away", "formation": "4-3-3", "roster": mk("A", 10)},
                    ]
                },
            )
        mk_fm = lambda p, n: [{"name": f"{p} {i}", "shirtNumber": str(i)} for i in range(1, n + 1)]
        return SimpleNamespace(
            status_code=200,
            json=lambda: {
                "content": {
                    "lineup": {
                        "homeTeam": {"formation": "4-3-3", "starters": mk_fm("H", 10)},
                        "awayTeam": {"formation": "4-3-3", "starters": mk_fm("A", 11)},
                    }
                }
            },
        )

    res = fetch_match_lineups("401999111", fotmob_match_id="999888", get_fn=_partial_getter)
    assert res["confirmed"] is False
    assert res["source"] == "unavailable"


def test_hydrate_match_lineups_blocks_mismatched_team_ids_and_fixes_swapped_sides():
    from src.live_score.domain.lineup_fetcher import hydrate_match_lineups

    def _mk_roster(prefix: str) -> list[dict]:
        return [
            {
                "starter": True,
                "formationPlace": i + 1,
                "position": {"abbreviation": "MF"},
                "athlete": {"displayName": f"{prefix} {i + 1}", "jersey": str(i + 1)},
            }
            for i in range(11)
        ]

    class FakeResp:
        status_code = 200

        def __init__(self, data):
            self._data = data

        def json(self):
            return self._data

    payload = {
        "rosters": [
            {"homeAway": "home", "team": {"id": "393", "displayName": "Nottingham Forest"}, "formation": "3-4-2-1", "roster": _mk_roster("Forest")},
            {"homeAway": "away", "team": {"id": "363", "displayName": "Chelsea"}, "formation": "4-2-3-1", "roster": _mk_roster("Chelsea")},
        ]
    }

    # Case 1: Mismatched match teams (Barcelona 83 vs Atletico 1068) -> MUST block!
    wrong_match = {"id": "401879225", "home_team_id": "83", "away_team_id": "1068", "competition": "الدوري الإنجليزي"}
    res_wrong = hydrate_match_lineups(wrong_match, get_fn=lambda *a, **k: FakeResp(payload))
    assert res_wrong["lineups_confirmed"] is False
    assert res_wrong["lineups_source"] == "team_mismatch_blocked"

    # Case 2: Swapped home/away IDs -> auto-aligns rosters to the right team!
    swapped_match = {"id": "401879225", "home_team_id": "363", "away_team_id": "393", "competition": "الدوري الإنجليزي"}
    res_swap = hydrate_match_lineups(swapped_match, get_fn=lambda *a, **k: FakeResp(payload))
    assert res_swap["lineups_confirmed"] is True
    assert res_swap["home_lineup"][0]["name"].startswith("Chelsea")
    assert res_swap["away_lineup"][0]["name"].startswith("Forest")
