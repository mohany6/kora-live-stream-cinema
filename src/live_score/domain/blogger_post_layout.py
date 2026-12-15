# -*- coding: utf-8 -*-
"""Unified Arabic RTL Editorial Post Layout & 2026 SEO/Discover Schema System for Modaraj 360."""

from __future__ import annotations

import html
import json
import os
from typing import Any, Mapping, Sequence

DEFAULT_BLOG_URL = "https://modaraj360.blogspot.com"
DEFAULT_DISCOVER_HERO_IMAGE = (
    "https://images.unsplash.com/photo-1522778119026-d647f0596c20?w=1200&h=675&fit=crop&q=80"
)
DEFAULT_TEAM_LOGO = "https://cdn-icons-png.flaticon.com/512/53/53283.png"


def is_blogger_ads_enabled(explicit: bool | None = None) -> bool:
    """Return True only when Blogger ads are explicitly enabled (default False for clean indexing)."""
    if explicit is not None:
        return bool(explicit)
    raw = os.environ.get("BLOGGER_ADS_ENABLED", "false").strip().lower()
    return raw in {"1", "true", "yes", "on"}


def resolve_discover_image(raw_url: str | None) -> str:
    """Return a non-favicon, Discover-ready >=1200px image URL."""
    candidate = str(raw_url or "").strip()
    if not candidate or "favicon.ico" in candidate.lower():
        return DEFAULT_DISCOVER_HERO_IMAGE
    if not candidate.startswith(("https://", "http://")):
        return DEFAULT_DISCOVER_HERO_IMAGE
    return candidate


