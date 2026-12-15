# -*- coding: utf-8 -*-
"""TDD tests for Evergreen League Standings Tables (`standings_publisher.py`, `auto_standings_publisher.py`, `facebook_poster.py`)."""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from live_score.domain.facebook_poster import build_standings_poster_html
from live_score.domain.standings_publisher import (
    PRIORITY_LEAGUES,
    compute_standings_hash,
    generate_standings_article,
)
from scripts.auto_standings_publisher import run_standings_publisher


def _sample_rows() -> list[dict[str, Any]]:
    return [
        {"position": 1, "team_name_ar": "ليفربول", "played": 15, "won": 11, "drawn": 3, "lost": 1, "goals_for": 32, "goals_against": 12, "points": 36},
        {"position": 2, "team_name_ar": "أرسنال", "played": 15, "won": 10, "drawn": 3, "lost": 2, "goals_for": 29, "goals_against": 14, "points": 33},
        {"position": 3, "team_name_ar": "تشيلسي", "played": 15, "won": 9, "drawn": 4, "lost": 2, "goals_for": 30, "goals_against": 16, "points": 31},
        {"position": 4, "team_name_ar": "مانشستر سيتي", "played": 15, "won": 9, "drawn": 2, "lost": 4, "goals_for": 28, "goals_against": 19, "points": 29},
    ]


def test_priority_leagues_contains_ten_verified_leagues() -> None:
    slugs = [slug for slug, _ in PRIORITY_LEAGUES]
    assert slugs == [
        "eng.1",
        "esp.1",
        "uefa.champions",
        "ksa.1",
        "ita.1",
        "ger.1",
        "fra.1",
        "tur.1",
        "caf.champions",
        "afc.champions",
    ]


def test_generate_standings_article_has_rtl_table_zone_legend_and_jsonld() -> None:
    art = generate_standings_article(
        league_slug="eng.1",
        league_ar="الدوري الإنجليزي الممتاز",
        rows=_sample_rows(),
        season=2026,
    )
    assert art["slug"] == "premier-league-standings-table-live"
    assert "<table" in art["content"]
    assert "ليفربول" in art["content"]
    assert "أرسنال" in art["content"]
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', art["content"], re.DOTALL)
    assert m is not None
    ld = json.loads(m.group(1))
    types = {node["@type"] for node in ld["@graph"]}
    assert {"NewsArticle", "WebPage", "BreadcrumbList"} <= types
    assert "<details" in art["content"]


def test_build_standings_poster_html_has_4_5_dimensions_and_rows() -> None:
    html_out = build_standings_poster_html(
        league_ar="الدوري الإنجليزي الممتاز",
        rows=_sample_rows(),
    )
    assert "1080px" in html_out
    assert "1350px" in html_out
    assert "ليفربول" in html_out
    assert "36" in html_out


def test_compute_standings_hash_detects_points_change() -> None:
    r1 = _sample_rows()
    h1 = compute_standings_hash(r1)
    r2 = _sample_rows()
    r2[0]["points"] = 39
    assert h1 != compute_standings_hash(r2)


def test_run_standings_publisher_patches_in_place_and_enforces_12h_fb_cooldown(tmp_path: Path) -> None:
    blogger_calls: list[dict[str, Any]] = []
    fb_calls: list[dict[str, Any]] = []

    def _fake_fetch_standings(slug: str, season: int) -> list[dict[str, Any]]:
        return _sample_rows() if slug == "eng.1" else []

    def _fake_blogger_pub(title: str, html_content: str, **kwargs: Any) -> bool:
        out_meta = kwargs.get("out_meta")
        if isinstance(out_meta, dict):
            out_meta["post_id"] = kwargs.get("existing_post_id") or "std-eng-1"
            out_meta["url"] = "https://modaraj360.blogspot.com/2026/12/epl-standings.html"
        blogger_calls.append({"existing_post_id": kwargs.get("existing_post_id"), "slug": kwargs.get("slug")})
        return True

    def _fake_render_png(html_str: str, out_path: Path) -> Path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(b"\x89PNG\r\n\x1a\n")
        return out_path

    def _fake_fb_pub(*, page_id: str, access_token: str, image_path: Path, caption: str, first_comment: str, **kwargs: Any) -> dict[str, Any]:
        fb_calls.append({"caption": caption, "first_comment": first_comment, "page_id": page_id})
        return {"post_id": "fb_std_1", "comment_id": "c_std_1"}

    cache_path = tmp_path / "published_standings.json"
    fb_cache_path = tmp_path / "published_facebook.json"
    env = {"BLOGGER_BLOG_ID": "1", "BLOGGER_ACCESS_TOKEN": "t", "FB_PAGE_ID": "p", "FB_PAGE_ACCESS_TOKEN": "ft"}
    t0 = datetime(2026, 12, 9, 10, 0, tzinfo=timezone.utc)

    # First run -> creates Blogger post + posts FB poster
    r1 = run_standings_publisher(
        leagues=[("eng.1", "الدوري الإنجليزي الممتاز")],
        cache_path=cache_path,
        fb_cache_path=fb_cache_path,
        assets_dir=tmp_path / "assets",
        env_vars=env,
        fetch_standings_fn=_fake_fetch_standings,
        blogger_publish_fn=_fake_blogger_pub,
        render_png_fn=_fake_render_png,
        fb_publish_fn=_fake_fb_pub,
        now=t0,
    )
    assert r1["updated_count"] == 1
    assert len(blogger_calls) == 1
    assert blogger_calls[0]["existing_post_id"] is None
    assert len(fb_calls) == 1
    assert "https://" not in fb_calls[0]["caption"]
    assert "utm_source=facebook" in fb_calls[0]["first_comment"]

    # Second run with same table -> skips both Blogger and FB
    r2 = run_standings_publisher(
        leagues=[("eng.1", "الدوري الإنجليزي الممتاز")],
        cache_path=cache_path,
        fb_cache_path=fb_cache_path,
        assets_dir=tmp_path / "assets",
        env_vars=env,
        fetch_standings_fn=_fake_fetch_standings,
        blogger_publish_fn=_fake_blogger_pub,
        render_png_fn=_fake_render_png,
        fb_publish_fn=_fake_fb_pub,
        now=t0 + timedelta(hours=2),
    )
    assert r2["updated_count"] == 0
    assert len(blogger_calls) == 1

    # Third run 2h later with changed points -> PATCHes Blogger in-place, but skips FB (12h cooldown)
    def _fake_fetch_updated(slug: str, season: int) -> list[dict[str, Any]]:
        rows = _sample_rows()
        rows[0]["points"] = 39
        return rows if slug == "eng.1" else []

    r3 = run_standings_publisher(
        leagues=[("eng.1", "الدوري الإنجليزي الممتاز")],
        cache_path=cache_path,
        fb_cache_path=fb_cache_path,
        assets_dir=tmp_path / "assets",
        env_vars=env,
        fetch_standings_fn=_fake_fetch_updated,
        blogger_publish_fn=_fake_blogger_pub,
        render_png_fn=_fake_render_png,
        fb_publish_fn=_fake_fb_pub,
        now=t0 + timedelta(hours=2),
    )
    assert r3["updated_count"] == 1
    assert blogger_calls[1]["existing_post_id"] == "std-eng-1"
    assert len(fb_calls) == 1


