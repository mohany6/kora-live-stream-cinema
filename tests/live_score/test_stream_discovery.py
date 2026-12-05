"""Unit tests for live stream player auto-discovery and major-league gating."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from live_score.domain.models import League, Match, MatchStatus, Team
from live_score.domain.resolver import is_major_stream_match
from live_score.domain.stream_discovery import discover_clean_channel_servers


class _FakeResp:
    def __init__(self, status_code: int, text: str = "", headers: dict[str, str] | None = None) -> None:
        self.status_code = status_code
        self.text = text
        self.headers = headers or {}


class _FakeSession:
    def __init__(self, routes: dict[str, _FakeResp]) -> None:
        self.routes = routes
        self.calls: list[str] = []

    def get(self, url: str, headers: dict[str, str] | None = None, timeout: float = 4.0) -> _FakeResp:
        self.calls.append(url)
        return self.routes.get(url, _FakeResp(404))


def test_discover_clean_channel_servers_unwraps_blogger_video_and_alba() -> None:
    session = _FakeSession(
        {
            "https://27.pinkshooters.com/bein-sports-hd-4/": _FakeResp(
                200,
                '<div class="player"><iframe src="https://26.shootinggames1.com/albaplayer/bein-sports-hd-4/"></iframe></div>',
            ),
            "https://26.shootinggames1.com/albaplayer/bein-sports-hd-4/": _FakeResp(
                200,
                '<html><body><iframe src="https://006blogssimo.blogspot.com/p/live4.html"></iframe></body></html>',
            ),
            "https://006blogssimo.blogspot.com/p/live4.html": _FakeResp(
                200,
                '<html><body><video id="video" src="https://cdn.example/live4/index.m3u8"></video></body></html>',
            ),
            "https://25.shootinggames1.com/albaplayer/bein-sports-hd-4/": _FakeResp(403, ""),
        }
    )

    servers = discover_clean_channel_servers("beIN SPORTS 4 HD", session=session)
    assert len(servers) == 2
    assert servers[0].url == "https://006blogssimo.blogspot.com/p/live4.html"
    assert servers[0].server_name.startswith("سيرفر 1")
    assert servers[1].url == "https://26.shootinggames1.com/albaplayer/bein-sports-hd-4/"


def test_discover_clean_channel_servers_skips_xfo_blocked_and_wp_header_pages() -> None:
    session = _FakeSession(
        {
            "https://27.pinkshooters.com/bein-sports-hd-1/": _FakeResp(200, "<html></html>"),
            "https://26.shootinggames1.com/albaplayer/bein-sports-hd-1/": _FakeResp(
                200,
                '<html><body><video></video><iframe src="https://006blogssimo.blogspot.com/p/live1.html"></iframe></body></html>',
                headers={"X-Frame-Options": "SAMEORIGIN"},
            ),
            "https://25.shootinggames1.com/albaplayer/bein-sports-hd-1/": _FakeResp(
                200,
                '<html><body><iframe src="https://bad.blogspot.com/p/live1.html"></iframe><video></video></body></html>',
            ),
            "https://bad.blogspot.com/p/live1.html": _FakeResp(
                200,
                "<html><body>Koora Live wp-content <video></video></body></html>",
            ),
        }
    )

    servers = discover_clean_channel_servers("beIN SPORTS HD 1", session=session)
    assert len(servers) == 1
    assert servers[0].url == "https://25.shootinggames1.com/albaplayer/bein-sports-hd-1/"


def test_is_major_stream_match_filters_big_leagues_and_flagship_clubs() -> None:
    now = datetime(2026, 12, 5, 13, 0, tzinfo=timezone.utc)
    epl = Match(
        id="epl1",
        home_team=Team(name_ar="تشيلسي", name_en="Chelsea"),
        away_team=Team(name_ar="ليفربول", name_en="Liverpool"),
        league=League(id="eng.1", name_ar="الدوري الإنجليزي الممتاز", name_en="Premier League"),
        status=MatchStatus.SCHEDULED,
        kickoff_time=now,
    )
    minor = Match(
        id="min1",
        home_team=Team(name_ar="قونية سبور", name_en="Konyaspor"),
        away_team=Team(name_ar="غازي عنتاب", name_en="Gaziantep FK"),
        league=League(id="tur.1", name_ar="سوبر ليغ التركي", name_en="Turkish Super Lig"),
        status=MatchStatus.IN_PLAY,
        kickoff_time=now,
    )
    caf_flagship = Match(
        id="caf1",
        home_team=Team(name_ar="أورلاندو", name_en="Orlando Pirates"),
        away_team=Team(name_ar="نهضة بركان", name_en="RSB Berkane"),
        league=League(id="caf.champions", name_ar="دوري أبطال أفريقيا", name_en="CAF Champions League"),
        status=MatchStatus.SCHEDULED,
        kickoff_time=now,
    )

    assert is_major_stream_match(epl) is True
    assert is_major_stream_match(minor) is False
    assert is_major_stream_match(caf_flagship) is True
