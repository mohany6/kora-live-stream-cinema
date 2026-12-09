"""Tests for official YouTube RSS highlight aggregation and Blogger VideoObject compliance."""

from __future__ import annotations

import json
import re

from live_score.domain.article_generator import generate_blogger_article
from live_score.domain.highlight_aggregator import (
    HighlightVideo,
    OfficialChannel,
    attach_official_highlights,
    match_highlights_to_fixture,
    parse_youtube_rss,
)

_SAMPLE_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015"
      xmlns:media="http://search.yahoo.com/mrss/"
      xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>yt:video:abc123XYZ</id>
    <yt:videoId>abc123XYZ</yt:videoId>
    <title>HIGHLIGHTS | Barcelona 2-1 Manchester City | Champions League</title>
    <published>2026-12-08T22:15:00+00:00</published>
    <media:group>
      <media:thumbnail url="https://i.ytimg.com/vi/abc123XYZ/hqdefault.jpg" width="480" height="360"/>
    </media:group>
  </entry>
</feed>"""


def test_parse_youtube_rss_respects_embeddable_flag():
    uefa = OfficialChannel("@UEFA", "UCyGa1YEx9ST66rYrJTGIKOw", "UEFA", True, "en")
    bein = OfficialChannel("@beINSPORTS", "UCJUCcJUeh0Cz2xyKwkw5Q1w", "beIN SPORTS", False, "ar")

    uefa_videos = parse_youtube_rss(_SAMPLE_RSS, uefa)
    assert len(uefa_videos) == 1
    assert uefa_videos[0].embeddable is True
    assert uefa_videos[0].embed_url == "https://www.youtube.com/embed/abc123XYZ"
    assert uefa_videos[0].watch_url == "https://www.youtube.com/watch?v=abc123XYZ"
    assert uefa_videos[0].thumbnail_url == "https://i.ytimg.com/vi/abc123XYZ/hqdefault.jpg"

    bein_videos = parse_youtube_rss(_SAMPLE_RSS, bein)
    assert len(bein_videos) == 1
    assert bein_videos[0].embeddable is False
    assert bein_videos[0].embed_url is None
    assert bein_videos[0].watch_url == "https://www.youtube.com/watch?v=abc123XYZ"


def test_match_highlights_prioritizes_embeddable_and_keeps_bein_card():
    match = {
        "id": "401915285",
        "home_team": {"name_ar": "برشلونة", "name_en": "Barcelona"},
        "away_team": {"name_ar": "مانشستر سيتي", "name_en": "Manchester City"},
        "kickoff_time_utc": "2026-12-08T20:00:00Z",
    }
    videos = [
        HighlightVideo(
            video_id="bein123",
            title="أهداف وملخص مباراة برشلونة ومانشستر سيتي 2-1",
            channel_name="beIN SPORTS",
            channel_handle="@beINSPORTS",
            embeddable=False,
            embed_url=None,
            watch_url="https://www.youtube.com/watch?v=bein123",
            thumbnail_url="https://i.ytimg.com/vi/bein123/hqdefault.jpg",
            published_at="2026-12-08T22:20:00+00:00",
        ),
        HighlightVideo(
            video_id="mci123",
            title="HIGHLIGHTS | Barcelona 2-1 Manchester City | Champions League",
            channel_name="Manchester City",
            channel_handle="@mancity",
            embeddable=True,
            embed_url="https://www.youtube.com/embed/mci123",
            watch_url="https://www.youtube.com/watch?v=mci123",
            thumbnail_url="https://i.ytimg.com/vi/mci123/hqdefault.jpg",
            published_at="2026-12-08T22:15:00+00:00",
        ),
    ]

    matched = match_highlights_to_fixture(match, videos)
    assert len(matched) == 2
    assert matched[0]["embeddable"] is True
    assert matched[0]["video_id"] == "mci123"
    assert matched[1]["embeddable"] is False
    assert matched[1]["channel_handle"] == "@beINSPORTS"

    enriched = attach_official_highlights([match], videos=videos, fetch_if_none=False)
    assert enriched == 1
    assert match["highlight_embed_url"] == "https://www.youtube.com/embed/mci123"
    assert match["highlight_thumbnail_url"] == "https://i.ytimg.com/vi/mci123/hqdefault.jpg"


def test_article_generator_emits_video_object_only_for_embeddable_video():
    base_match = {
        "id": "401915285",
        "home_team": "برشلونة",
        "away_team": "مانشستر سيتي",
        "competition": "دوري أبطال أوروبا",
        "kickoff_time": "2026-12-08T20:00:00Z",
        "home_score": 2,
        "away_score": 1,
    }

    # Case 1: Only non-embeddable @beINSPORTS preview card -> NO iframe, NO VideoObject, NO listType=search
    bein_only = {
        **base_match,
        "highlight_videos": [
            {
                "video_id": "bein123",
                "title": "ملخص برشلونة ومانشستر سيتي",
                "channel_name": "beIN SPORTS",
                "channel_handle": "@beINSPORTS",
                "embeddable": False,
                "embed_url": None,
                "watch_url": "https://www.youtube.com/watch?v=bein123",
                "thumbnail_url": "https://i.ytimg.com/vi/bein123/hqdefault.jpg",
                "published_at": "2026-12-08T22:20:00+00:00",
            }
        ],
    }
    art_bein = generate_blogger_article(bein_only, stage="post_match")
    assert '"@type": "VideoObject"' not in art_bein["content"]
    assert "listType=search" not in art_bein["content"]
    assert "https://www.youtube.com/watch?v=bein123" in art_bein["content"]

    # Case 2: Embeddable official highlight -> valid VideoObject with thumbnailUrl + embedUrl
    with_embed = {
        **base_match,
        "highlight_embed_url": "https://www.youtube.com/embed/mci123",
        "highlight_thumbnail_url": "https://i.ytimg.com/vi/mci123/hqdefault.jpg",
        "highlight_published_at": "2026-12-08T22:15:00+00:00",
    }
    art_embed = generate_blogger_article(with_embed, stage="post_match")
    assert '"@type": "VideoObject"' in art_embed["content"]
    assert "https://www.youtube.com/embed/mci123" in art_embed["content"]
    assert "https://i.ytimg.com/vi/mci123/hqdefault.jpg" in art_embed["content"]
    m_schema = re.search(r'<script type="application/ld\+json">\s*(\{.*?\})\s*</script>', art_embed["content"], re.S)
    assert m_schema is not None
    parsed = json.loads(m_schema.group(1).replace("<\\/", "</"))
    v_objs = [g for g in parsed["@graph"] if g.get("@type") == "VideoObject"]
    assert len(v_objs) == 1
    assert v_objs[0]["embedUrl"] == "https://www.youtube.com/embed/mci123"
    assert v_objs[0]["thumbnailUrl"] == ["https://i.ytimg.com/vi/mci123/hqdefault.jpg"]
