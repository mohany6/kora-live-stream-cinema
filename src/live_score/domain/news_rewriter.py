# -*- coding: utf-8 -*-
"""Strictly $0 Free-Tier LLM Arabic Football News Rewriter (Gemini -> Groq -> CF Workers AI)."""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from typing import Any, Callable, Mapping

import requests


def resolve_free_llm_providers(env_vars: Mapping[str, str] | None = None) -> list[tuple[str, dict[str, str]]]:
    """Return ordered list of all configured $0 free-tier LLM providers."""
    env = env_vars if env_vars is not None else os.environ
    providers: list[tuple[str, dict[str, str]]] = []

    gemini = str(env.get("GEMINI_API_KEY") or "").strip()
    if gemini:
        providers.append(("gemini", {"api_key": gemini}))

    groq = str(env.get("GROQ_API_KEY") or "").strip()
    if groq:
        providers.append(("groq", {"api_key": groq}))

    cf_tok = str(env.get("CLOUDFLARE_API_TOKEN") or "").strip()
    cf_acc = str(env.get("CLOUDFLARE_ACCOUNT_ID") or "").strip()
    if cf_tok and cf_acc:
        providers.append(("cloudflare", {"api_token": cf_tok, "account_id": cf_acc}))

    return providers


def resolve_free_llm_provider(env_vars: Mapping[str, str] | None = None) -> tuple[str, dict[str, str]] | None:
    """Resolve the first configured $0 free-tier LLM provider."""
    providers = resolve_free_llm_providers(env_vars)
    return providers[0] if providers else None


def _build_rewrite_prompt(item: Mapping[str, Any], *, current_year: int | None = None) -> str:
    yr = current_year or datetime.now(timezone.utc).year
    return (
        "أنت محرر رياضي محترف في موقع مدرج 360. أعد صياغة الخبر الرياضي التالي إلى مقال عربي أصلي احترافي "
        "بأسلوب صحفي جذاب متوافق مع Google Discover وSEO، دون نسخ حرفي أو ترجمة آلية ركيكة.\n"
        f"- السنة الحالية هي {yr}: التزم بالسنة الحالية ولا تذكر سنوات قديمة مثل {yr - 2} أو {yr - 1} كأنها الحاضر.\n"
        "- استخدم عند وجود سند حقيقي في الخبر صيغ Google Discover القوية (مثل: رسمياً، مفاجأة، قرار حاسم، تشكيل، موعد) مع تجنب العناوين المضللة.\n"
        "- التزم بالأسماء العربية الدقيقة للأندية والنجوم والبطولات (مثل: ريال مدريد، برشلونة، ليفربول، الأهلي، الزمالك، الهلال، النصر، محمد صلاح، كريستيانو رونالدو، عمر مرموش، كيليان مبابي، دوري أبطال أوروبا، دوري روشن، الدوري المصري، كأس العالم 2026).\n"
        "- يُمنع منعاً باتاً استخدام عبارات البث المقرصن أو أسماء مواقع البث (مثل: بث مباشر مجاني، يلا شوت، كورة لايف، بدون تقطيع).\n"
        f"- العنوان الأصلي: {item.get('title', '')}\n"
        f"- الملخص: {item.get('summary', '')}\n"
        f"- التصنيف: {item.get('category', 'general')}\n"
        f"- المصدر: {item.get('source', 'وكالات رياضية')}\n\n"
        "أعد الرد بصيغة JSON صالحة فقط بهذه المفاتيح:\n"
        '{"title": "عنوان عربي جذاب 45-68 حرفاً يضم اسم النادي واللاعب", '
        '"slug": "YYYY-MM-DD-ascii-english-slug", '
        '"lead": "فقرة افتتاحية غنية بالكيانات العربية تشير إلى المصدر", '
        '"sections": [{"heading": "عنوان فرعي H2", "body": "فقرة تحليلية من 120+ كلمة"}, {"heading": "عنوان فرعي ثانٍ", "body": "فقرة تحليلية من 120+ كلمة"}], '
        '"faqs": [{"q": "سؤال شائع؟", "a": "إجابة واضحة"}], '
        '"entities": ["النادي", "اللاعب", "البطولة"], '
        '"keywords": ["كلمة مفتاحية 1", "كلمة مفتاحية 2"]}'
    )


