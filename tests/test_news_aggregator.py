# -*- coding: utf-8 -*-
"""TDD tests for RSS News Aggregator (`news_aggregator.py`)."""

from __future__ import annotations

from live_score.domain.news_aggregator import (
    classify_news_category,
    compute_news_fingerprint,
    parse_rss_or_atom_xml,
    score_news_relevance,
    select_top_news_candidates,
)


RSS_SAMPLE = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">
  <channel>
    <title>ESPN Soccer</title>
    <item>
      <title>Real Madrid star Jude Bellingham ruled out with hamstring injury ahead of Arsenal clash</title>
      <link>https://www.espn.com/soccer/story/123?utm_source=rss</link>
      <description>Bellingham suffers injury in training before Champions League tie.</description>
      <pubDate>Wed, 09 Dec 2026 10:00:00 +0000</pubDate>
      <media:content url="https://a.espncdn.com/photo/bellingham.jpg" />
    </item>
    <item>
      <title>Local third division friendly ends 0-0</title>
      <link>https://www.espn.com/soccer/story/999</link>
      <description>Quiet match in lower league.</description>
      <pubDate>Wed, 09 Dec 2026 09:00:00 +0000</pubDate>
    </item>
  </channel>
</rss>"""

ATOM_SAMPLE = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>BBC Sport</title>
  <entry>
    <title>Liverpool manager press conference: Salah confirmed in starting lineup</title>
    <link rel="alternate" href="https://www.bbc.com/sport/football/555" />
    <summary>Manager spoke ahead of Champions League night.</summary>
    <updated>2026-12-09T11:30:00Z</updated>
  </entry>
</feed>"""


def test_parse_rss_and_atom_feeds_extracts_items_and_strips_utm() -> None:
    rss_items = parse_rss_or_atom_xml(RSS_SAMPLE, source_name="ESPN")
    assert len(rss_items) == 2
    assert rss_items[0]["link"] == "https://www.espn.com/soccer/story/123"
    assert rss_items[0]["image_url"] == "https://a.espncdn.com/photo/bellingham.jpg"

    atom_items = parse_rss_or_atom_xml(ATOM_SAMPLE, source_name="BBC")
    assert len(atom_items) == 1
    assert atom_items[0]["link"] == "https://www.bbc.com/sport/football/555"


def test_parse_malformed_xml_returns_empty_list_safely() -> None:
    assert parse_rss_or_atom_xml("<rss><broken", source_name="BadFeed") == []


def test_classify_news_category_detects_injury_lineup_press_and_transfer() -> None:
    assert classify_news_category("Bellingham ruled out with hamstring injury", "") == "injury"
    assert classify_news_category("Official starting XI lineup confirmed", "") == "lineup"
    assert classify_news_category("Manager speaks in pre-match press conference", "") == "press_conference"
    assert classify_news_category("Club agrees transfer deal for striker", "") == "transfer"


def test_score_and_select_prioritizes_top_clubs_and_todays_matches_and_dedups() -> None:
    items = parse_rss_or_atom_xml(RSS_SAMPLE, source_name="ESPN") + parse_rss_or_atom_xml(ATOM_SAMPLE, source_name="BBC")
    todays_matches = [
        {"home_team": "أرسنال", "away_team": "ريال مدريد"},
    ]
    ranked = select_top_news_candidates(
        items,
        todays_matches=todays_matches,
        published_fingerprints=set(),
        limit=2,
    )
    assert len(ranked) == 2
    assert "Real Madrid" in ranked[0]["title"]
    assert ranked[0]["relevance_score"] > score_news_relevance(items[1], todays_matches=todays_matches)

    fp = compute_news_fingerprint(ranked[0]["link"], ranked[0]["title"])
    ranked_dedup = select_top_news_candidates(
        items,
        todays_matches=todays_matches,
        published_fingerprints={fp},
        limit=2,
    )
    assert all(compute_news_fingerprint(x["link"], x["title"]) != fp for x in ranked_dedup)