def test_default_espn_standings_fallback_retries_previous_season(monkeypatch: Any, tmp_path: Path) -> None:
    seen_seasons: list[int] = []

    class _FakeEspn:
        def fetch_standings(self, slug: str, season: int) -> list[dict[str, Any]]:
            seen_seasons.append(season)
            return _sample_rows() if season == 2025 else []

    monkeypatch.setattr("scripts.auto_standings_publisher.EspnSoccerClient", _FakeEspn)
    res = run_standings_publisher(
        leagues=[("eng.1", "الدوري الإنجليزي الممتاز")],
        season=2026,
        cache_path=tmp_path / "std.json",
        dry_run=True,
        now=datetime(2026, 12, 9, 10, 0, tzinfo=timezone.utc),
    )
    assert res["ok"] is True
    assert seen_seasons == [2026, 2025]
    assert res["leagues"][0]["rows"] == 4


def test_standings_catchup_posts_to_facebook_when_blogger_unchanged_and_caps_at_2(tmp_path: Path) -> None:
    fb_calls: list[dict[str, Any]] = []
    cache_path = tmp_path / "published_standings.json"
    fb_cache_path = tmp_path / "published_facebook.json"

    from live_score.domain.standings_publisher import compute_standings_hash

    h = compute_standings_hash(_sample_rows())
    cache_path.write_text(
        json.dumps(
            {
                "leagues": {
                    "eng.1": {"post_id": "p1", "url": "https://modaraj360.blogspot.com/eng1.html", "standings_hash": h},
                    "esp.1": {"post_id": "p2", "url": "https://modaraj360.blogspot.com/esp1.html", "standings_hash": h},
                    "ita.1": {"post_id": "p3", "url": "https://modaraj360.blogspot.com/ita1.html", "standings_hash": h},
                }
            }
        ),
        encoding="utf-8",
    )

    def _fake_fb_pub(*, page_id: str, access_token: str, image_path: Path, caption: str, first_comment: str, **kwargs: Any) -> dict[str, Any]:
        fb_calls.append({"caption": caption, "first_comment": first_comment})
        return {"post_id": f"fb_{len(fb_calls)}", "comment_id": "c1"}

    def _fake_render_png(html_str: str, out_path: Path) -> Path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(b"\x89PNG\r\n\x1a\n")
        return out_path

    res = run_standings_publisher(
        leagues=[("eng.1", "الدوري الإنجليزي الممتاز"), ("esp.1", "الدوري الإسباني"), ("ita.1", "الدوري الإيطالي")],
        cache_path=cache_path,
        fb_cache_path=fb_cache_path,
        assets_dir=tmp_path / "assets",
        env_vars={"BLOGGER_BLOG_ID": "1", "BLOGGER_ACCESS_TOKEN": "t", "FB_PAGE_ID": "p", "FB_PAGE_ACCESS_TOKEN": "ft"},
        fetch_standings_fn=lambda slug, s: _sample_rows(),
        blogger_publish_fn=lambda *a, **kw: True,
        render_png_fn=_fake_render_png,
        fb_publish_fn=_fake_fb_pub,
        now=datetime(2026, 12, 9, 15, 0, tzinfo=timezone.utc),
    )
    assert res["ok"] is True
    assert len(fb_calls) == 2
    saved_fb = json.loads(fb_cache_path.read_text(encoding="utf-8"))
    assert saved_fb["posts"]["standings:eng.1"]["post_id"] == "fb_1"
