# -*- coding: utf-8 -*-
"""TDD tests for Slice 3: Upgraded Blogger Match Centers, SEO/AEO/GEO, Unified @graph JSON-LD & Official Lineups."""

from __future__ import annotations

import json
import re


def _extract_json_ld(html_content: str) -> dict:
    m = re.search(r'<script type="application/ld\+json">\s*(.*?)\s*</script>', html_content, re.S)
    assert m is not None, "Missing JSON-LD script block"
    return json.loads(m.group(1))


def test_pre_match_article_has_aeo_box_question_h2s_faq_and_inpost_ad_mount():
    from src.live_score.domain.article_generator import generate_blogger_article

    starters_h = [{"name": f"لاعب هلال {i}", "number": str(i), "position": "MF"} for i in range(1, 12)]
    starters_a = [{"name": f"لاعب نصر {i}", "number": str(i), "position": "MF"} for i in range(1, 12)]
    match = {
        "id": "401999111",
        "home_team": "الهلال",
        "away_team": "النصر",
        "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/1.png",
        "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/2.png",
        "competition": "دوري روشن السعودي",
        "kickoff_time": "2026-12-02T18:00:00+00:00",
        "channel": "SSC 1 HD",
        "commentator": "فهد العتيبي",
        "venue": "المملكة أرينا",
        "lineups_confirmed": True,
        "home_formation": "4-2-3-1",
        "away_formation": "4-3-3",
        "home_lineup": starters_h,
        "away_lineup": starters_a,
    }
    related = [
        {"title": "مباراة الاتحاد والأهلي", "url": "https://kora-live-to.blogspot.com/2026/12/ittihad.html"},
    ]

    art = generate_blogger_article(match, stage="pre_match", related_matches=related)
    body = art["content"]

    assert 'class="aeo-answer-box"' in body
    assert "التشكيلة الرسمية" in body
    assert "متى موعد مباراة الهلال والنصر" in body
    assert "ما هي القنوات الناقلة لمباراة الهلال والنصر" in body
    assert 'class="kora-inpost-ad-mid"' in body
    assert "مباراة الاتحاد والأهلي" in body
    assert "https://kora-live-to.blogspot.com/2026/12/ittihad.html" in body
    assert "<details" in body


def test_unified_graph_json_ld_contains_newsarticle_sportsevent_faq_and_breadcrumb():
    from src.live_score.domain.article_generator import generate_blogger_article

    match = {
        "id": "401999112",
        "home_team": "ريال مدريد",
        "away_team": "برشلونة",
        "competition": "الدوري الإسباني",
        "kickoff_time": "2026-12-02T20:00:00+00:00",
        "channel": "beIN SPORTS 1 HD",
        "venue": "سانتياغو برنابيو",
    }
    art = generate_blogger_article(match, stage="pre_match")
    ld = _extract_json_ld(art["content"])

    assert "@graph" in ld
    types = {node.get("@type") for node in ld["@graph"] if isinstance(node, dict)}
    assert {"NewsArticle", "SportsEvent", "FAQPage", "BreadcrumbList"}.issubset(types)

    news = next(n for n in ld["@graph"] if n.get("@type") == "NewsArticle")
    assert "speakable" in news
    assert ".aeo-answer-box" in news["speakable"]["cssSelector"]

    sport = next(n for n in ld["@graph"] if n.get("@type") == "SportsEvent")
    assert sport["startDate"] == "2026-12-02T20:00:00+00:00"
    assert "potentialAction" in sport or "broadcastOfEvent" in str(sport) or "BroadcastEvent" in str(sport)


