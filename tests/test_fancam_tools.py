"""Tests for Fan-Cam discovery radar and transformative Modaraj 360 Reel wrapper."""

from __future__ import annotations

import pytest

from scripts.fancam_radar import (
    build_match_discovery_links,
    build_permission_templates,
    format_radar_markdown,
    search_youtube_creative_commons,
)
from scripts.wrap_fancam_reel import build_ffmpeg_wrap_cmd, build_overlay_html


def test_build_match_discovery_links_and_templates():
    links = build_match_discovery_links(
        "Arsenal",
        "Real Madrid",
        home_ar="أرسنال",
        away_ar="ريال مدريد",
        stadium="Emirates Stadium",
    )
    assert "x.com/search" in links["x_native_video_en"]
    assert "filter%3Anative_video" in links["x_native_video_en"]
    assert "Emirates" in links["x_native_video_en"]
    assert "youtube.com/results" in links["youtube_cc_short"]
    assert "EgIwAQ" in links["youtube_cc_short"]
    assert "tiktok.com/search/video" in links["tiktok_stands"]

    templates = build_permission_templates("أرسنال", "ريال مدريد", "Arsenal", "Real Madrid")
    assert "مدرج 360" in templates["ar"]
    assert "@credit" in templates["ar"]
    assert "Modaraj 360" in templates["en"]
    assert "@credit" in templates["en"]


def test_search_youtube_creative_commons_passes_required_filters():
    captured_urls: list[str] = []

    def fake_fetcher(url: str, timeout: float) -> dict:
        captured_urls.append(url)
        return {
            "items": [
                {
                    "id": {"videoId": "ccVid123"},
                    "snippet": {
                        "title": "Arsenal 2-1 Real Madrid goal from the stands",
                        "channelTitle": "GoonerCam",
                        "publishedAt": "2026-12-09T21:40:00Z",
                    },
                }
            ]
        }

    hits = search_youtube_creative_commons(
        "Arsenal Real Madrid stands",
        "FAKE_KEY",
        fetcher=fake_fetcher,
    )
    assert len(captured_urls) == 1
    assert "type=video" in captured_urls[0]
    assert "videoLicense=creativeCommon" in captured_urls[0]
    assert "videoDuration=short" in captured_urls[0]
    assert len(hits) == 1
    assert hits[0]["video_id"] == "ccVid123"
    assert hits[0]["license"] == "CC-BY"
    assert hits[0]["watch_url"] == "https://www.youtube.com/watch?v=ccVid123"


def test_format_radar_markdown_includes_fixtures_and_cc_hits():
    md = format_radar_markdown(
        [{"id": "m1", "home_en": "Arsenal", "away_en": "Real Madrid", "home_ar": "أرسنال", "away_ar": "ريال مدريد"}],
        cc_results_by_match={
            "m1": [
                {
                    "title": "Goal POV",
                    "watch_url": "https://www.youtube.com/watch?v=ccVid123",
                    "channel_title": "FanCam",
                    "license": "CC-BY",
                }
            ]
        },
    )
    assert "أرسنال × ريال مدريد" in md
    assert "https://www.youtube.com/watch?v=ccVid123" in md


def test_wrap_fancam_reel_requires_credit_and_builds_ffmpeg_pipeline():
    with pytest.raises(ValueError, match="credit"):
        build_overlay_html(title="هدف", match_label="أرسنال × ريال مدريد", credit="   ")

    html_doc = build_overlay_html(
        title="هدف رافينيا من المدرجات",
        match_label="برشلونة 2 - 1 مانشستر سيتي",
        credit="@CampNouFan",
        license_type="cc-by",
    )
    assert "مدرج 360" in html_doc
    assert "@CampNouFan" in html_doc
    assert "Creative Commons" in html_doc
    assert "<svg" in html_doc

    cmd_no_vo = build_ffmpeg_wrap_cmd("ffmpeg", "in.mp4", "hud.png", "out.mp4")
    joined_no_vo = " ".join(cmd_no_vo)
    assert "overlay=0:0" in joined_no_vo
    assert "libx264" in joined_no_vo
    assert "yuv420p" in joined_no_vo
    assert "amix" not in joined_no_vo

    cmd_vo = build_ffmpeg_wrap_cmd("ffmpeg", "in.mp4", "hud.png", "out.mp4", voiceover_audio="vo.mp3")
    joined_vo = " ".join(cmd_vo)
    assert "amix=inputs=2" in joined_vo
