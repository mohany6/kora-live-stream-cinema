# -*- coding: utf-8 -*-
"""TDD tests for Automated Breaking News Publisher (`auto_news_publisher.py`)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from live_score.domain.facebook_poster import build_breaking_news_poster_html
from scripts.auto_news_publisher import render_news_article_html, run_news_publisher


def test_build_breaking_news_poster_html_has_4_5_dimensions_and_badge() -> None:
    html_out = build_breaking_news_poster_html(
        title="إصابة بيلينغهام قبل قمة أرسنال وريال مدريد",
        category="injury",
        source_name="ESPN",
        entities=["ريال مدريد", "أرسنال"],
    )
    assert "1080px" in html_out
    assert "1350px" in html_out
    assert "إصابة" in html_out
    assert "ريال مدريد" in html_out


def test_render_news_article_html_includes_newsarticle_and_faq_jsonld() -> None:
    rewritten = {
        "title": "إصابة بيلينغهام تربك ريال مدريد قبل مواجهة أرسنال في دوري الأبطال",
        "slug": "2026-12-09-bellingham-injury-real-madrid",
        "lead": "كشفت تقارير رياضية عن غياب نجم وسط ريال مدريد عن لقاء أرسنال الليلة.",
        "sections": [
            {"heading": "تفاصيل الإصابة وموقف اللاعب", "body": "خضع اللاعب لفحوصات طبية دقيقة " * 25},
            {"heading": "التشكيل المتوقع لريال مدريد", "body": "يستعد المدرب لتجهيز البدائل " * 25},
        ],
        "faqs": [
            {"q": "ما مدة غياب بيلينغهام؟", "a": "يحتاج لأسبوعين من التأهيل."},
        ],
        "entities": ["ريال مدريد", "أرسنال", "بيلينغهام"],
        "keywords": ["ريال مدريد", "أرسنال", "إصابة بيلينغهام"],
        "category": "injury",
        "source_name": "ESPN",
        "source_url": "https://www.espn.com/soccer/story/123",
    }
    html_out = render_news_article_html(
        rewritten,
        published_iso="2026-12-09T12:00:00+00:00",
        hero_image_url="https://modaraj360.blogspot.com/hero-1200x675.png",
        inventory=[],
    )
    assert '"NewsArticle"' in html_out
    assert '"BreadcrumbList"' in html_out
    assert '"FAQPage"' not in html_out
    assert "<details" in html_out
    assert "1200" in html_out
    assert "ESPN" in html_out


def test_run_news_publisher_soft_fails_without_llm_keys(tmp_path: Path) -> None:
    res = run_news_publisher(
        cache_path=tmp_path / "published_news.json",
        fb_cache_path=tmp_path / "published_facebook.json",
        env_vars={},
        soft_fail=True,
        now=datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc),
    )
    assert res["ok"] is True
    assert res["published_count"] == 0
    assert res["reason"] == "missing_llm_key"


def test_run_news_publisher_end_to_end_with_fakes(tmp_path: Path) -> None:
    fake_rss = """<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0"><channel><title>ESPN</title>
    <item>
      <title>Real Madrid confirm Bellingham injury before Arsenal</title>
      <link>https://www.espn.com/soccer/story/777</link>
      <description>Big injury update.</description>
      <pubDate>Wed, 09 Dec 2026 11:00:00 +0000</pubDate>
    </item>
    </channel></rss>"""

    published_blogger: list[dict[str, Any]] = []
    published_fb: list[dict[str, Any]] = []

    def _fake_fetch_rss(url: str) -> str:
        return fake_rss

    def _fake_rewrite(item: dict[str, Any], **kwargs: Any) -> dict[str, Any]:
        return {
            "title": "إصابة نجم ريال مدريد بيلينغهام قبل مواجهة أرسنال في دوري الأبطال",
            "slug": "2026-12-09-bellingham-injury-real-madrid",
            "lead": "أكدت تقارير رياضية غياب جود بيلينغهام عن قمة ريال مدريد وأرسنال الليلة.",
            "sections": [
                {"heading": "تفاصيل إصابة بيلينغهام في ريال مدريد", "body": "تعرض اللاعب لإصابة عضلية " * 30},
                {"heading": "خيارات ريال مدريد أمام أرسنال", "body": "يجهز الجهاز الفني البديل المناسب " * 30},
            ],
            "faqs": [{"q": "هل يشارك بيلينغهام؟", "a": "سيغيب عن المواجهة."}],
            "entities": ["ريال مدريد", "أرسنال", "بيلينغهام"],
            "keywords": ["ريال مدريد", "أرسنال"],
            "category": "injury",
            "source_name": "ESPN",
            "source_url": item["link"],
        }

    def _fake_blogger_pub(title: str, html_content: str, **kwargs: Any) -> bool:
        out_meta = kwargs.get("out_meta")
        if isinstance(out_meta, dict):
            out_meta["url"] = "https://modaraj360.blogspot.com/2026/12/bellingham.html"
            out_meta["post_id"] = "9001"
        published_blogger.append({"title": title, "html": html_content})
        return True

    def _fake_render_png(html_str: str, out_path: Path) -> Path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(b"\x89PNG\r\n\x1a\n")
        return out_path

    def _fake_fb_pub(*, page_id: str, access_token: str, image_path: Path, caption: str, first_comment: str, **kwargs: Any) -> dict[str, Any]:
        published_fb.append({"caption": caption, "first_comment": first_comment, "page_id": page_id})
        return {"post_id": "fb_1", "comment_id": "c_1"}

    cache_path = tmp_path / "published_news.json"
    fb_cache_path = tmp_path / "published_facebook.json"
    res = run_news_publisher(
        cache_path=cache_path,
        fb_cache_path=fb_cache_path,
        assets_dir=tmp_path / "assets",
        env_vars={"GEMINI_API_KEY": "k", "BLOGGER_BLOG_ID": "1", "BLOGGER_ACCESS_TOKEN": "t", "FB_PAGE_ID": "p", "FB_PAGE_ACCESS_TOKEN": "ft"},
        feed_urls=["https://www.espn.com/espn/rss/soccer/news"],
        fetch_feed_fn=_fake_fetch_rss,
        rewrite_fn=_fake_rewrite,
        blogger_publish_fn=_fake_blogger_pub,
        render_png_fn=_fake_render_png,
        fb_publish_fn=_fake_fb_pub,
        now=datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc),
    )
    assert res["ok"] is True
    assert res["published_count"] == 1
    assert len(published_blogger) == 1
    assert len(published_fb) == 1
    assert "https://" not in published_fb[0]["caption"]
    assert "utm_source=facebook" in published_fb[0]["first_comment"]
    saved = json.loads(cache_path.read_text(encoding="utf-8"))
    assert len(saved["items"]) == 1
