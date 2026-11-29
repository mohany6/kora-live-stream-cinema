# -*- coding: utf-8 -*-
import json
from pathlib import Path
from unittest.mock import MagicMock

from scripts.fetch_facebook_insights import (
    collect_all_reel_insights,
    fetch_reel_video_insights,
)


def test_fetch_reel_video_insights_parses_metrics():
    class MockResponse:
        def __init__(self, data, status_code=200):
            self._data = data
            self.status_code = status_code

        def json(self):
            return self._data

    def mock_get(url, params=None, timeout=None):
        return MockResponse(
            {
                "data": [
                    {
                        "name": "total_video_views",
                        "period": "lifetime",
                        "values": [{"value": 1450}],
                        "title": "Total Video Views",
                    },
                    {
                        "name": "total_video_avg_time_watched",
                        "period": "lifetime",
                        "values": [{"value": 6800}],
                        "title": "Total Video Average Time Watched",
                    },
                    {
                        "name": "total_video_impressions",
                        "period": "lifetime",
                        "values": [{"value": 3200}],
                        "title": "Total Impressions",
                    },
                ]
            }
        )

    res = fetch_reel_video_insights("vid_100", "tok", get_fn=mock_get)
    assert res["video_id"] == "vid_100"
    assert res["metrics"]["total_video_views"] == 1450
    assert res["metrics"]["total_video_avg_time_watched"] == 6800
    assert res["metrics"]["total_video_impressions"] == 3200


def test_collect_all_reel_insights_aggregates_and_saves(tmp_path: Path):
    out_file = tmp_path / "insights.json"
    reels_cache = {
        "posts": {
            "m1": {"video_id": "vid_1", "post_id": "post_1", "comment_id": "c1"},
            "m2": {"video_id": "vid_2", "post_id": "post_2", "comment_id": "c2"},
        }
    }

    def fake_fetch_video(vid, token, **kw):
        return {
            "video_id": vid,
            "metrics": {
                "total_video_views": 100 if vid == "vid_1" else 200,
                "total_video_impressions": 300 if vid == "vid_1" else 500,
            },
        }

    report = collect_all_reel_insights(
        reels_cache,
        "token",
        output_path=out_file,
        fetch_video_fn=fake_fetch_video,
    )

    assert report["total_videos"] == 2
    assert report["total_views"] == 300
    assert report["total_impressions"] == 800
    assert out_file.exists()
    saved = json.loads(out_file.read_text(encoding="utf-8"))
    assert saved["total_views"] == 300