def _has_stale_year_hallucination(parsed: Mapping[str, Any], item: Mapping[str, Any], *, current_year: int) -> bool:
    """Return True if LLM output injects stale years (e.g. 2024/2025) not present in the source item."""
    source_blob = f"{item.get('title', '')} {item.get('summary', '')}"
    title_and_lead = f"{parsed.get('title', '')} {parsed.get('lead', '')}"
    for stale_yr in (str(current_year - 2), str(current_year - 1)):
        if stale_yr in title_and_lead and stale_yr not in source_blob:
            return True
    return False


def _extract_json_object(raw_text: str) -> dict[str, Any] | None:
    text = (raw_text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE | re.DOTALL).strip()
    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else None
    except ValueError:
        m = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if not m:
            return None
        try:
            parsed2 = json.loads(m.group(0))
            return parsed2 if isinstance(parsed2, dict) else None
        except ValueError:
            return None


def _invoke_provider(
    provider: str,
    creds: Mapping[str, str],
    prompt: str,
    poster: Callable[..., Any],
    timeout: int,
) -> str:
    if provider == "gemini":
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={creds['api_key']}"
        resp = poster(
            url,
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.4},
            },
            timeout=timeout,
        )
        resp.raise_for_status()
        return str(resp.json()["candidates"][0]["content"]["parts"][0]["text"])

    if provider == "groq":
        custom_model = str(creds.get("model") or os.environ.get("GROQ_MODEL") or "").strip()
        groq_models = [custom_model] if custom_model else ["openai/gpt-oss-120b", "qwen/qwen3.8-27b", "openai/gpt-oss-20b"]
        last_exc: Exception | None = None
        for model_id in groq_models:
            try:
                resp = poster(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {creds['api_key']}", "Content-Type": "application/json"},
                    json={
                        "model": model_id,
                        "messages": [{"role": "user", "content": prompt}],
                        "response_format": {"type": "json_object"},
                        "temperature": 0.4,
                    },
                    timeout=timeout,
                )
                resp.raise_for_status()
                return str(resp.json()["choices"][0]["message"]["content"])
            except Exception as exc:
                last_exc = exc
                continue
        if last_exc is not None:
            raise last_exc
        raise RuntimeError("No Groq models succeeded.")

    acc = creds["account_id"]
    resp = poster(
        f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/@cf/meta/llama-3.1-8b-instruct",
        headers={"Authorization": f"Bearer {creds['api_token']}", "Content-Type": "application/json"},
        json={"messages": [{"role": "user", "content": prompt}]},
        timeout=timeout,
    )
    resp.raise_for_status()
    return str(resp.json()["result"]["response"])


def rewrite_news_to_arabic(
    item: Mapping[str, Any],
    *,
    env_vars: Mapping[str, str] | None = None,
    post_fn: Callable[..., Any] | None = None,
    timeout: int = 30,
) -> dict[str, Any] | None:
    """Rewrite an RSS item into an original Arabic news article, cascading across configured $0 LLMs."""
    providers = resolve_free_llm_providers(env_vars)
    if not providers:
        return None

    poster = post_fn or requests.post
    current_year = datetime.now(timezone.utc).year
    prompt = _build_rewrite_prompt(item, current_year=current_year)

    for provider, creds in providers:
        try:
            raw_text = _invoke_provider(provider, creds, prompt, poster, timeout)
        except Exception:
            continue
        parsed = _extract_json_object(raw_text)
        if not parsed or not parsed.get("title"):
            continue
        if _has_stale_year_hallucination(parsed, item, current_year=current_year):
            continue
        return {
            "title": str(parsed["title"]).strip(),
            "slug": str(parsed.get("slug") or "").strip(),
            "lead": str(parsed.get("lead") or "").strip(),
            "sections": list(parsed.get("sections") or []),
            "faqs": list(parsed.get("faqs") or []),
            "entities": list(parsed.get("entities") or []),
            "keywords": list(parsed.get("keywords") or []),
            "category": str(item.get("category") or "general"),
            "source_name": str(item.get("source") or "وكالات رياضية"),
            "source_url": str(item.get("link") or ""),
            "image_url": str(item.get("image_url") or ""),
            "provider": provider,
        }

    return None