EDITORIAL_POST_CSS = """
.m360-article {
  --m360-bg: #0b1020;
  --m360-surface: #12182b;
  --m360-surface-alt: #18213a;
  --m360-text: #f8fafc;
  --m360-text-secondary: #cbd5e1;
  --m360-muted: #94a3b8;
  --m360-border: rgba(148, 163, 184, 0.22);
  --m360-accent: #f5b700;
  --m360-accent-ink: #070812;
  --m360-emerald: #10b981;
  --m360-emerald-text: #34d399;
  --m360-link: #38bdf8;
  direction: rtl;
  text-align: right;
  font-family: 'Cairo', 'Segoe UI', Tahoma, sans-serif;
  color: var(--m360-text);
  line-height: 1.85;
  max-width: 860px;
  margin: 0 auto;
}
body.light-theme .m360-article {
  --m360-bg: #f8fafc;
  --m360-surface: #ffffff;
  --m360-surface-alt: #f1f5f9;
  --m360-text: #0f172a;
  --m360-text-secondary: #334155;
  --m360-muted: #475569;
  --m360-border: rgba(15, 23, 42, 0.14);
  --m360-accent: #b45309;
  --m360-accent-ink: #ffffff;
  --m360-emerald: #047857;
  --m360-emerald-text: #047857;
  --m360-link: #0369a1;
}
.m360-breadcrumb {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: var(--m360-muted);
  margin-bottom: 16px;
}
.m360-breadcrumb a {
  color: var(--m360-link);
  text-decoration: none;
  font-weight: 700;
}
.m360-hero-card {
  background: linear-gradient(135deg, var(--m360-surface) 0%, var(--m360-surface-alt) 100%);
  border: 1px solid var(--m360-border);
  border-radius: 16px;
  padding: 20px;
  margin-bottom: 20px;
}
.m360-hero-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 14px;
  font-size: 13px;
  color: var(--m360-muted);
}
.m360-kicker {
  display: inline-block;
  background: var(--m360-accent);
  color: var(--m360-accent-ink);
  font-size: 12px;
  font-weight: 900;
  padding: 4px 12px;
  border-radius: 999px;
}
.m360-hero-media {
  margin: 0 0 14px 0;
  border-radius: 14px;
  overflow: hidden;
  border: 1px solid var(--m360-border);
  background: var(--m360-surface-alt);
}
.m360-hero-media img {
  display: block;
  width: 100%;
  height: auto;
  aspect-ratio: 16 / 9;
  object-fit: cover;
}
.m360-scoreboard {
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
  gap: 14px;
  text-align: center;
  margin: 10px 0 14px;
}
.m360-team-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}
.m360-team-box img {
  width: 56px;
  height: 56px;
  object-fit: contain;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.08);
  padding: 6px;
}
.m360-team-name {
  font-size: 18px;
  font-weight: 900;
  color: var(--m360-text);
}
.m360-score-pill {
  background: var(--m360-emerald);
  color: #ffffff;
  font-weight: 900;
  font-size: 20px;
  padding: 8px 18px;
  border-radius: 12px;
  min-width: 84px;
}
.m360-match-facts {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 12px;
  font-size: 13px;
  color: var(--m360-text-secondary);
  border-top: 1px solid var(--m360-border);
  padding-top: 12px;
}
.aeo-answer-box {
  background: var(--m360-surface);
  border: 1px solid var(--m360-border);
  border-right: 4px solid var(--m360-emerald);
  border-radius: 12px;
  padding: 16px 18px;
  margin: 18px 0 22px;
}
.aeo-answer-label {
  font-size: 12px;
  font-weight: 900;
  color: var(--m360-emerald-text);
  margin-bottom: 6px;
}
.aeo-answer-box p {
  margin: 0;
  font-size: 15px;
  color: var(--m360-text);
}
.m360-section {
  background: var(--m360-surface);
  border: 1px solid var(--m360-border);
  border-radius: 14px;
  padding: 20px;
  margin: 20px 0;
}
.m360-section h2,
.m360-section h3 {
  margin: 0 0 12px 0;
  color: var(--m360-text);
  font-weight: 900;
  font-size: 19px;
  border-bottom: 2px solid var(--m360-border);
  padding-bottom: 8px;
}
.m360-section h4 {
  margin: 16px 0 8px;
  font-size: 16px;
  font-weight: 800;
  color: var(--m360-text);
}
.m360-section p {
  margin: 0 0 12px 0;
  font-size: 15px;
  color: var(--m360-text-secondary);
}
.m360-table-wrap {
  overflow-x: auto;
  margin: 14px 0;
  border: 1px solid var(--m360-border);
  border-radius: 12px;
}
.m360-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14px;
  min-width: 480px;
  background: var(--m360-surface);
}
.m360-table th {
  background: var(--m360-surface-alt);
  color: var(--m360-accent);
  text-align: right;
  padding: 10px 12px;
  font-weight: 800;
}
.m360-table td {
  padding: 10px 12px;
  border-top: 1px solid var(--m360-border);
  color: var(--m360-text-secondary);
}
.m360-cta-wrap {
  text-align: center;
  margin: 22px 0;
}
.m360-cta-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  background: #047857;
  color: #ffffff !important;
  text-decoration: none;
  padding: 13px 28px;
  font-size: 15px;
  font-weight: 800;
  border-radius: 12px;
}
.m360-faq {
  margin: 24px 0;
}
.m360-faq h2 {
  font-size: 19px;
  font-weight: 900;
  color: var(--m360-text);
  margin: 0 0 12px 0;
}
.m360-faq details {
  background: var(--m360-surface);
  border: 1px solid var(--m360-border);
  border-radius: 12px;
  padding: 12px 16px;
  margin-bottom: 10px;
}
.m360-faq summary {
  cursor: pointer;
  font-weight: 800;
  font-size: 15px;
  color: var(--m360-text);
}
.m360-faq details p {
  margin: 10px 0 0 0;
  font-size: 14px;
  color: var(--m360-text-secondary);
}
.m360-related,
.m360-internal-links {
  background: var(--m360-surface);
  border: 1px solid var(--m360-border);
  border-right: 4px solid var(--m360-emerald);
  border-radius: 12px;
  padding: 16px 18px;
  margin: 22px 0;
}
.m360-related h3,
.m360-internal-links h3 {
  margin: 0 0 10px 0;
  font-size: 16px;
  font-weight: 900;
  color: var(--m360-text);
}
.m360-related ul,
.m360-internal-links ul {
  margin: 0;
  padding-right: 18px;
  list-style: disc;
}
.m360-related li,
.m360-internal-links li {
  margin-bottom: 8px;
}
.m360-related a,
.m360-internal-links a {
  color: var(--m360-link);
  font-weight: 700;
  text-decoration: none;
}
.m360-ad-slot {
  display: none;
  margin: 20px auto;
  padding: 12px;
  border: 1px dashed var(--m360-border);
  border-radius: 12px;
  text-align: center;
  background: var(--m360-surface-alt);
}
.m360-ad-slot.is-active {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}
.m360-ad-slot--post-top { min-height: 90px; }
.m360-ad-slot--post-mid { min-height: 250px; }
.m360-ad-slot--post-bottom { min-height: 250px; }
.m360-ad-label {
  font-size: 11px;
  color: var(--m360-muted);
  font-weight: 700;
  margin-bottom: 6px;
}
@media (max-width: 600px) {
  .m360-scoreboard { grid-template-columns: 1fr; gap: 10px; }
  .m360-hero-card, .m360-section { padding: 16px; }
}
""".strip()


