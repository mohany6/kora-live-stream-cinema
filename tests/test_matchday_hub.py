# -*- coding: utf-8 -*-
"""TDD tests for Daily Matchday News & Schedule Hub (`matchday_hub_generator.py` & `auto_matchday_hub.py`)."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from live_score.domain.matchday_hub_generator import compute_hub_hash, generate_matchday_hub
from scripts.auto_matchday_hub import run_matchday_hub_publisher


def _sample_matches() -> list[dict[str, Any]]:
    return [
        {
            "id": "401915367",
            "home_team": "أرسنال",
            "away_team": "ريال مدريد",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/359.png",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/86.png",
            "competition": "دوري أبطال أوروبا",
            "kickoff_time": "2026-12-09T20:00:00Z",
            "status": "SCHEDULED",
            "home_score": 0,
            "away_score": 0,
            "channel": "beIN SPORTS HD 1",
            "venue": "ملعب الإمارات",
        },
        {
            "id": "401915368",
            "home_team": "ليفربول",
            "away_team": "بورتو",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/364.png",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/437.png",
            "competition": "دوري أبطال أوروبا",
            "kickoff_time": "2026-12-09T20:00:00Z",
            "status": "FINISHED",
            "home_score": 3,
            "away_score": 1,
            "channel": "beIN SPORTS HD 3",
            "venue": "أنفيلد",
        },
    ]


def test_generate_matchday_hub_emits_graph_jsonld_cards_and_table() -> None:
    hub = generate_matchday_hub(
        _sample_matches(),
        date_str="2026-12-09",
        inventory=[
            {
                "title": "جدول ترتيب دوري أبطال أوروبا",
                "url": "https://modaraj360.blogspot.com/2026/12/ucl-table.html",
                "kind": "standings",
                "keywords": ["دوري أبطال أوروبا"],
            }
        ],
    )
    assert hub["slug"] == "2026-12-09-todays-matches-schedule-news"
    assert "أرسنال" in hub["title"]
    assert "m360-article" in hub["content"]
    assert "<table" in hub["content"]
    assert "https://modaraj360.blogspot.com/2026/12/ucl-table.html" in hub["content"]

    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', hub["content"], re.DOTALL)
    assert m is not None
    ld = json.loads(m.group(1))
    types = {node["@type"] for node in ld["@graph"]}
    assert {"NewsArticle", "ItemList", "BreadcrumbList"} <= types


def test_compute_hub_hash_changes_when_score_changes() -> None:
    m1 = _sample_matches()
    h1 = compute_hub_hash(m1)
    m2 = _sample_matches()
    m2[0]["home_score"] = 2
    m2[0]["status"] = "IN_PLAY"
    h2 = compute_hub_hash(m2)
    assert h1 != h2


def test_run_matchday_hub_publisher_updates_in_place_and_never_uses_email(tmp_path: Path) -> None:
    calls: list[dict[str, Any]] = []

    def _fake_blogger_pub(title: str, html_content: str, **kwargs: Any) -> bool:
        out_meta = kwargs.get("out_meta")
        if isinstance(out_meta, dict):
            out_meta["post_id"] = kwargs.get("existing_post_id") or "hub-501"
            out_meta["url"] = "https://modaraj360.blogspot.com/2026/12/hub.html"
        calls.append({"title": title, "existing_post_id": kwargs.get("existing_post_id"), "slug": kwargs.get("slug")})
        return True

    hubs_cache = tmp_path / "published_hubs.json"
    matches = _sample_matches()
    now = datetime(2026, 12, 9, 14, 0, tzinfo=timezone.utc)

    # First run -> creates new hub
    r1 = run_matchday_hub_publisher(
        matches=matches,
        cache_path=hubs_cache,
        env_vars={"BLOGGER_BLOG_ID": "1", "BLOGGER_ACCESS_TOKEN": "t"},
        blogger_publish_fn=_fake_blogger_pub,
        now=now,
    )
    assert r1["ok"] is True
    assert r1["action"] == "created"
    assert calls[0]["existing_post_id"] is None

    # Second run with identical matches -> skips API write
    r2 = run_matchday_hub_publisher(
        matches=matches,
        cache_path=hubs_cache,
        env_vars={"BLOGGER_BLOG_ID": "1", "BLOGGER_ACCESS_TOKEN": "t"},
        blogger_publish_fn=_fake_blogger_pub,
        now=now,
    )
    assert r2["action"] == "unchanged_skipped"
    assert len(calls) == 1

    # Third run with updated score -> PATCHes existing_post_id in-place
    matches[0]["status"] = "FINISHED"
    matches[0]["home_score"] = 2
    r3 = run_matchday_hub_publisher(
        matches=matches,
        cache_path=hubs_cache,
        env_vars={"BLOGGER_BLOG_ID": "1", "BLOGGER_ACCESS_TOKEN": "t"},
        blogger_publish_fn=_fake_blogger_pub,
        now=now,
    )
    assert r3["action"] == "updated_in_place"
    assert calls[1]["existing_post_id"] == "hub-501"


def test_run_matchday_hub_publisher_soft_fails_when_oauth_missing(tmp_path: Path) -> None:
    res = run_matchday_hub_publisher(
        matches=_sample_matches(),
        cache_path=tmp_path / "published_hubs.json",
        env_vars={"SMTP_USER": "a@b.com", "SMTP_PASSWORD": "x", "BLOGGER_PUBLISH_EMAIL": "p@blogger.com"},
        soft_fail=True,
        now=datetime(2026, 12, 9, 14, 0, tzinfo=timezone.utc),
    )
    # Email fallback must remain hard-disabled so duplicate daily hubs are never created
    assert res["ok"] is True
    assert res["action"] == "skipped_no_blogger_oauth"
