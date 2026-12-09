# -*- coding: utf-8 -*-
"""TDD tests for Facebook SEO Engine (`facebook_seo.py`)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from live_score.domain.facebook_seo import (
    build_utm_url,
    enforce_post_pacing,
    optimize_facebook_caption,
    score_facebook_seo,
)


def test_build_utm_url_attaches_facebook_first_comment_params() -> None:
    url = build_utm_url(
        "https://modaraj360.blogspot.com/2026/12/barca.html",
        campaign="news_20261209",
    )
    assert "utm_source=facebook" in url
    assert "utm_medium=first_comment" in url
    assert "utm_campaign=news_20261209" in url


def test_optimize_facebook_caption_frontloads_entities_and_strips_urls() -> None:
    raw = (
        "تابع التفاصيل هنا https://evil-or-link.com/test "
        "تحديث عاجل قبل مواجهة القمة في الدوري الإسباني الليلة."
    )
    out = optimize_facebook_caption(
        raw,
        entities=["برشلونة", "ريال مدريد", "الدوري الإسباني"],
        cta_question="توقعاتك لنتيجة قمة برشلونة وريال مدريد؟",
        hashtags=["برشلونة", "ريال_مدريد", "الدوري_الإسباني", "مدرج_360"],
    )
    assert "http://" not in out
    assert "https://" not in out
    first_125 = out[:125]
    assert "برشلونة" in first_125
    assert "ريال مدريد" in first_125
    assert "#برشلونة" in out
    assert "؟" in out


def test_score_facebook_seo_rewards_clean_entity_first_caption() -> None:
    caption = (
        "برشلونة وريال مدريد في الدوري الإسباني: غياب مؤكد لنجم الوسط قبل قمة الليلة!\n\n"
        "تفاصيل كاملة حول جاهزية التشكيلة قبل صافرة البداية.\n\n"
        "👇 من الأقرب للفوز الليلة؟ شاركنا توقعك!\n"
        "📌 الرابط الكامل في أول تعليق ↓\n\n"
        "#برشلونة #ريال_مدريد #الدوري_الإسباني #مدرج_360"
    )
    res = score_facebook_seo(
        caption,
        entities=["برشلونة", "ريال مدريد", "الدوري الإسباني"],
        first_comment="https://modaraj360.blogspot.com/p.html?utm_source=facebook&utm_medium=first_comment",
    )
    assert res["score"] >= 80
    assert res["passed"] is True


def test_score_facebook_seo_penalizes_url_in_caption_body() -> None:
    res = score_facebook_seo(
        "شاهد هنا https://modaraj360.blogspot.com/test",
        entities=["برشلونة"],
    )
    assert res["passed"] is False
    assert "url_in_caption_body" in res["issues"]


def test_enforce_post_pacing_blocks_within_cooldown_and_daily_cap() -> None:
    now = datetime(2026, 12, 9, 15, 0, tzinfo=timezone.utc)
    recent = (now - timedelta(minutes=20)).isoformat()
    posts = {
        "n1": {"kind": "news", "date": "2026-12-09", "published_at": recent},
    }
    allowed, reason = enforce_post_pacing(
        posts,
        kind="news",
        date_str="2026-12-09",
        now=now,
        min_spacing_minutes=45,
        daily_cap=5,
    )
    assert allowed is False
    assert "cooldown" in reason

    old = (now - timedelta(minutes=60)).isoformat()
    posts_ok = {"n1": {"kind": "news", "date": "2026-12-09", "published_at": old}}
    allowed2, _ = enforce_post_pacing(
        posts_ok,
        kind="news",
        date_str="2026-12-09",
        now=now,
        min_spacing_minutes=45,
        daily_cap=5,
    )
    assert allowed2 is True