def test_json_ld_graph_injection_safety_with_special_arabic_html_and_quotes():
    from src.live_score.domain.article_generator import generate_blogger_article

    evil_home = 'الأهلي «المصري» </script><script>alert("xss")</script>'
    evil_away = 'الزمالك "الملكي" & <img src=x onerror=alert(1)>'
    evil_venue = "ستاد القاهرة </SCRIPT> 'الدولي' \\ 2026"
    match = {
        "id": "401999113",
        "home_team": evil_home,
        "away_team": evil_away,
        "competition": 'دوري "أبطال" أفريقيا </script>',
        "kickoff_time": "2026-12-02T19:00:00+00:00",
        "channel": 'beIN "Sports" & HD',
        "commentator": "عصام 'الشوالي'",
        "venue": evil_venue,
    }

    for stage in ("pre_match", "post_match"):
        art = generate_blogger_article(match, stage=stage)
        body = art["content"]

        m = re.search(r'<script type="application/ld\+json">\s*(.*?)\s*</script>', body, re.S)
        assert m is not None, f"Missing JSON-LD script block for {stage}"
        raw_ld = m.group(1)

        # Must not contain raw </script> (case-insensitive) inside JSON-LD payload
        assert "</script" not in raw_ld.lower(), f"Unescaped </script found in JSON-LD for {stage}"

        # Must parse cleanly as valid JSON and round-trip original values
        ld = json.loads(raw_ld)
        assert "@graph" in ld
        sport = next(n for n in ld["@graph"] if n.get("@type") == "SportsEvent")
        assert sport["homeTeam"]["name"] == evil_home
        assert sport["awayTeam"]["name"] == evil_away
        assert sport["location"]["name"] == evil_venue


def test_faq_json_ld_matches_visible_details_summary_1_to_1_for_both_stages():
    import html as html_mod
    from src.live_score.domain.article_generator import generate_blogger_article

    match = {
        "id": "401999114",
        "home_team": 'الهلال & "الزعيم"',
        "away_team": "الاتحاد",
        "competition": "دوري روشن السعودي",
        "kickoff_time": "2026-12-02T18:30:00+00:00",
        "channel": "SSC 1 HD",
        "commentator": "فهد العتيبي",
        "venue": "المملكة أرينا",
        "home_score": 2,
        "away_score": 1,
    }

    for stage in ("pre_match", "post_match"):
        art = generate_blogger_article(match, stage=stage)
        body = art["content"]
        ld = _extract_json_ld(body)

        faq_node = next(n for n in ld["@graph"] if n.get("@type") == "FAQPage")
        ld_questions = [item["name"] for item in faq_node["mainEntity"]]
        ld_answers = [item["acceptedAnswer"]["text"] for item in faq_node["mainEntity"]]

        visible_summaries = [
            html_mod.unescape(q)
            for q in re.findall(r"<details[^>]*>\s*<summary[^>]*>(.*?)</summary>", body, re.S)
        ]
        visible_answers = [
            html_mod.unescape(a)
            for a in re.findall(r"<details[^>]*>\s*<summary[^>]*>.*?</summary>\s*<p[^>]*>(.*?)</p>", body, re.S)
        ]

        assert len(ld_questions) >= 2
        assert visible_summaries == ld_questions, f"FAQ questions mismatch in {stage}"
        assert visible_answers == ld_answers, f"FAQ answers mismatch in {stage}"


def test_post_match_contains_aeo_box_inpost_ad_faq_details_and_related_matches():
    from src.live_score.domain.article_generator import generate_blogger_article

    match = {
        "id": "401999115",
        "home_team": "برشلونة",
        "away_team": "ريال مدريد",
        "competition": "الدوري الإسباني",
        "kickoff_time": "2026-12-02T20:00:00+00:00",
        "channel": "beIN SPORTS 1 HD",
        "commentator": "حفيظ دراجي",
        "venue": "كامب نو",
        "home_score": 3,
        "away_score": 2,
        "highlight_embed_url": "https://www.youtube.com/watch?v=abc123XYZ",
    }
    related = [
        {"title": "ملخص مباراة أتلتيكو مدريد وإشبيلية", "url": "https://kora-live-to.blogspot.com/2026/12/atleti.html"},
        {"title": "ملخص مباراة ليفربول وأرسنال", "url": "https://kora-live-to.blogspot.com/2026/12/lfc.html"},
    ]

    art = generate_blogger_article(match, stage="post_match", related_matches=related)
    body = art["content"]

    assert 'class="aeo-answer-box"' in body
    assert 'class="kora-inpost-ad-mid"' in body
    assert "<details" in body
    assert 'class="kora-related-matches"' in body
    assert "ملخص مباراة أتلتيكو مدريد وإشبيلية" in body
    assert "https://kora-live-to.blogspot.com/2026/12/atleti.html" in body
    assert "ملخص مباراة ليفربول وأرسنال" in body

    ld = _extract_json_ld(body)
    types = {node.get("@type") for node in ld["@graph"] if isinstance(node, dict)}
    assert {"NewsArticle", "SportsEvent", "FAQPage", "BreadcrumbList", "VideoObject"}.issubset(types)


