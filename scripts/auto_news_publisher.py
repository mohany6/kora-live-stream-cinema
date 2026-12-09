# -*- coding: utf-8 -*-
"""Automated Breaking Football News RSS -> Arabic Blogger & Facebook Publisher."""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from live_score.domain.facebook_poster import build_breaking_news_poster_html, render_poster_png
from live_score.domain.facebook_seo import build_utm_url, enforce_post_pacing, optimize_facebook_caption, score_facebook_seo
from live_score.domain.news_aggregator import fetch_rss_feeds, select_top_news_candidates
from live_score.domain.news_rewriter import resolve_free_llm_provider, rewrite_news_to_arabic
from live_score.domain.seo_engine import (
    collect_site_link_inventory,
    inject_internal_links,
    load_seo_feedback,
    score_article_seo,
)
from scripts.auto_blogger_publisher import _get_setting, load_env_vars, publish_article_via_blogger_api
from scripts.auto_facebook_publisher import FB_ASSETS_DIR, FB_CACHE_PATH, load_fb_cache, publish_photo_with_first_comment, save_fb_cache

NEWS_CACHE_PATH = ROOT / "data" / "published_news.json"
DEFAULT_BLOG_URL = "https://modaraj360.blogspot.com"
MAX_DAILY_NEWS = 5


def load_news_cache(path: Path = NEWS_CACHE_PATH) -> dict[str, Any]:
    if not path.exists():
        return {"items": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("items"), dict):
            return data
    except (OSError, ValueError, TypeError):
        pass
    return {"items": {}}


def save_news_cache(data: Mapping[str, Any], path: Path = NEWS_CACHE_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def _load_todays_matches(matches_path: Path = ROOT / "data" / "matches.json") -> list[dict[str, Any]]:
    if not matches_path.exists():
        return []
    try:
        raw = json.loads(matches_path.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            return [m for m in raw if isinstance(m, dict)]
        if isinstance(raw, dict) and isinstance(raw.get("matches"), list):
            return [m for m in raw["matches"] if isinstance(m, dict)]
    except (OSError, ValueError, TypeError):
        pass
    return []


def render_news_article_html(
    article: Mapping[str, Any],
    *,
    published_iso: str,
    hero_image_url: str = "",
    inventory: Sequence[Mapping[str, Any]] = (),
) -> str:
    """Render an Arabic breaking-news Blogger post with NewsArticle + FAQPage JSON-LD."""
    title = str(article.get("title") or "").strip()
    lead = str(article.get("lead") or "").strip()
    source_name = str(article.get("source_name") or "وكالات رياضية").strip()
    source_url = str(article.get("source_url") or "").strip()
    img = (hero_image_url or str(article.get("image_url") or "") or f"{DEFAULT_BLOG_URL}/favicon.ico").strip()

    faqs = [f for f in (article.get("faqs") or []) if isinstance(f, Mapping) and f.get("q") and f.get("a")]
    graph: list[dict[str, Any]] = [
        {
            "@type": "NewsArticle",
            "headline": title,
            "datePublished": published_iso,
            "dateModified": published_iso,
            "inLanguage": "ar",
            "image": [img],
            "author": {"@type": "Organization", "name": "مدرج 360"},
            "publisher": {"@type": "Organization", "name": "مدرج 360", "url": DEFAULT_BLOG_URL},
        }
    ]
    if faqs:
        graph.append(
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": str(f["q"]),
                        "acceptedAnswer": {"@type": "Answer", "text": str(f["a"])},
                    }
                    for f in faqs
                ],
            }
        )

    schema_json = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")
    sections_html = "\n".join(
        f'  <h2 style="color:#0f172a;font-size:20px;margin:22px 0 10px;">{html.escape(str(sec.get("heading") or ""))}</h2>\n'
        f'  <p style="font-size:16px;line-height:1.9;color:#1e293b;">{html.escape(str(sec.get("body") or ""))}</p>'
        for sec in (article.get("sections") or [])
        if isinstance(sec, Mapping)
    )
    faq_html = "\n".join(
        f'  <details style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:12px;margin-bottom:10px;" open>'
        f'<summary style="font-weight:800;cursor:pointer;">{html.escape(str(f["q"]))}</summary>'
        f'<p style="margin:8px 0 0;color:#334155;">{html.escape(str(f["a"]))}</p></details>'
        for f in faqs
    )
    source_link_html = (
        f'<a href="{html.escape(source_url, quote=True)}" target="_blank" rel="nofollow noopener">{html.escape(source_name)}</a>'
        if source_url
        else html.escape(source_name)
    )

    body = (
        f'<script type="application/ld+json">{schema_json}</script>\n'
        f'<article dir="rtl" style="font-family:Cairo,Tahoma,sans-serif;line-height:1.85;color:#0f172a;">\n'
        f'  <div style="margin-bottom:18px;"><img src="{html.escape(img, quote=True)}" alt="{html.escape(title, quote=True)}" '
        f'width="1200" height="675" style="width:100%;height:auto;border-radius:14px;object-fit:cover;"/></div>\n'
        f'  <p style="font-size:17px;font-weight:700;color:#0f172a;">{html.escape(lead)}</p>\n'
        f'  <p style="font-size:13px;color:#64748b;">المصدر: {source_link_html}</p>\n'
        f"{sections_html}\n"
        f'  <h3 style="margin:24px 0 12px;font-size:18px;color:#0f172a;">الأسئلة الشائعة</h3>\n'
        f"{faq_html}\n"
        f"</article>"
    )
    return inject_internal_links(
        body,
        inventory=inventory,
        entities=[str(e) for e in (article.get("entities") or [])],
    )


