# -*- coding: utf-8 -*-
"""Tests for Facebook Page caption builder, Cyber-Stadium HTML poster renderer, and Graph API publisher."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

from src.live_score.domain.facebook_caption import (
    DEFAULT_BLOGGER_URL,
    build_daily_results_copy,
    build_daily_schedule_copy,
    build_match_copy,
    format_cairo_mecca_times,
)
from src.live_score.domain.facebook_poster import (
    build_daily_results_poster_html,
    build_daily_schedule_poster_html,
    build_match_poster_html,
    render_poster_png,
)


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
        "home_logo": None,
        "away_logo": None,
        "competition": "دوري روشن السعودي",
        "kickoff_time": "2026-11-27T17:30:00+00:00",
        "channel": "SSC 1 HD",
        "status": "FINISHED",
        "home_score": 3,
        "away_score": 1,
    },
]


def test_format_cairo_mecca_times_handles_valid_and_malformed_inputs():
    times = format_cairo_mecca_times("2026-11-27T20:00:00+00:00")
    assert times["mecca"] == "11:00 م"
    assert times["cairo"] == "10:00 م"

    # Naive ISO string and malformed fallback should never raise
    naive = format_cairo_mecca_times("2026-11-27T17:30:00")
    assert naive["mecca"] == "08:30 م"
    bad = format_cairo_mecca_times("invalid-time")
    assert bad["mecca"] == "يحدد لاحقاً"


def test_facebook_captions_have_zero_urls_and_place_link_in_first_comment():
    daily = build_daily_schedule_copy(SAMPLE_MATCHES)
    assert "http://" not in daily["caption"]
    assert "https://" not in daily["caption"]
    assert "نوتنغهام فورست" in daily["caption"]
    assert "تشيلسي" in daily["caption"]
    assert DEFAULT_BLOGGER_URL in daily["first_comment"]

    pre = build_match_copy(SAMPLE_MATCHES[0], stage="pre_match", blogger_url="https://kora-live-to.blogspot.com/2026/11/forest.html")
    assert "http://" not in pre["caption"] and "https://" not in pre["caption"]
    assert "https://kora-live-to.blogspot.com/2026/11/forest.html" in pre["first_comment"]

    post = build_match_copy(SAMPLE_MATCHES[1], stage="post_match")
    assert "http://" not in post["caption"] and "https://" not in post["caption"]
    assert "3" in post["caption"] and "1" in post["caption"]
    assert DEFAULT_BLOGGER_URL in post["first_comment"]


def test_poster_html_builders_include_rtl_teams_and_fallback_logos():
    daily_html = build_daily_schedule_poster_html(SAMPLE_MATCHES, date_label="الجمعة 27 نوفمبر")
    assert 'dir="rtl"' in daily_html
    assert "نوتنغهام فورست" in daily_html
    assert "11:00 م" in daily_html
    assert "beIN SPORTS Xtra 1" in daily_html

    post_html = build_match_poster_html(SAMPLE_MATCHES[1], stage="post_match")
    assert 'dir="rtl"' in post_html
    assert "الاتحاد" in post_html
    assert "3" in post_html and "1" in post_html
    assert "flaticon.com" in post_html


def test_render_poster_png_invokes_headless_browser_and_writes_file(tmp_path: Path):
    out_png = tmp_path / "poster.png"

    def fake_run(cmd, **kwargs):
        # Extract --screenshot=<path> and create a dummy PNG file
        for arg in cmd:
            if str(arg).startswith("--screenshot="):
                Path(str(arg).split("=", 1)[1]).write_bytes(b"\x89PNG\r\n\x1a\n")
        return MagicMock(returncode=0, stdout="", stderr="")

    with patch("src.live_score.domain.facebook_poster.find_headless_browser", return_value="chrome.exe"):
        with patch("src.live_score.domain.facebook_poster.subprocess.run", side_effect=fake_run) as mock_run:
            result = render_poster_png("<html><body>Hi</body></html>", out_png)
            assert result == out_png
            assert out_png.exists()
            assert mock_run.called


def test_publish_photo_with_first_comment_calls_photos_then_comments(tmp_path: Path):
    from scripts.auto_facebook_publisher import publish_photo_with_first_comment

    img = tmp_path / "card.png"
    img.write_bytes(b"\x89PNG\r\n\x1a\n")

    photo_resp = MagicMock(status_code=200, content=b'{"id":"111","post_id":"999_111"}')
    photo_resp.json.return_value = {"id": "111", "post_id": "999_111"}
    comment_resp = MagicMock(status_code=200, content=b'{"id":"999_111_222"}')
    comment_resp.json.return_value = {"id": "999_111_222"}

    with patch("scripts.auto_facebook_publisher.requests.post", side_effect=[photo_resp, comment_resp]) as mock_post:
        res = publish_photo_with_first_comment(
            page_id="999",
            access_token="tok_page",
            image_path=img,
            caption="جدول مباريات اليوم",
            first_comment="https://kora-live-to.blogspot.com/",
        )
        assert res["post_id"] == "999_111"
        assert res["comment_id"] == "999_111_222"
        assert mock_post.call_count == 2
        assert "/999/photos" in mock_post.call_args_list[0].args[0]
        assert "/999_111/comments" in mock_post.call_args_list[1].args[0]


def test_run_facebook_publisher_skips_gracefully_without_credentials(tmp_path: Path, monkeypatch):
    from scripts.auto_facebook_publisher import run_facebook_publisher

    monkeypatch.delenv("FB_PAGE_ID", raising=False)
    monkeypatch.delenv("FB_PAGE_ACCESS_TOKEN", raising=False)
    monkeypatch.setattr("scripts.auto_facebook_publisher.load_env_vars", lambda: {})
    monkeypatch.setattr("scripts.auto_facebook_publisher.get_top_trending_matches", lambda **kw: SAMPLE_MATCHES)

    def fake_render(html, out_path, **kw):
        Path(out_path).write_bytes(b"\x89PNG\r\n\x1a\n")
        return Path(out_path)

    monkeypatch.setattr("scripts.auto_facebook_publisher.render_poster_png", fake_render)

    res = run_facebook_publisher(
        mode="daily_slate",
        out_dir=tmp_path / "out",
        fb_cache_path=tmp_path / "fb_cache.json",
        blogger_cache_path=tmp_path / "blogger_cache.json",
    )
    assert res["ok"] is True
    assert res["posted"] is False
    assert res["skipped"] is True
    assert Path(res["poster_path"]).exists()
    assert (tmp_path / "out" / "latest_caption.txt").exists()
    assert (tmp_path / "out" / "latest_first_comment.txt").exists()


def test_daily_results_copy_and_poster_html():
    res_copy = build_daily_results_copy(SAMPLE_MATCHES, date_label="الجمعة 27 نوفمبر")
    assert "http://" not in res_copy["caption"] and "https://" not in res_copy["caption"]
    assert "3" in res_copy["caption"] and "1" in res_copy["caption"]
    assert DEFAULT_BLOGGER_URL in res_copy["first_comment"]

    res_html = build_daily_results_poster_html(SAMPLE_MATCHES, date_label="الجمعة 27 نوفمبر")
    assert "نتائج مباريات" in res_html
    assert "3 - 1" in res_html


def test_match_copy_has_separate_per_match_hashtags():
    from src.live_score.domain.facebook_caption import build_match_hashtags

    m1_tags = build_match_hashtags(SAMPLE_MATCHES[0], stage="pre_match")
    m2_tags = build_match_hashtags(SAMPLE_MATCHES[1], stage="post_match")

    assert "#نوتنغهام_فورست" in m1_tags
    assert "#تشيلسي" in m1_tags
    assert "#نوتنغهام_فورست_تشيلسي" in m1_tags
    assert "#الدوري_الإنجليزي_الممتاز" in m1_tags
    assert "#ريال_مدريد" not in m1_tags

    assert "#الاتحاد" in m2_tags
    assert "#نيوم" in m2_tags
    assert "#الاتحاد_نيوم" in m2_tags
    assert "#دوري_روشن_السعودي" in m2_tags
    assert "#ملخص_المباراة" in m2_tags
    assert "#تشيلسي" not in m2_tags

    c1 = build_match_copy(SAMPLE_MATCHES[0], stage="pre_match")
    c2 = build_match_copy(SAMPLE_MATCHES[1], stage="post_match")
    assert "#نوتنغهام_فورست_تشيلسي" in c1["caption"]
    assert "#الاتحاد_نيوم" in c2["caption"]
    assert "http://" not in c1["caption"] and "https://" not in c1["caption"]
    assert "http://" not in c2["caption"] and "https://" not in c2["caption"]


def test_trending_matches_mode_publishes_separate_posts_per_match(tmp_path: Path, monkeypatch):
    from scripts.auto_facebook_publisher import run_facebook_publisher

    monkeypatch.setattr(
        "scripts.auto_facebook_publisher.load_env_vars",
        lambda: {"FB_PAGE_ID": "999", "FB_PAGE_ACCESS_TOKEN": "tok"},
    )
    monkeypatch.setattr("scripts.auto_facebook_publisher.get_top_trending_matches", lambda **kw: SAMPLE_MATCHES)
    monkeypatch.setattr("scripts.auto_facebook_publisher.render_poster_png", lambda h, p, **kw: Path(p).write_bytes(b"PNG") or Path(p))

    published_calls: list[dict[str, str]] = []

    def fake_publish(*, image_path, caption, first_comment, **kw):
        published_calls.append({"image": Path(image_path).name, "caption": caption, "comment": first_comment})
        return {"post_id": f"999_{len(published_calls)}", "comment_id": f"c_{len(published_calls)}", "photo_id": "1"}

    monkeypatch.setattr("scripts.auto_facebook_publisher.publish_photo_with_first_comment", fake_publish)

    fb_cache = tmp_path / "fb_cache.json"
    res = run_facebook_publisher(
        mode="trending_matches",
        out_dir=tmp_path / "out",
        fb_cache_path=fb_cache,
        blogger_cache_path=tmp_path / "b_cache.json",
    )
    assert res["ok"] is True
    assert res["posted"] is True
    assert res["posted_count"] == 2
    assert len(res["posts"]) == 2
    assert "#نوتنغهام_فورست_تشيلسي" in published_calls[0]["caption"]
    assert "#الاتحاد_نيوم" not in published_calls[0]["caption"]
    assert "#الاتحاد_نيوم" in published_calls[1]["caption"]
    assert "#نوتنغهام_فورست_تشيلسي" not in published_calls[1]["caption"]

    # Second run on same day with same stages skips duplicates
    res_dup = run_facebook_publisher(
        mode="trending_matches",
        out_dir=tmp_path / "out",
        fb_cache_path=fb_cache,
        blogger_cache_path=tmp_path / "b_cache.json",
    )
    assert res_dup["posted_count"] == 0
    assert len(published_calls) == 2


def test_auto_mode_publishes_slate_then_results_when_matches_finish(tmp_path: Path, monkeypatch):
    from datetime import datetime, timezone
    from scripts.auto_facebook_publisher import run_facebook_publisher

    monkeypatch.setattr(
        "scripts.auto_facebook_publisher.load_env_vars",
        lambda: {"FB_PAGE_ID": "999", "FB_PAGE_ACCESS_TOKEN": "tok"},
    )
    monkeypatch.setattr("scripts.auto_facebook_publisher.render_poster_png", lambda h, p, **kw: Path(p).write_bytes(b"PNG") or Path(p))

    posted_modes: list[str] = []

    def fake_publish(*, image_path, **kw):
        posted_modes.append(Path(image_path).name)
        return {"post_id": f"999_{len(posted_modes)}", "comment_id": f"c_{len(posted_modes)}", "photo_id": "1"}

    monkeypatch.setattr("scripts.auto_facebook_publisher.publish_photo_with_first_comment", fake_publish)

    fb_cache = tmp_path / "fb_cache.json"
    b_cache = tmp_path / "b_cache.json"
    out_dir = tmp_path / "out"

    # Morning run (09:00 UTC): posts daily_slate + already-finished m2; skips m1 (kickoff 20:00 UTC > 30m away)
    monkeypatch.setattr("scripts.auto_facebook_publisher.get_top_trending_matches", lambda **kw: SAMPLE_MATCHES)
    res1 = run_facebook_publisher(
        mode="auto",
        out_dir=out_dir,
        fb_cache_path=fb_cache,
        blogger_cache_path=b_cache,
        now=datetime(2026, 11, 27, 9, 0, tzinfo=timezone.utc),
    )
    assert res1["daily_slate"]["posted"] is True
    assert len(res1["trending_posts"]) == 1
    assert res1["trending_posts"][0]["cache_key"].startswith("match:401900873:post_match:")
    assert res1["daily_results"] is None
    assert len(posted_modes) == 2

    # Pre-match window (19:35 UTC, 25m before m1 kickoff at 20:00 UTC): posts pre_match for m1
    res_pre = run_facebook_publisher(
        mode="auto",
        out_dir=out_dir,
        fb_cache_path=fb_cache,
        blogger_cache_path=b_cache,
        now=datetime(2026, 11, 27, 19, 35, tzinfo=timezone.utc),
    )
    assert res_pre["daily_slate"]["posted"] is False
    assert any(p["posted"] and p["cache_key"].startswith("match:401879225:pre_match:") for p in res_pre["trending_posts"])
    assert len(posted_modes) == 3

    # Evening run (22:30 UTC): all matches finished -> posts post_match for m1 + daily_results
    all_finished = [dict(m, status="FINISHED", home_score=2, away_score=0) for m in SAMPLE_MATCHES]
    monkeypatch.setattr("scripts.auto_facebook_publisher.get_top_trending_matches", lambda **kw: all_finished)
    res2 = run_facebook_publisher(
        mode="auto",
        out_dir=out_dir,
        fb_cache_path=fb_cache,
        blogger_cache_path=b_cache,
        now=datetime(2026, 11, 27, 22, 30, tzinfo=timezone.utc),
    )
    assert res2["daily_slate"]["posted"] is False
    assert res2["trending_posts"][0]["posted"] is True
    assert res2["trending_posts"][1]["posted"] is False
    assert res2["daily_results"]["posted"] is True
    assert len(posted_modes) == 5
    assert "today_matches_" in posted_modes[0]
    assert "match_401879225_pre_match_" in posted_modes[2]
    assert "today_results_" in posted_modes[-1]


def test_pre_match_poster_and_caption_include_live_squads():
    with_squad = dict(
        SAMPLE_MATCHES[0],
        home_formation="4-3-3",
        away_formation="4-2-3-1",
        home_lineup=[
            {"name": "Matz Sels", "number": 26, "position": "GK", "is_starter": True},
            {"name": "Chris Wood", "number": 11, "position": "FW", "is_starter": True},
        ],
        away_lineup=[
            {"name": "Robert Sanchez", "number": 1, "position": "GK", "is_starter": True},
            {"name": "Cole Palmer", "number": 20, "position": "MF", "is_starter": True},
        ],
    )
    copy = build_match_copy(with_squad, stage="pre_match")
    assert "التشكيلة الرسمية للمباراة" in copy["caption"]
    assert "Chris Wood" in copy["caption"]
    assert "Cole Palmer" in copy["caption"]
    assert "4-3-3" in copy["caption"]

    html = build_match_poster_html(with_squad, stage="pre_match")
    assert "squads-grid" in html
    assert "Chris Wood" in html
    assert "Cole Palmer" in html
    assert "4-2-3-1" in html


def test_build_utm_url_preserves_query_and_appends_utm_tags():
    from src.live_score.domain.facebook_caption import build_utm_url

    tagged = build_utm_url(
        "https://kora-live-to.blogspot.com/2026/11/match.html?m=1",
        medium="photo_comment",
        campaign="match_401879225",
        content="pre_match",
    )
    assert "m=1" in tagged
    assert "utm_source=facebook" in tagged
    assert "utm_medium=photo_comment" in tagged
    assert "utm_campaign=match_401879225" in tagged
    assert "utm_content=pre_match" in tagged
    assert tagged.count("?") == 1


def test_facebook_copies_tag_first_comment_with_utm_and_keep_caption_url_free():
    daily = build_daily_schedule_copy(SAMPLE_MATCHES)
    assert "utm_source=facebook" in daily["first_comment"]
    assert "utm_medium=photo_comment" in daily["first_comment"]
    assert "http://" not in daily["caption"] and "https://" not in daily["caption"]

    pre = build_match_copy(
        SAMPLE_MATCHES[0],
        stage="pre_match",
        blogger_url="https://kora-live-to.blogspot.com/2026/11/forest.html",
    )
    assert "utm_campaign=match_401879225" in pre["first_comment"]
    assert "utm_content=pre_match" in pre["first_comment"]
    assert "http://" not in pre["caption"] and "https://" not in pre["caption"]

    results = build_daily_results_copy(SAMPLE_MATCHES)
    assert "utm_source=facebook" in results["first_comment"]
    assert "utm_campaign=daily_results" in results["first_comment"]
    assert "http://" not in results["caption"] and "https://" not in results["caption"]


def test_run_facebook_publisher_backfills_blogger_urls_from_feed(tmp_path: Path, monkeypatch):
    import json
    from datetime import datetime, timezone
    from scripts.auto_facebook_publisher import run_facebook_publisher

    b_cache = tmp_path / "b_cache.json"
    b_cache.write_text(
        json.dumps(
            {
                "articles": {
                    "401879225:pre_match": {
                        "match_id": "401879225",
                        "stage": "pre_match",
                        "title": "نوتنغهام فورست وتشيلسي",
                        "method": "email",
                    }
                }
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    def fake_resolve(cache_data, **kw):
        cache_data["articles"]["401879225:pre_match"]["url"] = (
            "https://kora-live-to.blogspot.com/2026/11/forest-chelsea.html"
        )
        return 1

    monkeypatch.setattr("scripts.auto_facebook_publisher.resolve_blogger_post_urls_from_feed", fake_resolve)
    monkeypatch.setattr("scripts.auto_facebook_publisher.get_top_trending_matches", lambda **kw: [SAMPLE_MATCHES[0]])
    monkeypatch.setattr("scripts.auto_facebook_publisher.render_poster_png", lambda h, p: Path(p).write_bytes(b"PNG") or Path(p))
    monkeypatch.setattr("scripts.auto_facebook_publisher.fetch_club_star_player", lambda *a, **kw: {"name": "", "image_url": ""})

    res = run_facebook_publisher(
        mode="match",
        match_id="401879225",
        dry_run=True,
        out_dir=tmp_path / "fb_out",
        fb_cache_path=tmp_path / "fb_cache.json",
        blogger_cache_path=b_cache,
        now=datetime(2026, 11, 27, 19, 30, tzinfo=timezone.utc),
    )
    assert "https://kora-live-to.blogspot.com/2026/11/forest-chelsea.html" in res["first_comment"]
    saved = json.loads(b_cache.read_text(encoding="utf-8"))
    assert saved["articles"]["401879225:pre_match"]["url"] == "https://kora-live-to.blogspot.com/2026/11/forest-chelsea.html"


def test_run_facebook_publisher_soft_fail_isolates_api_errors_and_keeps_strict_default(tmp_path: Path, monkeypatch):
    from datetime import datetime, timezone
    import pytest
    from scripts.auto_facebook_publisher import run_facebook_publisher

    monkeypatch.setattr(
        "scripts.auto_facebook_publisher.load_env_vars",
        lambda: {"FB_PAGE_ID": "999", "FB_PAGE_ACCESS_TOKEN": "tok_bad"},
    )
    monkeypatch.setattr("scripts.auto_facebook_publisher.get_top_trending_matches", lambda **kw: [SAMPLE_MATCHES[0]])
    monkeypatch.setattr("scripts.auto_facebook_publisher.render_poster_png", lambda h, p, **kw: Path(p).write_bytes(b"PNG") or Path(p))
    monkeypatch.setattr("scripts.auto_facebook_publisher.fetch_club_star_player", lambda *a, **kw: {"name": "", "image_url": ""})
    monkeypatch.setattr("scripts.auto_facebook_publisher.resolve_blogger_post_urls_from_feed", lambda *a, **kw: 0)

    def failing_publish(**kw):
        raise RuntimeError("Facebook photo upload failed: Cannot call API for app 1913095386513735 on behalf of user 1134343539373167")

    monkeypatch.setattr("scripts.auto_facebook_publisher.publish_photo_with_first_comment", failing_publish)

    summary_file = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary_file))

    # Strict mode (default) still raises RuntimeError
    with pytest.raises(RuntimeError, match="Cannot call API for app 1913095386513735"):
        run_facebook_publisher(
            mode="auto",
            out_dir=tmp_path / "out_strict",
            fb_cache_path=tmp_path / "fb_strict.json",
            blogger_cache_path=tmp_path / "b_cache.json",
            now=datetime(2026, 11, 27, 19, 35, tzinfo=timezone.utc),
        )

    # Soft-fail mode returns structured failure without crashing pipeline
    res = run_facebook_publisher(
        mode="auto",
        soft_fail=True,
        out_dir=tmp_path / "out_soft",
        fb_cache_path=tmp_path / "fb_soft.json",
        blogger_cache_path=tmp_path / "b_cache.json",
        now=datetime(2026, 11, 27, 19, 35, tzinfo=timezone.utc),
    )
    assert res["ok"] is False
    assert res["posted"] is False
    assert res["soft_failed"] is True
    assert any("1913095386513735" in e for e in res["errors"])
    assert "1913095386513735" in summary_file.read_text(encoding="utf-8")


def test_build_match_copy_includes_standings_points_gap_and_commentator():
    starters_h = [{"name": f"لاعب بلباو {i}", "number": str(i), "position": "MF"} for i in range(1, 12)]
    starters_a = [{"name": f"لاعب ريال {i}", "number": str(i), "position": "MF"} for i in range(1, 12)]
    match = {
        "id": "401882785",
        "home_team": "أتلتيك بلباو",
        "away_team": "ريال مدريد",
        "competition": "الدوري الإسباني",
        "kickoff_time": "2026-12-06T15:15:00Z",
        "channel": "beIN SPORTS 3 HD",
        "commentator": "حفيظ دراجي",
        "venue": "San Mamés",
        "lineups_confirmed": True,
        "home_formation": "4-2-3-1",
        "away_formation": "4-2-3-1",
        "home_lineup": starters_h,
        "away_lineup": starters_a,
        "standings": [
            {"position": 1, "team_name_ar": "برشلونة", "points": 45, "played": 16, "is_home": False, "is_away": False},
            {"position": 2, "team_name_ar": "ريال مدريد", "points": 36, "played": 15, "is_home": False, "is_away": True},
            {"position": 10, "team_name_ar": "أتلتيك بلباو", "points": 19, "played": 13, "is_home": True, "is_away": False},
        ],
    }

    res = build_match_copy(
        match,
        stage="pre_match",
        blogger_url="https://kora-live-to.blogspot.com/2026/12/athletic-club-vs-real-madrid-live.html",
    )
    cap = res["caption"]
    assert "http://" not in cap and "https://" not in cap
    assert "التشكيلة الرسمية" in cap
    assert "حفيظ دراجي" in cap
    assert "San Mamés" in cap
    assert "36" in cap and "45" in cap and "9" in cap


def test_build_match_copy_standings_clean_sheet_leader_hook():
    match = {
        "id": "401932119",
        "home_team": "أسكو كارا",
        "away_team": "الأهلي",
        "competition": "كأس الكونفيدرالية الأفريقية",
        "kickoff_time": "2026-12-06T16:00:00Z",
        "channel": "beIN SPORTS HD 2",
        "commentator": "علي محمد علي",
        "standings": [
            {"position": 1, "team_name_ar": "الأهلي", "points": 3, "played": 1, "goals_for": 4, "goals_against": 0, "is_home": False, "is_away": True},
            {"position": 3, "team_name_ar": "أسكو كارا", "points": 1, "played": 1, "goals_for": 0, "goals_against": 0, "is_home": True, "is_away": False},
        ],
    }
    res = build_match_copy(match, stage="pre_match")
    cap = res["caption"]
    assert "http://" not in cap and "https://" not in cap
    assert "علي محمد علي" in cap
    assert "بشباك نظيفة" in cap


def test_apply_override_metadata_updates_channel_and_commentator():
    from scripts.auto_facebook_publisher import _apply_override_metadata

    overrides = {"401932119": {"channel": "beIN SPORTS HD 2", "commentator": "علي محمد علي"}}
    updated = _apply_override_metadata(
        {"id": "401932119", "channel": "beIN SPORTS 6 HD", "commentator": None},
        overrides,
    )
    assert updated["channel"] == "beIN SPORTS HD 2"
    assert updated["commentator"] == "علي محمد علي"

    untouched = _apply_override_metadata({"id": "999999", "channel": "SSC 1 HD", "commentator": "فهد"}, overrides)
    assert untouched["channel"] == "SSC 1 HD"
    assert untouched["commentator"] == "فهد"


def test_post_match_poster_preserves_rtl_score_order_bidi_chips_and_goalscorers():
    match = {
        "id": "401882784",
        "home_team": "أتلتيكو مدريد",
        "away_team": "ريال بيتيس",
        "home_team_en": "Atlético Madrid",
        "away_team_en": "Real Betis",
        "competition": "الدوري الإسباني",
        "channel": "beIN SPORTS 3 HD",
        "venue": "Riyadh Air Metropolitano",
        "home_score": 5,
        "away_score": 6,
        "events": [
            {"type": "goal", "minute": 6, "player_name": "Marc Pubill", "team_name": "Atlético Madrid"},
            {"type": "goal", "minute": 39, "player_name": "Isco", "team_name": "Real Betis"},
            {"type": "goal", "minute": 46, "player_name": "Abde Ezzalzouli", "team_name": "Real Betis"},
        ],
    }
    html = build_match_poster_html(match, stage="post_match")
    assert "dir='rtl'" in html
    assert ".score-hero {" in html
    score_css = html.split(".score-hero {", 1)[1].split("}", 1)[0]
    assert "direction: rtl;" in score_css
    assert "direction: ltr" not in score_css
    score_block = html.split("score-hero", 2)[-1].split("meta-glass", 1)[0]
    assert "direction: ltr" not in score_block
    idx_home = html.index("<span class='score-num home'>5</span>")
    idx_away = html.index("<span class='score-num away winner'>6</span>")
    assert idx_home < idx_away
    assert "<bdi>beIN SPORTS 3 HD</bdi>" in html
    assert "<bdi>Riyadh Air Metropolitano</bdi>" in html
    assert "🏆 الفائز" in html
    assert "goals-grid" in html
    assert "Marc Pubill" in html
    assert "Abde Ezzalzouli" in html


def test_daily_results_poster_uses_rtl_score_flex_order():
    res_html = build_daily_results_poster_html(SAMPLE_MATCHES, date_label="الجمعة 27 نوفمبر")
    assert 'data-score="3 - 1" dir="rtl"' in res_html
    assert '<span class="score-home">3</span><span class="score-sep">-</span><span class="score-away">1</span>' in res_html
    assert ".time-box.score-mode { display: inline-flex; align-items: center; justify-content: center; gap: 10px; font-size: 36px; color: #34d399; direction: rtl; }" in res_html


def test_facebook_high_engagement_filter_and_goal_alert():
    from scripts.auto_facebook_publisher import is_high_engagement_fb_match
    from src.live_score.domain.facebook_caption import build_goal_alert_copy
    from src.live_score.domain.facebook_poster import build_goal_alert_poster_html

    assert is_high_engagement_fb_match({"competition": "الدوري الإيطالي", "home_team": "فينيسيا", "away_team": "ساسولو"}) is False
    assert is_high_engagement_fb_match({"competition": "دوري يلو", "home_team": "أبها", "away_team": "الخلود"}) is False
    assert is_high_engagement_fb_match({"competition": "دوري أبطال أوروبا", "home_team": "برشلونة", "away_team": "مانشستر سيتي"}) is True
    assert is_high_engagement_fb_match({"competition": "دوري روشن السعودي", "home_team": "الهلال", "away_team": "التعاون"}) is True
    assert is_high_engagement_fb_match({"competition": "الدوري المصري", "home_team": "الأهلي", "away_team": "إنبي"}) is True

    match = {
        "id": "401915291",
        "home_team": "برشلونة",
        "away_team": "مانشستر سيتي",
        "competition": "دوري أبطال أوروبا",
        "home_score": 2,
        "away_score": 1,
    }
    goal = {"minute": 68, "player_name": "لامين يامال", "assist_player": "بيدري"}
    poster = build_goal_alert_poster_html(match, goal)
    assert "مدرج 360" in poster
    assert "لامين يامال" in poster
    assert "(68')" in poster
    assert "#070b14" in poster

    copy = build_goal_alert_copy(match, goal, blogger_url="https://modaraj360.blogspot.com/2026/12/barca.html")
    assert "http://" not in copy["caption"] and "https://" not in copy["caption"]
    assert "https://modaraj360.blogspot.com/2026/12/barca.html" in copy["first_comment"]
    assert "لامين يامال" in copy["caption"]


