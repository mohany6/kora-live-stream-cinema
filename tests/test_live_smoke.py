# -*- coding: utf-8 -*-
"""8-Point Live Smoke Tests (skipped unless RUN_LIVE_TESTS=1)."""

from __future__ import annotations

import os
import pytest

from scripts.verify_live_workflows import (
    verify_point_1_live_rss,
    verify_point_2_live_matchday_hub,
    verify_point_3_live_standings_and_png,
    verify_point_4_live_blogger_feed_and_seo_machine,
    verify_point_5_live_fb_seo_and_news_png,
    verify_point_6_live_linkinator,
    verify_point_7_live_librecrawl_audit,
    verify_point_8_live_cli_dry_runs,
)

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(os.environ.get("RUN_LIVE_TESTS") != "1", reason="Set RUN_LIVE_TESTS=1 to run live network/browser checks."),
]


def test_live_point_1_rss_feeds() -> None:
    res = verify_point_1_live_rss()
    assert res["passed"] is True


def test_live_point_2_matchday_hub() -> None:
    res = verify_point_2_live_matchday_hub()
    assert res["passed"] is True


def test_live_point_3_standings_and_4_5_png() -> None:
    res = verify_point_3_live_standings_and_png()
    assert res["passed"] is True


def test_live_point_4_blogger_feed_and_seo_machine() -> None:
    res = verify_point_4_live_blogger_feed_and_seo_machine()
    assert res["passed"] is True


def test_live_point_5_fb_seo_and_news_4_5_png() -> None:
    res = verify_point_5_live_fb_seo_and_news_png()
    assert res["passed"] is True


def test_live_point_6_linkinator_scan() -> None:
    res = verify_point_6_live_linkinator()
    assert res["passed"] is True


def test_live_point_7_librecrawl_audit_and_noindex_guard() -> None:
    res = verify_point_7_live_librecrawl_audit()
    assert res["passed"] is True


def test_live_point_8_cli_dry_runs() -> None:
    res = verify_point_8_live_cli_dry_runs()
    assert res["passed"] is True