def run_news_publisher(
    *,
    limit: int = MAX_DAILY_NEWS,
    cache_path: Path = NEWS_CACHE_PATH,
    fb_cache_path: Path = FB_CACHE_PATH,
    assets_dir: Path = FB_ASSETS_DIR,
    env_vars: Mapping[str, str] | None = None,
    feed_urls: Sequence[str] | None = None,
    dry_run: bool = False,
    soft_fail: bool = False,
    now: datetime | None = None,
    fetch_feed_fn: Callable[[str], str] | None = None,
    rewrite_fn: Callable[..., dict[str, Any] | None] | None = None,
    blogger_publish_fn: Callable[..., bool | None] | None = None,
    render_png_fn: Callable[[str, Path], Path] | None = None,
    fb_publish_fn: Callable[..., dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Poll sports RSS feeds, rewrite to original Arabic, score SEO, and publish to Blogger + Facebook."""
    resolved_env = dict(env_vars) if env_vars is not None else {**load_env_vars(), **os.environ}
    current_now = now or datetime.now(timezone.utc)
    if current_now.tzinfo is None:
        current_now = current_now.replace(tzinfo=timezone.utc)
    today_str = current_now.strftime("%Y-%m-%d")

    if rewrite_fn is None and resolve_free_llm_provider(resolved_env) is None:
        msg = "No free LLM key configured (GEMINI_API_KEY / GROQ_API_KEY / CLOUDFLARE_API_TOKEN); skipping RSS Arabic rewrite."
        if soft_fail or dry_run:
            print(f"::warning title=News Publisher Skipped::{msg}")
            return {"ok": True, "published_count": 0, "reason": "missing_llm_key", "items": []}
        raise RuntimeError(msg)

    raw_feeds = _get_setting("NEWS_RSS_FEEDS", resolved_env)
    feeds = list(feed_urls) if feed_urls else ([u.strip() for u in raw_feeds.split(",") if u.strip()] or None)
    rss_items = fetch_rss_feeds(feeds, fetch_fn=fetch_feed_fn)
    if not rss_items:
        return {"ok": True, "published_count": 0, "reason": "no_rss_items", "items": []}

    news_cache = load_news_cache(cache_path)
    items_map = news_cache.setdefault("items", {})
    today_count = sum(1 for v in items_map.values() if isinstance(v, Mapping) and v.get("date") == today_str)
    remaining_cap = max(0, min(int(limit), MAX_DAILY_NEWS) - today_count)
    if remaining_cap <= 0:
        return {"ok": True, "published_count": 0, "reason": "daily_cap_reached", "items": []}

    todays_matches = _load_todays_matches()
    candidates = select_top_news_candidates(
        rss_items,
        todays_matches=todays_matches,
        published_fingerprints=set(items_map.keys()),
        limit=remaining_cap,
    )

    inventory = collect_site_link_inventory(ROOT / "data")
    seo_feedback = load_seo_feedback()
    rewriter = rewrite_fn or (lambda it: rewrite_news_to_arabic(it, env_vars=resolved_env))
    blogger_pub = blogger_publish_fn or publish_article_via_blogger_api
    png_renderer = render_png_fn or render_poster_png
    fb_pub = fb_publish_fn or publish_photo_with_first_comment

    fb_cache = load_fb_cache(fb_cache_path)
    fb_posts = fb_cache.setdefault("posts", {})

    published_results: list[dict[str, Any]] = []
    for cand in candidates:
        rewritten = rewriter(cand)
        if not rewritten:
            continue

        slug = rewritten.get("slug") or f"{today_str}-news-{cand['fingerprint'][:8]}"
        html_doc = render_news_article_html(
            rewritten,
            published_iso=current_now.isoformat(),
            inventory=inventory,
        )
        seo_res = score_article_seo(
            title=rewritten["title"],
            slug=slug,
            html_content=html_doc,
            entities=rewritten.get("entities") or [],
            seo_feedback=seo_feedback,
            min_words=120,
        )
        if seo_res["critical_failures"]:
            continue

        out_meta: dict[str, Any] = {}
        blogger_ok = False
        if not dry_run:
            blogger_ok = bool(
                blogger_pub(
                    rewritten["title"],
                    html_doc,
                    labels=["أخبار الكرة", str(rewritten.get("category") or "general")],
                    out_meta=out_meta,
                    slug=slug,
                )
            )
        article_url = str(out_meta.get("url") or DEFAULT_BLOG_URL)

        fb_allowed, _ = enforce_post_pacing(
            fb_posts,
            kind="news",
            date_str=today_str,
            now=current_now,
            min_spacing_minutes=45,
            daily_cap=MAX_DAILY_NEWS,
        )
        fb_caption = optimize_facebook_caption(
            f"{rewritten['title']}\n\n{rewritten['lead']}",
            entities=rewritten.get("entities") or [],
            cta_question="ما رأيك في هذا التطور؟ شاركنا توقعك في التعليقات!",
            hashtags=[*(rewritten.get("keywords") or []), "مدرج_360", "أخبار_الكرة"],
        )
        utm_link = build_utm_url(article_url, campaign=f"news_{today_str.replace('-', '')}")
        first_comment = f"📌 اقرأ التفاصيل الكاملة والتقرير المحدث عبر مدرج 360:\n🔗 {utm_link}"
        fb_seo = score_facebook_seo(
            fb_caption,
            entities=rewritten.get("entities") or [],
            first_comment=first_comment,
        )

        fb_published = False
        if fb_allowed and fb_seo["passed"] and not dry_run:
            page_id = _get_setting("FB_PAGE_ID", resolved_env)
            fb_token = _get_setting("FB_PAGE_ACCESS_TOKEN", resolved_env)
            if page_id and fb_token:
                try:
                    poster_html = build_breaking_news_poster_html(
                        title=rewritten["title"],
                        category=str(rewritten.get("category") or "general"),
                        source_name=str(rewritten.get("source_name") or "مدرج 360"),
                        entities=rewritten.get("entities") or [],
                        date_label=today_str,
                    )
                    png_path = png_renderer(poster_html, assets_dir / f"news_{cand['fingerprint']}.png")
                    fb_res = fb_pub(
                        page_id=page_id,
                        access_token=fb_token,
                        image_path=png_path,
                        caption=fb_caption,
                        first_comment=first_comment,
                    )
                    fb_posts[f"news:{cand['fingerprint']}"] = {
                        "kind": "news",
                        "post_id": str((fb_res or {}).get("post_id") or ""),
                        "date": today_str,
                        "published_at": current_now.isoformat(),
                        "seo_score": fb_seo["score"],
                    }
                    save_fb_cache(fb_cache, fb_cache_path)
                    fb_published = True
                except Exception as exc:
                    if not soft_fail:
                        raise
                    print(f"::warning title=Facebook News Post Failed::{exc}")

        if not dry_run:
            items_map[cand["fingerprint"]] = {
                "title": rewritten["title"],
                "url": article_url,
                "post_id": out_meta.get("post_id"),
                "date": today_str,
                "category": rewritten.get("category"),
                "keywords": rewritten.get("keywords") or [],
                "seo_score": seo_res["score"],
                "blogger_published": blogger_ok,
                "facebook_published": fb_published,
                "published_at": current_now.isoformat(),
            }
            save_news_cache(news_cache, cache_path)

        published_results.append(
            {
                "fingerprint": cand["fingerprint"],
                "title": rewritten["title"],
                "seo_score": seo_res["score"],
                "fb_seo_score": fb_seo["score"],
                "blogger_published": blogger_ok,
                "facebook_published": fb_published,
            }
        )

    return {"ok": True, "published_count": len(published_results), "items": published_results}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Automated RSS Breaking News -> Arabic Blogger & Facebook Publisher.")
    parser.add_argument("--limit", type=int, default=MAX_DAILY_NEWS)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--soft-fail", action="store_true")
    args = parser.parse_args(argv)
    res = run_news_publisher(limit=args.limit, dry_run=args.dry_run, soft_fail=args.soft_fail)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
