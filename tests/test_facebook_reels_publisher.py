# -*- coding: utf-8 -*-
"""Tests for automated Facebook Reels script, Edge-TTS hook, 3-step Graph API upload, and 30m schedule."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.live_score.domain.facebook_caption import DEFAULT_BLOGGER_URL
from src.live_score.domain.facebook_reel_script import build_reel_script

SAMPLE_MATCHES = [
    {
        "id": "401879225",
        "home_team": "نوتنغهام فورست",
        "away_team": "تشيلسي",
        "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/393.png",
        "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/363.png",
        "competition": "الدوري الإنجليزي الممتاز",
        "kickoff_time": "2026-11-27T20:00:00+00:00",
        "channel": "beIN SPORTS Xtra 1",
        "status": "SCHEDULED",
        "home_score": 0,
        "away_score": 0,
    },
    {
        "id": "401900873",
        "home_team": "الاتحاد",
        "away_team": "نيوم",
        "home_logo": "",
        "away_logo": "",
        "competition": "دوري روشن السعودي",
        "kickoff_time": "2026-11-27T17:30:00+00:00",
        "channel": "SSC 1",
        "status": "FINISHED",
        "home_score": 3,
        "away_score": 1,
    },
]


def test_build_reel_script_has_hook_no_urls_in_description_and_match_hashtags():
    pre = build_reel_script(SAMPLE_MATCHES[0], stage="pre_match")
    detailed_post = dict(
        SAMPLE_MATCHES[1],
        venue="ملعب الجوهرة المشعة",
        events=[{"type": "goal", "player": "كريم بنزيما", "minute": "24'", "team_side": "home"}],
        stats=[{"label_ar": "الاستحواذ", "home": "58%", "away": "42%"}],
    )
    post = build_reel_script(detailed_post, stage="post_match")

    assert "http://" not in pre["description"] and "https://" not in pre["description"]
    assert "http://" not in post["description"] and "https://" not in post["description"]
    assert "http://" not in pre["first_comment"] and "https://" not in pre["first_comment"]
    assert "http://" not in post["first_comment"] and "https://" not in post["first_comment"]
    assert "#نوتنغهام_فورست_تشيلسي" in pre["description"]
    assert "#الاتحاد_نيوم" in post["description"]
    assert "كورة لايف" in pre["voiceover_text"]
    assert "3" in post["info_primary"] and "1" in post["info_primary"]
    assert post["goal_events"] == [{"player": "كريم بنزيما", "minute": "24'", "side": "home"}]
    assert post["stat_bars"] == [{"label": "الاستحواذ", "home": "58%", "away": "42%"}]
    assert "كريم بنزيما" in post["description"]


def test_publish_reel_with_first_comment_executes_3_step_upload_and_comment(tmp_path: Path):
    from scripts.auto_facebook_reels_publisher import publish_reel_with_first_comment

    mp4 = tmp_path / "sample.mp4"
    mp4.write_bytes(b"FAKE_MP4_BYTES")

    start_resp = MagicMock(status_code=200)
    start_resp.json.return_value = {"video_id": "vid_123", "upload_url": "https://rupload.facebook.com/video-upload/vid_123"}
    up_resp = MagicMock(status_code=200)
    fin_resp = MagicMock(status_code=200)
    fin_resp.json.return_value = {"success": True, "post_id": "999_456"}
    comment_resp = MagicMock(status_code=200)
    comment_resp.json.return_value = {"id": "456_789"}

    with patch("scripts.auto_facebook_reels_publisher.requests.post", side_effect=[start_resp, up_resp, fin_resp, comment_resp]) as m_post:
        res = publish_reel_with_first_comment(
            page_id="999",
            access_token="tok",
            video_path=mp4,
            description="🔥 قمة اليوم #تشيلسي",
            first_comment="https://kora-live-to.blogspot.com/test",
        )

    assert res == {"video_id": "vid_123", "post_id": "999_456", "comment_id": "456_789"}
    assert m_post.call_count == 4

    with pytest.raises(ValueError, match="must not contain URLs"):
        publish_reel_with_first_comment(
            page_id="999",
            access_token="tok",
            video_path=mp4,
            description="Watch at https://evil.example.com",
            first_comment="ok",
        )


def test_auto_reels_publisher_respects_30m_window_and_dedup(tmp_path: Path, monkeypatch):
    from scripts.auto_facebook_reels_publisher import run_facebook_reels_publisher

    monkeypatch.setattr(
        "scripts.auto_facebook_reels_publisher.load_env_vars",
        lambda: {"FB_PAGE_ID": "999", "FB_PAGE_ACCESS_TOKEN": "tok"},
    )
    monkeypatch.setattr("scripts.auto_facebook_reels_publisher.get_top_trending_matches", lambda **kw: SAMPLE_MATCHES)
    monkeypatch.setattr("scripts.auto_facebook_reels_publisher.synthesize_reel_voiceover", lambda text, p, **kw: None)

    rendered: list[str] = []

    def fake_render(script_payload, out_mp4_path, **kw):
        Path(out_mp4_path).write_bytes(b"MP4")
        rendered.append(Path(out_mp4_path).name)
        return Path(out_mp4_path)

    monkeypatch.setattr("scripts.auto_facebook_reels_publisher.render_match_reel_mp4", fake_render)

    published: list[str] = []

    def fake_pub(**kw):
        published.append(Path(kw["video_path"]).name)
        return {"video_id": f"v_{len(published)}", "post_id": f"p_{len(published)}", "comment_id": f"c_{len(published)}"}

    monkeypatch.setattr("scripts.auto_facebook_reels_publisher.publish_reel_with_first_comment", fake_pub)

    cache = tmp_path / "reels_cache.json"
    b_cache = tmp_path / "b_cache.json"
    out_dir = tmp_path / "reels_out"

    # 09:00 UTC: m1 is 11h away (skipped), m2 is FINISHED (posted)
    res_morning = run_facebook_reels_publisher(
        mode="auto",
        out_dir=out_dir,
        reels_cache_path=cache,
        blogger_cache_path=b_cache,
        now=datetime(2026, 11, 27, 9, 0, tzinfo=timezone.utc),
    )
    assert res_morning["posted_count"] == 1
    assert len(published) == 1
    assert "401900873_post_match" in published[0]

    # 19:35 UTC: m1 is 25m before kickoff -> pre_match Reel posted; m2 skipped (already published)
    res_pre = run_facebook_reels_publisher(
        mode="auto",
        out_dir=out_dir,
        reels_cache_path=cache,
        blogger_cache_path=b_cache,
        now=datetime(2026, 11, 27, 19, 35, tzinfo=timezone.utc),
    )
    assert res_pre["posted_count"] == 1
    assert len(published) == 2
    assert "401879225_pre_match" in published[1]


def test_sanitize_tts_text_preserves_scores_and_transliterates_channels():
    from src.live_score.domain.facebook_reel_script import _sanitize_tts_text

    cleaned = _sanitize_tts_text("انتهت المباراة بنتيجة 3 مقابل 1 على قناة beIN SPORTS HD.")
    assert "3" in cleaned
    assert "1" in cleaned
    assert "بي إن سبورتس" in cleaned


def test_group_word_boundaries_to_captions_chunks_rtl_phrases():
    from src.live_score.domain.facebook_reel_script import group_word_boundaries_to_captions

    events = [
        {"text": "من", "offset": 1_000_000, "duration": 2_000_000},
        {"text": "يحسم", "offset": 3_000_000, "duration": 3_000_000},
        {"text": "قمة", "offset": 6_000_000, "duration": 3_000_000},
        {"text": "اليوم", "offset": 9_000_000, "duration": 4_000_000},
        {"text": "بين", "offset": 14_000_000, "duration": 2_000_000},
        {"text": "الفريقين", "offset": 16_000_000, "duration": 4_000_000},
    ]
    chunks = group_word_boundaries_to_captions(events, max_words=4)
    assert len(chunks) == 2
    assert chunks[0]["text"] == "من يحسم قمة اليوم"
    assert chunks[0]["startMs"] == 100
    assert chunks[0]["endMs"] == 1300
    assert len(chunks[0]["words"]) == 4
    assert chunks[1]["text"] == "بين الفريقين"


def test_reel_script_preserves_digits_in_voiceover_and_tags_utm_first_comment():
    detailed_post = dict(
        SAMPLE_MATCHES[1],
        events=[{"type": "goal", "player": "كريم بنزيما", "minute": "24'", "team_side": "home"}],
    )
    post = build_reel_script(
        detailed_post,
        stage="post_match",
        blogger_url="https://kora-live-to.blogspot.com/2026/11/ittihad-neom.html",
        link_free=False,
    )
    assert "3" in post["voiceover_text"] and "1" in post["voiceover_text"]
    assert "utm_source=facebook" in post["first_comment"]
    assert "utm_medium=reel_comment" in post["first_comment"]
    assert "utm_campaign=match_401900873" in post["first_comment"]


def test_resolve_reel_post_id_polls_graph_api_when_finish_response_lacks_post_id():
    from scripts.auto_facebook_reels_publisher import _resolve_reel_post_id

    # Case 1: Post ID already present in finish response
    p1 = _resolve_reel_post_id("vid_100", "page_999", "tok", {"post_id": "page_999_post_100"})
    assert p1 == "page_999_post_100"

    # Case 2: Post ID missing in finish response -> poll GET /{video_id}
    calls = []

    class MockResponse:
        def __init__(self, data, status_code=200):
            self._data = data
            self.status_code = status_code

        def json(self):
            return self._data

    def mock_get(url, params=None, timeout=None):
        calls.append(url)
        if len(calls) == 1:
            return MockResponse({"status": {"video_status": "processing"}})
        return MockResponse({"status": {"video_status": "ready"}, "post_id": "post_777"})

    p2 = _resolve_reel_post_id(
        "vid_200",
        "page_999",
        "tok",
        {"success": True},
        max_attempts=3,
        sleep_fn=lambda _: None,
        get_fn=mock_get,
    )
    assert p2 == "page_999_post_777"
    assert len(calls) == 2


def test_post_first_comment_with_fallback_tries_prefixed_post_id_and_video_id():
    from scripts.auto_facebook_reels_publisher import _post_first_comment_with_fallback

    posted_urls = []

    class MockResponse:
        def __init__(self, data, status_code):
            self._data = data
            self.status_code = status_code

        def json(self):
            return self._data

    def mock_post(url, data=None, timeout=None):
        posted_urls.append(url)
        # First attempt on raw post_id fails with 400
        if "page_999_post_1" in url:
            return MockResponse({"id": "comment_abc_123"}, 200)
        return MockResponse({"error": {"message": "Invalid object ID"}}, 400)

    comment_id = _post_first_comment_with_fallback(
        post_id="post_1",
        page_id="page_999",
        access_token="tok",
        comment_text="🔗 تابع المباراة هنا",
        video_id="vid_1",
        post_fn=mock_post,
    )
    assert comment_id == "comment_abc_123"
    assert len(posted_urls) == 2
    assert posted_urls[0] == "https://graph.facebook.com/v25.0/post_1/comments"
    assert posted_urls[1] == "https://graph.facebook.com/v25.0/page_999_post_1/comments"


def test_backfill_missing_reel_comments_updates_cache(tmp_path: Path):
    from scripts.auto_facebook_reels_publisher import backfill_missing_reel_comments

    cache_file = tmp_path / "reels_cache.json"
    cache_data = {
        "posts": {
            "m1_pre": {
                "video_id": "vid_11",
                "post_id": "post_11",
                "comment_id": "",
                "published_at": "2026-11-28T10:00:00Z",
            },
            "m2_post": {
                "video_id": "vid_22",
                "post_id": "post_22",
                "comment_id": "already_commented",
                "published_at": "2026-11-28T11:00:00Z",
            },
        }
    }
    blogger_cache = {
        "articles": {
            "m1": {"url": "https://kora-live-to.blogspot.com/2026/11/match1.html"}
        }
    }

    posted = []

    def fake_post_comment(**kw):
        posted.append(kw)
        return f"comment_new_{len(posted)}"

    backfilled_count = backfill_missing_reel_comments(
        cache_data,
        page_id="999",
        access_token="tok",
        blogger_cache=blogger_cache,
        post_comment_fn=fake_post_comment,
    )

    assert backfilled_count == 1
    assert cache_data["posts"]["m1_pre"]["comment_id"] == "comment_new_1"
    assert cache_data["posts"]["m2_post"]["comment_id"] == "already_commented"


def test_run_facebook_reels_publisher_soft_fail_isolates_api_errors(tmp_path: Path, monkeypatch):
    from datetime import datetime, timezone
    import pytest
    from scripts.auto_facebook_reels_publisher import run_facebook_reels_publisher

    monkeypatch.setattr(
        "scripts.auto_facebook_reels_publisher.load_env_vars",
        lambda: {"FB_PAGE_ID": "999", "FB_PAGE_ACCESS_TOKEN": "tok_bad"},
    )
    monkeypatch.setattr("scripts.auto_facebook_reels_publisher.get_top_trending_matches", lambda **kw: [SAMPLE_MATCHES[1]])
    monkeypatch.setattr("scripts.auto_facebook_reels_publisher.synthesize_reel_voiceover", lambda text, p, **kw: Path(p).write_bytes(b"MP3") or Path(p))
    monkeypatch.setattr("scripts.auto_facebook_reels_publisher.render_match_reel_mp4", lambda payload, p, **kw: Path(p).write_bytes(b"MP4") or Path(p))
    monkeypatch.setattr("scripts.auto_facebook_reels_publisher.fetch_club_star_player", lambda *a, **kw: {"name": "", "image_url": ""})
    monkeypatch.setattr("scripts.auto_facebook_reels_publisher.backfill_missing_reel_comments", lambda *a, **kw: 0)

    def failing_reel(**kw):
        raise RuntimeError("Facebook Reel start phase failed: Cannot call API for app 1913095386513735")

    monkeypatch.setattr("scripts.auto_facebook_reels_publisher.publish_reel_with_first_comment", failing_reel)

    with pytest.raises(RuntimeError, match="Cannot call API for app 1913095386513735"):
        run_facebook_reels_publisher(
            mode="auto",
            out_dir=tmp_path / "reels_strict",
            reels_cache_path=tmp_path / "reels_strict.json",
            blogger_cache_path=tmp_path / "b.json",
            now=datetime(2026, 11, 27, 9, 0, tzinfo=timezone.utc),
        )

    res = run_facebook_reels_publisher(
        mode="auto",
        soft_fail=True,
        out_dir=tmp_path / "reels_soft",
        reels_cache_path=tmp_path / "reels_soft.json",
        blogger_cache_path=tmp_path / "b.json",
        now=datetime(2026, 11, 27, 9, 0, tzinfo=timezone.utc),
    )
    assert res["ok"] is False
    assert res["posted"] is False
    assert res["soft_failed"] is True
    assert len(res["errors"]) == 1
    assert "1913095386513735" in res["errors"][0]

