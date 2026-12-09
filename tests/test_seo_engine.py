# -*- coding: utf-8 -*-
"""TDD tests for Site SEO Machine (`seo_engine.py`)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from live_score.domain.seo_engine import (
    collect_site_link_inventory,
    inject_internal_links,
    load_seo_feedback,
    score_article_seo,
)


def _sample_rich_html() -> str:
    schema = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "NewsArticle",
                "headline": "برشلونة وريال مدريد: تفاصيل قمة الدوري الإسباني اليوم والقنوات الناقلة",
            },
            {"@type": "FAQPage", "mainEntity": []},
        ],
    }
    words = " ".join(["تحليل", "مباراة", "برشلونة", "وريال", "مدريد", "الدوري", "الإسباني"] * 55)
    return (
        f'<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>'
        '<div class="hero"><img src="https://example.com/hero-1200x675.png" width="1200" height="675" alt="برشلونة"/></div>'
        "<h2>تفاصيل مباراة برشلونة ضد ريال مدريد</h2>"
        f"<p>{words}</p>"
        "<h3>القنوات الناقلة والتشكيل المتوقع</h3>"
        f"<p>{words}</p>"
        '<p><a href="https://modaraj360.blogspot.com/2026/12/la-liga-standings.html">جدول ترتيب الدوري الإسباني</a></p>'
        '<p><a href="https://modaraj360.blogspot.com/2026/12/matchday-hub.html">مباريات اليوم</a></p>'
    )


def test_score_article_seo_returns_high_score_for_complete_article() -> None:
    feedback = {
        "rising_queries": [
            {"query": "برشلونة وريال مدريد", "position": 8.2, "impressions": 1500, "ctr": 0.02}
        ]
    }
    res = score_article_seo(
        title="برشلونة وريال مدريد: تفاصيل قمة الدوري الإسباني اليوم",
        slug="2026-12-09-barcelona-vs-real-madrid-laliga",
        html_content=_sample_rich_html(),
        entities=["برشلونة", "ريال مدريد"],
        seo_feedback=feedback,
    )
    assert 80 <= res["score"] <= 100
    assert res["passed"] is True
    assert res["critical_failures"] == []
    assert res["breakdown"]["json_ld"] > 0
    assert res["breakdown"]["internal_links"] > 0
    assert res["breakdown"]["gsc_alignment"] > 0


def test_score_article_seo_flags_missing_json_ld_and_bad_slug() -> None:
    res = score_article_seo(
        title="خبر قصير",
        slug="مقال عربي غير صالح",
        html_content="<p>نص قصير جداً بدون روابط</p>",
        entities=["برشلونة"],
    )
    assert res["score"] < 50
    assert res["passed"] is False
    assert "missing_json_ld" in res["critical_failures"]


def test_inject_internal_links_adds_contextual_links_without_duplicates() -> None:
    inventory = [
        {
            "title": "جدول ترتيب الدوري الإسباني",
            "url": "https://modaraj360.blogspot.com/2026/12/laliga-standings.html",
            "kind": "standings",
            "keywords": ["الدوري الإسباني", "برشلونة", "ريال مدريد"],
        },
        {
            "title": "جدول مباريات اليوم",
            "url": "https://modaraj360.blogspot.com/2026/12/today-hub.html",
            "kind": "hub",
            "keywords": ["مباريات اليوم", "برشلونة"],
        },
    ]
    base_html = (
        '<p>تقرير عن برشلونة في الدوري الإسباني. '
        '<a href="https://modaraj360.blogspot.com/2026/12/today-hub.html">مباريات اليوم</a></p>'
    )
    updated = inject_internal_links(base_html, inventory=inventory, entities=["برشلونة", "الدوري الإسباني"])
    assert "https://modaraj360.blogspot.com/2026/12/laliga-standings.html" in updated
    # Must not duplicate the already-present hub URL
    assert updated.count("https://modaraj360.blogspot.com/2026/12/today-hub.html") == 1


def test_collect_site_link_inventory_reads_caches(tmp_path: Path) -> None:
    (tmp_path / "published_standings.json").write_text(
        json.dumps(
            {
                "leagues": {
                    "eng.1": {
                        "league_ar": "الدوري الإنجليزي",
                        "title": "جدول ترتيب الدوري الإنجليزي",
                        "url": "https://modaraj360.blogspot.com/2026/12/epl-table.html",
                    }
                }
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (tmp_path / "published_hubs.json").write_text(
        json.dumps(
            {
                "hubs": {
                    "2026-12-09": {
                        "title": "مباريات اليوم 9 ديسمبر",
                        "url": "https://modaraj360.blogspot.com/2026/12/hub-dec-9.html",
                    }
                }
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    inv = collect_site_link_inventory(data_dir=tmp_path)
    urls = {item["url"] for item in inv}
    assert "https://modaraj360.blogspot.com/2026/12/epl-table.html" in urls
    assert "https://modaraj360.blogspot.com/2026/12/hub-dec-9.html" in urls


def test_load_seo_feedback_handles_missing_file(tmp_path: Path) -> None:
    fb = load_seo_feedback(tmp_path / "missing.json")
    assert fb == {"rising_queries": [], "top_pages": []}