def render_breadcrumb(items: Sequence[tuple[str, str]]) -> str:
    """Render an accessible RTL breadcrumb matching BreadcrumbList JSON-LD."""
    if not items:
        return ""
    parts: list[str] = []
    last_idx = len(items) - 1
    for idx, (label, url) in enumerate(items):
        label_esc = html.escape(str(label or "").strip())
        if idx < last_idx and url:
            parts.append(f'<a href="{html.escape(url, quote=True)}">{label_esc}</a>')
            parts.append('<span aria-hidden="true">›</span>')
        else:
            parts.append(f'<span aria-current="page">{label_esc}</span>')
    return f'<nav aria-label="مسار التنقل" class="m360-breadcrumb">{"".join(parts)}</nav>'


def render_editorial_hero(
    *,
    kicker: str,
    title: str,
    lead_html: str,
    image_url: str = "",
    published_iso: str = "",
    meta_note: str = "",
) -> str:
    """Render a Discover-ready 16:9 editorial hero card with explicit 1200x675 image."""
    hero_img = resolve_discover_image(image_url)
    title_esc = html.escape(title, quote=True)
    time_html = (
        f'<time datetime="{html.escape(published_iso, quote=True)}">{html.escape(published_iso[:10])}</time>'
        if published_iso
        else ""
    )
    note_html = f"<span>{html.escape(meta_note)}</span>" if meta_note else ""
    return (
        '<header class="m360-hero-card">\n'
        '  <div class="m360-hero-meta">\n'
        f'    <span class="m360-kicker">{html.escape(kicker)}</span>\n'
        f"    <div>{time_html} {note_html}</div>\n"
        "  </div>\n"
        '  <figure class="m360-hero-media">\n'
        f'    <img src="{html.escape(hero_img, quote=True)}" alt="{title_esc}" '
        'width="1200" height="675" loading="eager" fetchpriority="high" decoding="async"/>\n'
        "  </figure>\n"
        f'  <p style="margin:0;font-size:16px;font-weight:700;color:var(--m360-text);">{lead_html}</p>\n'
        "</header>"
    )


def render_match_scoreboard_hero(
    *,
    home: str,
    away: str,
    competition: str,
    display_time: str,
    venue: str = "",
    channel: str = "",
    home_logo: str = "",
    away_logo: str = "",
    center_label: str = "VS",
    status_badge: str = "",
) -> str:
    """Render an editorial match scoreboard hero with explicit 56x56 team crests."""
    h_logo = html.escape(home_logo or DEFAULT_TEAM_LOGO, quote=True)
    a_logo = html.escape(away_logo or DEFAULT_TEAM_LOGO, quote=True)
    home_esc = html.escape(home)
    away_esc = html.escape(away)
    comp_esc = html.escape(competition)
    facts: list[str] = [f"⏰ {html.escape(display_time)}"]
    if channel:
        facts.append(f"📺 {html.escape(channel)}")
    if venue:
        facts.append(f"🏟️ {html.escape(venue)}")
    badge_html = (
        f'<span style="font-size:12px;font-weight:800;color:var(--m360-emerald-text);">{html.escape(status_badge)}</span>'
        if status_badge
        else ""
    )
    return (
        '<header class="m360-hero-card">\n'
        '  <div class="m360-hero-meta">\n'
        f'    <span class="m360-kicker">🏆 {comp_esc}</span>\n'
        f"    {badge_html}\n"
        "  </div>\n"
        '  <div class="m360-scoreboard">\n'
        f'    <div class="m360-team-box"><img src="{h_logo}" alt="{home_esc}" width="56" height="56" loading="eager" decoding="async"/><span class="m360-team-name">{home_esc}</span></div>\n'
        f'    <div class="m360-score-pill" dir="ltr">{html.escape(center_label)}</div>\n'
        f'    <div class="m360-team-box"><img src="{a_logo}" alt="{away_esc}" width="56" height="56" loading="eager" decoding="async"/><span class="m360-team-name">{away_esc}</span></div>\n'
        "  </div>\n"
        f'  <div class="m360-match-facts">{" ".join(f"<span>{f}</span>" for f in facts)}</div>\n'
        "</header>"
    )


def render_aeo_answer_box(summary_html: str, label: str = "📌 الملخص السريع") -> str:
    """Render a concise speakable summary box for Google Search & AI Overviews."""
    return (
        '<section class="aeo-answer-box">\n'
        f'  <div class="aeo-answer-label">{html.escape(label)}</div>\n'
        f"  <p>{summary_html}</p>\n"
        "</section>"
    )


