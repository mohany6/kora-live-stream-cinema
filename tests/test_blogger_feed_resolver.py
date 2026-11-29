# -*- coding: utf-8 -*-
"""Tests for resolving published Blogger post URLs from the public Atom/JSON feed."""

from __future__ import annotations

from unittest.mock import MagicMock

from scripts.auto_blogger_publisher import resolve_blogger_post_urls_from_feed


def test_resolve_blogger_post_urls_from_feed_backfills_missing_urls():
    cache_data = {
        "articles": {
            "401900874:pre_match": {
                "match_id": "401900874",
                "stage": "pre_match",
                "title": "مشاهدة مباراة الفتح والرياض بث مباشر اليوم في دوري روشن السعودي | يلا شوت كورة لايف",
                "method": "email",
            },
            "999:pre_match": {
                "match_id": "999",
                "stage": "pre_match",
                "title": "Already Has URL",
                "url": "https://kora-live-to.blogspot.com/2026/11/existing.html",
            },
        }
    }
    mock_session = MagicMock()
    mock_resp = MagicMock(status_code=200)
    mock_resp.json.return_value = {
        "feed": {
            "entry": [
                {
                    "title": {
                        "$t": "مشاهدة مباراة الفتح   والرياض بث مباشر اليوم في دوري روشن السعودي | يلا شوت كورة لايف"
                    },
                    "link": [
                        {"rel": "self", "href": "https://www.blogger.com/feeds/1/posts/default/2"},
                        {
                            "rel": "alternate",
                            "href": "https://kora-live-to.blogspot.com/2026/11/fath-riyadh.html",
                        },
                    ],
                }
            ]
        }
    }
    mock_session.get.return_value = mock_resp

    updated = resolve_blogger_post_urls_from_feed(cache_data, session=mock_session)

    assert updated == 1
    assert (
        cache_data["articles"]["401900874:pre_match"]["url"]
        == "https://kora-live-to.blogspot.com/2026/11/fath-riyadh.html"
    )
    assert (
        cache_data["articles"]["999:pre_match"]["url"]
        == "https://kora-live-to.blogspot.com/2026/11/existing.html"
    )


def test_resolve_blogger_post_urls_from_feed_handles_network_or_bad_json_gracefully():
    cache_data = {
        "articles": {
            "401900874:pre_match": {
                "match_id": "401900874",
                "stage": "pre_match",
                "title": "Test Title",
                "method": "email",
            }
        }
    }
    mock_session = MagicMock()
    mock_session.get.side_effect = RuntimeError("timeout")

    updated = resolve_blogger_post_urls_from_feed(cache_data, session=mock_session)
    assert updated == 0
    assert "url" not in cache_data["articles"]["401900874:pre_match"]