def test_lineups_confirmed_false_does_not_claim_official_lineups_without_starters():
    from src.live_score.domain.article_generator import generate_blogger_article

    match = {
        "id": "401999116",
        "home_team": "الأهلي",
        "away_team": "الزمالك",
        "competition": "الدوري المصري",
        "kickoff_time": "2026-12-02T17:00:00+00:00",
        "channel": "ON Time Sports 1",
        "venue": "ستاد القاهرة الدولي",
        "lineups_confirmed": False,
    }

    art = generate_blogger_article(match, stage="pre_match")
    hero_m = re.search(r'<div class="kora-hero-scoreboard"[^>]*>.*?(?=<section class="aeo-answer-box")', art["content"], re.S)
    assert hero_m is not None
    assert "تم تحديث التشكيلة الرسمية" not in hero_m.group(0)
    assert "✅ تم تحديث التشكيلة الرسمية" not in art["content"]
    assert "التشكيلة الرسمية" not in art["title"]
    assert "التشكيلة الرسمية" not in art["labels"]


def test_lineups_confirmed_false_explicit_is_not_overridden_by_predicted_11_lineup():
    from src.live_score.domain.article_generator import generate_blogger_article

    predicted_h = [{"name": f"متوقع أهلي {i}", "number": str(i), "position": "MF"} for i in range(1, 12)]
    predicted_a = [{"name": f"متوقع زمالك {i}", "number": str(i), "position": "MF"} for i in range(1, 12)]
    match = {
        "id": "401999117",
        "home_team": "الأهلي",
        "away_team": "الزمالك",
        "competition": "الدوري المصري",
        "kickoff_time": "2026-12-02T17:00:00+00:00",
        "channel": "ON Time Sports 1",
        "venue": "ستاد القاهرة الدولي",
        "lineups_confirmed": False,
        "home_lineup": predicted_h,
        "away_lineup": predicted_a,
    }

    art = generate_blogger_article(match, stage="pre_match")
    hero_m = re.search(r'<div class="kora-hero-scoreboard"[^>]*>.*?(?=<section class="aeo-answer-box")', art["content"], re.S)
    assert hero_m is not None
    assert "تم تحديث التشكيلة الرسمية" not in hero_m.group(0)
    assert "✅ تم تحديث التشكيلة الرسمية" not in art["content"]
    assert "التشكيلة الرسمية" not in art["title"]
    assert "التشكيلة الرسمية" not in art["labels"]


def test_schema_emits_single_valid_sportsevent_with_id_reference_and_no_stubs():
    from src.live_score.domain.article_generator import generate_blogger_article

    def _collect_sports_events(node):
        found = []
        if isinstance(node, dict):
            if node.get("@type") == "SportsEvent":
                found.append(node)
            for v in node.values():
                found.extend(_collect_sports_events(v))
        elif isinstance(node, list):
            for item in node:
                found.extend(_collect_sports_events(item))
        return found

    match = {
        "id": "401932104",
        "home_team": "الأهلي طرابلس",
        "away_team": "الجيش الملكي",
        "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/18827.png",
        "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/21801.png",
        "competition": "كأس الكونفيدرالية الأفريقية",
        "kickoff_time": "2026-12-05T19:00:00Z",
        "channel": "beIN SPORTS HD 9",
        "venue": "11 June Stadium",
    }
    for stage in ("pre_match", "post_match"):
        art = generate_blogger_article(match, stage=stage)
        ld = _extract_json_ld(art["content"])
        events = _collect_sports_events(ld)
        assert len(events) == 1, f"Expected exactly 1 SportsEvent in {stage}, got {len(events)}"
        ev = events[0]
        assert ev.get("@id") == "#sports-event"
        assert ev.get("startDate")
        assert ev.get("endDate")
        assert ev.get("location", {}).get("name") == "11 June Stadium"
        assert ev.get("organizer", {}).get("name") == "كأس الكونفيدرالية الأفريقية"
        assert len(ev.get("performer", [])) == 2
        assert len(ev.get("image", [])) == 2

        if stage == "pre_match":
            broadcast = next(n for n in ld["@graph"] if isinstance(n, dict) and n.get("@type") == "BroadcastEvent")
            assert broadcast["broadcastOfEvent"] == {"@id": "#sports-event"}