def render_ad_slot(slot_name: str, *, ads_enabled: bool = False) -> str:
    """Render a reserved editorial ad slot (completely omitted when ads_enabled=False)."""
    if not ads_enabled:
        return ""
    safe_slot = html.escape(slot_name, quote=True)
    return (
        f'<aside class="m360-ad-slot m360-ad-slot--{safe_slot} is-active" '
        f'data-m360-ad-slot="{safe_slot}" aria-label="إعلان">\n'
        '  <span class="m360-ad-label">إعلان</span>\n'
        f'  <div class="m360-ad-inner" id="m360-ad-{safe_slot}"></div>\n'
        "</aside>"
    )


def render_editorial_section(heading: str, body_html: str, *, section_id: str = "") -> str:
    """Render a clean semantic editorial section with H2."""
    id_attr = f' id="{html.escape(section_id, quote=True)}"' if section_id else ""
    return (
        f'<section class="m360-section"{id_attr}>\n'
        f"  <h2>{html.escape(heading)}</h2>\n"
        f"  {body_html}\n"
        "</section>"
    )


def render_faq_accordion(faqs: Sequence[tuple[str, str]], heading: str = "❓ الأسئلة الشائعة") -> str:
    """Render a visible collapsible FAQ section for readers and GEO."""
    items = [(str(q).strip(), str(a).strip()) for q, a in faqs if str(q).strip() and str(a).strip()]
    if not items:
        return ""
    details_html = "\n".join(
        f"  <details>\n    <summary>{html.escape(q)}</summary>\n    <p>{html.escape(a)}</p>\n  </details>"
        for q, a in items
    )
    return f'<section class="m360-faq">\n  <h2>{html.escape(heading)}</h2>\n{details_html}\n</section>'


def render_related_articles_box(
    links: Sequence[Mapping[str, Any]],
    *,
    heading: str = "📌 روابط وتغطيات ذات صلة على مدرج 360",
) -> str:
    """Render theme-adaptive internal links grid."""
    valid = [
        item
        for item in links
        if isinstance(item, Mapping)
        and str(item.get("title") or "").strip()
        and str(item.get("url") or "").strip().startswith(("https://", "http://"))
    ]
    if not valid:
        return ""
    lis = "\n".join(
        f'    <li><a href="{html.escape(str(item["url"]), quote=True)}">🔗 {html.escape(str(item["title"]))}</a></li>'
        for item in valid
    )
    return (
        '<nav aria-label="روابط ذات صلة" class="m360-related">\n'
        f"  <h3>{html.escape(heading)}</h3>\n"
        f"  <ul>\n{lis}\n  </ul>\n"
        "</nav>"
    )


def build_article_json_ld(
    *,
    headline: str,
    description: str,
    url: str,
    published_iso: str,
    modified_iso: str = "",
    image_url: str = "",
    breadcrumb_items: Sequence[tuple[str, str]] = (),
    extra_nodes: Sequence[dict[str, Any]] = (),
    blog_url: str = DEFAULT_BLOG_URL,
) -> str:
    """Build 2026-compliant @graph JSON-LD (NewsArticle + BreadcrumbList + optional domain nodes)."""
    hero_img = resolve_discover_image(image_url)
    news_node: dict[str, Any] = {
        "@type": "NewsArticle",
        "headline": headline,
        "description": description,
        "datePublished": published_iso,
        "dateModified": modified_iso or published_iso,
        "inLanguage": "ar",
        "image": [hero_img],
        "author": {"@type": "Organization", "name": "مدرج 360", "url": blog_url},
        "publisher": {"@type": "Organization", "name": "مدرج 360", "url": blog_url},
        "mainEntityOfPage": url or blog_url,
        "speakable": {
            "@type": "SpeakableSpecification",
            "cssSelector": [".post-title", ".aeo-answer-box"],
        },
    }
    graph: list[dict[str, Any]] = [news_node]
    if breadcrumb_items:
        graph.append(
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": idx,
                        "name": name,
                        "item": item_url or blog_url,
                    }
                    for idx, (name, item_url) in enumerate(breadcrumb_items, start=1)
                ],
            }
        )
    for node in extra_nodes:
        if isinstance(node, dict):
            graph.append(node)
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")


def wrap_editorial_post(
    *,
    schema_json: str,
    body_blocks: Sequence[str],
    include_scoped_css: bool = True,
) -> str:
    """Wrap editorial blocks with JSON-LD and optional scoped CSS."""
    css_block = f"<style>{EDITORIAL_POST_CSS}</style>\n" if include_scoped_css else ""
    joined = "\n".join(b for b in body_blocks if b and b.strip())
    return (
        f'<script type="application/ld+json">{schema_json}</script>\n'
        f"{css_block}"
        f'<div class="m360-article" dir="rtl">\n{joined}\n</div>'
    )
