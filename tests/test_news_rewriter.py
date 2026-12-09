# -*- coding: utf-8 -*-
"""TDD tests for $0 Arabic News Rewriter (`news_rewriter.py`)."""

from __future__ import annotations

import json
from typing import Any

from live_score.domain.news_rewriter import resolve_free_llm_provider, rewrite_news_to_arabic


class _FakeResp:
    def __init__(self, payload: dict[str, Any], status_code: int = 200) -> None:
        self._payload = payload
        self.status_code = status_code

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self) -> dict[str, Any]:
        return self._payload


def test_resolve_free_llm_provider_prefers_gemini_then_groq_then_cf() -> None:
    assert resolve_free_llm_provider({"GEMINI_API_KEY": "g-key", "GROQ_API_KEY": "q-key"})[0] == "gemini"
    assert resolve_free_llm_provider({"GROQ_API_KEY": "q-key"})[0] == "groq"
    assert (
        resolve_free_llm_provider({"CLOUDFLARE_API_TOKEN": "cf-t", "CLOUDFLARE_ACCOUNT_ID": "cf-a"})[0]
        == "cloudflare"
    )
    assert resolve_free_llm_provider({}) is None


def test_rewrite_news_to_arabic_via_gemini_returns_structured_article() -> None:
    model_json = {
        "title": "إصابة بيلينغهام تربك حسابات ريال مدريد قبل قمة أرسنال في دوري أبطال أوروبا",
        "slug": "2026-12-09-bellingham-injury-real-madrid-arsenal",
        "lead": "كشفت تقارير إسبانية وإنجليزية عن تعرض نجم ريال مدريد لإصابة عضلية قبل مواجهة أرسنال.",
        "sections": [
            {"heading": "تفاصيل إصابة جود بيلينغهام ومدة الغياب", "body": "أوضحت الفحوصات الأولية..."},
            {"heading": "كيف يعوض أنشيلوتي غياب بيلينغهام أمام أرسنال؟", "body": "يدرس الجهاز الفني..."},
        ],
        "faqs": [
            {"q": "هل يغيب بيلينغهام عن مباراة أرسنال؟", "a": "تشير التقارير الأولية إلى غيابه المؤكد."},
        ],
        "entities": ["ريال مدريد", "أرسنال", "جود بيلينغهام"],
        "keywords": ["إصابة بيلينغهام", "ريال مدريد", "أرسنال"],
    }
    fake_gemini_resp = _FakeResp(
        {"candidates": [{"content": {"parts": [{"text": json.dumps(model_json, ensure_ascii=False)}]}}]}
    )

    def _fake_post(url: str, **kwargs: Any) -> _FakeResp:
        assert "generativelanguage.googleapis.com" in url
        return fake_gemini_resp

    item = {
        "title": "Bellingham ruled out with injury ahead of Arsenal clash",
        "link": "https://www.espn.com/soccer/story/123",
        "summary": "Midfielder suffered hamstring issue.",
        "source": "ESPN",
        "category": "injury",
    }
    res = rewrite_news_to_arabic(
        item,
        env_vars={"GEMINI_API_KEY": "test-key"},
        post_fn=_fake_post,
    )
    assert res is not None
    assert "ريال مدريد" in res["title"]
    assert res["source_name"] == "ESPN"
    assert res["source_url"] == "https://www.espn.com/soccer/story/123"
    assert len(res["sections"]) == 2


def test_rewrite_news_to_arabic_returns_none_without_llm_keys() -> None:
    item = {"title": "Test", "link": "https://example.com", "summary": "Test", "source": "BBC", "category": "general"}
    assert rewrite_news_to_arabic(item, env_vars={}) is None


def test_rewrite_news_to_arabic_cascades_to_groq_when_gemini_fails() -> None:
    model_json = {
        "title": "تحديث عاجل حول برشلونة وريال مدريد قبل قمة الدوري الإسباني",
        "slug": "2026-12-09-barca-real-update",
        "lead": "تطورات جديدة قبل اللقاء المرتقب.",
        "sections": [{"heading": "التفاصيل", "body": "نص تحليلي"}],
        "faqs": [],
        "entities": ["برشلونة", "ريال مدريد"],
        "keywords": ["برشلونة"],
    }
    calls: list[str] = []

    def _fake_post(url: str, **kwargs: Any) -> _FakeResp:
        calls.append(url)
        if "generativelanguage.googleapis.com" in url:
            return _FakeResp({"error": "bad key"}, status_code=401)
        assert "api.groq.com" in url
        return _FakeResp({"choices": [{"message": {"content": json.dumps(model_json, ensure_ascii=False)}}]})

    item = {"title": "Barca vs Real update", "link": "https://espn.com/1", "summary": "Update", "source": "ESPN", "category": "general"}
    res = rewrite_news_to_arabic(
        item,
        env_vars={"GEMINI_API_KEY": "bad", "GROQ_API_KEY": "good-groq"},
        post_fn=_fake_post,
    )
    assert res is not None
    assert res["provider"] == "groq"
    assert len(calls) == 2


def test_rewrite_news_to_arabic_retries_next_groq_model_on_404() -> None:
    model_json = {
        "title": "تحديث عاجل حول أرسنال قبل قمة دوري أبطال أوروبا",
        "slug": "2026-12-09-arsenal-ucl",
        "lead": "استعدادات مكثفة في ملعب الإمارات.",
        "sections": [{"heading": "التفاصيل", "body": "تفاصيل الخبر"}],
        "faqs": [],
        "entities": ["أرسنال"],
        "keywords": ["أرسنال"],
    }
    models_tried: list[str] = []

    def _fake_post(url: str, **kwargs: Any) -> _FakeResp:
        model_id = kwargs["json"]["model"]
        models_tried.append(model_id)
        if len(models_tried) == 1:
            return _FakeResp({"error": "model_not_found"}, status_code=404)
        return _FakeResp({"choices": [{"message": {"content": json.dumps(model_json, ensure_ascii=False)}}]})

    item = {"title": "Arsenal UCL update", "link": "https://espn.com/2", "summary": "Update", "source": "ESPN", "category": "general"}
    res = rewrite_news_to_arabic(item, env_vars={"GROQ_API_KEY": "good-groq"}, post_fn=_fake_post)
    assert res is not None
    assert res["provider"] == "groq"
    assert len(models_tried) == 2
