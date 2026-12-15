# -*- coding: utf-8 -*-
"""Daily Matchday News & Schedule Hub HTML + @graph JSON-LD Generator."""

from __future__ import annotations

import hashlib
import html
from datetime import datetime, timezone
from typing import Any, Mapping, Sequence
from zoneinfo import ZoneInfo

from live_score.domain.blogger_post_layout import (
    DEFAULT_BLOG_URL,
    DEFAULT_TEAM_LOGO,
    build_article_json_ld,
    is_blogger_ads_enabled,
    render_ad_slot,
    render_aeo_answer_box,
    render_breadcrumb,
    render_editorial_hero,
    render_editorial_section,
    render_faq_accordion,
    resolve_discover_image,
    wrap_editorial_post,
)
from live_score.domain.seo_engine import inject_internal_links

DEFAULT_CINEMA_URL = "https://kora-stream-cinema.pages.dev"


def _format_cairo_riyadh(raw_kickoff: Any) -> str:
    try:
        dt = datetime.fromisoformat(str(raw_kickoff).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        cairo = dt.astimezone(ZoneInfo("Africa/Cairo")).strftime("%H:%M")
        ksa = dt.astimezone(ZoneInfo("Asia/Riyadh")).strftime("%H:%M")
        return f"{cairo} القاهرة | {ksa} مكة"
    except Exception:
        return str(raw_kickoff or "اليوم")


def compute_hub_hash(matches: Sequence[Mapping[str, Any]]) -> str:
    """Compute a deterministic content hash for today's matches (statuses, scores, links)."""
    canonical = [
        {
            "id": str(m.get("id") or ""),
            "status": str(m.get("status") or ""),
            "home_score": int(m.get("home_score") or 0),
            "away_score": int(m.get("away_score") or 0),
            "channel": str(m.get("channel") or ""),
            "article_url": str(m.get("article_url") or ""),
        }
        for m in matches
    ]
    canonical.sort(key=lambda x: x["id"])
    import json
    return hashlib.sha1(json.dumps(canonical, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def generate_matchday_hub(
    matches: Sequence[Mapping[str, Any]],
    *,
    date_str: str,
    blog_url: str = DEFAULT_BLOG_URL,
    cinema_url: str = DEFAULT_CINEMA_URL,
    inventory: Sequence[Mapping[str, Any]] = (),
    ads_enabled: bool | None = None,
) -> dict[str, Any]:
    """Generate the daily Matchday Hub HTML, title, slug, and 2026-compliant @graph JSON-LD."""
    show_ads = is_blogger_ads_enabled(ads_enabled)
    match_list = [dict(m) for m in matches]
    top_match = match_list[0] if match_list else {}
    top_home = str(top_match.get("home_team") or "أبرز القمم")
    top_away = str(top_match.get("away_team") or "مباريات اليوم")
    top_comp = str(top_match.get("competition") or "البطولات الكبرى")

    title = (
        f"مباريات اليوم مباشر {date_str}: جدول المواعيد والقنوات الناقلة ونتائج ماتشات اليوم — قمة {top_home} ضد {top_away}"
        if match_list
        else f"مباريات اليوم مباشر {date_str}: جدول مواعيد ونتائج المباريات والقنوات الناقلة | مدرج 360"
    )
    slug = f"{date_str}-todays-matches-schedule-news"
    hub_url = f"{blog_url.rstrip('/')}/{date_str[:4]}/{date_str[5:7]}/{slug}.html"
    published_iso = f"{date_str}T12:00:00+00:00"
    description = (
        f"مباريات اليوم مباشر {date_str} عبر مدرج 360: جدول مواعيد ونتائج ماتشات اليوم ({len(match_list)} مواجهة) أبرزها "
        f"{top_home} ضد {top_away} في {top_comp} بتوقيت القاهرة ومكة والمغرب مع القنوات الناقلة والمفتوحة."
    )

    sports_events = []
    for idx, m in enumerate(match_list, start=1):
        home = str(m.get("home_team") or "")
        away = str(m.get("away_team") or "")
        status = str(m.get("status") or "SCHEDULED")
        ev_status = (
            "https://schema.org/EventCompleted"
            if status == "FINISHED"
            else "https://schema.org/EventScheduled"
        )
        sports_events.append(
            {
                "@type": "ListItem",
                "position": idx,
                "item": {
                    "@type": "SportsEvent",
                    "name": f"{home} ضد {away} — {m.get('competition') or 'كرة القدم'}",
                    "startDate": str(m.get("kickoff_time") or published_iso),
                    "eventStatus": ev_status,
                    "location": {"@type": "Place", "name": str(m.get("venue") or "ملعب اللقاء")},
                    "competitor": [
                        {"@type": "SportsTeam", "name": home},
                        {"@type": "SportsTeam", "name": away},
                    ],
                    "url": str(m.get("article_url") or hub_url),
                },
            }
        )

    breadcrumbs = [
        ("الرئيسية", blog_url),
        ("مباريات اليوم", f"{blog_url.rstrip('/')}/search/label/مباريات%20اليوم"),
        (f"جدول {date_str}", hub_url),
    ]
    item_list_node = {
        "@type": "ItemList",
        "name": f"جدول مباريات اليوم {date_str}",
        "numberOfItems": len(sports_events),
        "itemListElement": sports_events,
    }
    schema_json = build_article_json_ld(
        headline=title,
        description=description,
        url=hub_url,
        published_iso=published_iso,
        modified_iso=datetime.now(timezone.utc).isoformat(),
        image_url=resolve_discover_image(str(top_match.get("hero_image") or "")),
        breadcrumb_items=breadcrumbs,
        extra_nodes=[item_list_node],
        blog_url=blog_url,
    )

    cards_html: list[str] = []
    rows_html: list[str] = []
    for idx, m in enumerate(match_list):
        m_id = html.escape(str(m.get("id") or ""))
        home = html.escape(str(m.get("home_team") or ""))
        away = html.escape(str(m.get("away_team") or ""))
        comp = html.escape(str(m.get("competition") or ""))
        channel = html.escape(str(m.get("channel") or "beIN SPORTS HD"))
        venue = html.escape(str(m.get("venue") or "ملعب اللقاء"))
        time_label = html.escape(_format_cairo_riyadh(m.get("kickoff_time")))
        status = str(m.get("status") or "SCHEDULED")
        if status in {"IN_PLAY", "HALFTIME", "FINISHED"}:
            center_badge = f"{int(m.get('home_score') or 0)} - {int(m.get('away_score') or 0)}"
            status_badge = "انتهت" if status == "FINISHED" else "مباشر الآن"
        else:
            center_badge = "VS"
            status_badge = "مرتقبة اليوم"

        home_logo = html.escape(str(m.get("home_logo") or DEFAULT_TEAM_LOGO), quote=True)
        away_logo = html.escape(str(m.get("away_logo") or DEFAULT_TEAM_LOGO), quote=True)
        target_link = html.escape(str(m.get("article_url") or f"{cinema_url.rstrip('/')}/match/{m_id}"), quote=True)

        cards_html.append(
            f'<article class="m360-hero-card" id="match-{m_id}" style="margin-bottom:12px;padding:16px;">'
            f'<div class="m360-hero-meta"><span class="m360-kicker">{comp} · {status_badge}</span><span>🕒 {time_label}</span></div>'
            f'<div class="m360-scoreboard">'
            f'<div class="m360-team-box"><img src="{home_logo}" alt="{home}" width="56" height="56" loading="lazy"/><span class="m360-team-name">{home}</span></div>'
            f'<div class="m360-score-pill" dir="ltr">{center_badge}</div>'
            f'<div class="m360-team-box"><img src="{away_logo}" alt="{away}" width="56" height="56" loading="lazy"/><span class="m360-team-name">{away}</span></div>'
            f'</div>'
            f'<div class="m360-match-facts"><span>📺 {channel}</span><span>🏟️ {venue}</span>'
            f'<a href="{target_link}" style="color:var(--m360-link);font-weight:800;text-decoration:none;">التغطية والتفاصيل ↗</a></div>'
            f'</article>'
        )
        rows_html.append(
            f"<tr><td><strong>{home} × {away}</strong></td><td>{comp}</td><td>{time_label}</td>"
            f'<td>{channel}</td><td><a href="{target_link}" style="color:var(--m360-link);font-weight:800;">التفاصيل</a></td></tr>'
        )

    faqs = [
        (
            f"ما هي أبرز مباريات اليوم مباشر {date_str} والقنوات الناقلة والمفتوحة؟",
            f"تتصدر مواجهة {top_home} ضد {top_away} في {top_comp} جدول مباريات اليوم، ضمن {len(match_list)} مواجهات منقولة عبر شبكة beIN SPORTS والقنوات الناقلة الرسمية.",
        ),
        (
            "كيف أتابع نتائج وتشكيلات ماتشات اليوم لحظة بلحظة؟",
            "يوفر موقع مدرج 360 تحديثاً فورياً للنتائج والأهداف والخط الزمني وجداول الترتيب المحدثة بتوقيت مصر والسعودية والمغرب.",
        ),
        (
            "كيف أتابع جدول مباريات الغد ونتائج مباريات الأمس على مدرج 360؟",
            "يمكنك استخدام مبدل الأيام في الصفحة الرئيسية لموقع مدرج 360 للانتقال فوراً بين نتائج مباريات الأمس، مباريات اليوم مباشر، وجدول مباريات الغد.",
        ),
    ]

    lead_html = (
        f"متابعة شاملة لجدول <strong>مباريات اليوم مباشر</strong> <strong>{html.escape(date_str)}</strong> عبر مدرج 360، "
        f"تشمل مواعيد ونتائج <strong>{len(match_list)} مواجهات</strong> (ماتش اليوم الساعة كام وتوقيت مقابلات اليوم بتوقيت القاهرة ومكة والمغرب) مع القنوات الناقلة والمفتوحة."
    )
    aeo_summary = (
        f"يضم جدول <strong>مباريات اليوم مباشر {html.escape(date_str)}</strong> على مدرج 360 "
        f"<strong>{len(match_list)}</strong> مواجهة، تتصدرها قمة <strong>{html.escape(top_home)}</strong> ضد "
        f"<strong>{html.escape(top_away)}</strong> في <strong>{html.escape(top_comp)}</strong>."
    )

    table_html = (
        '<div class="m360-table-wrap"><table class="m360-table">'
        '<thead><tr><th>المباراة</th><th>البطولة</th><th>التوقيت</th><th>القناة الناقلة</th><th>التغطية</th></tr></thead>'
        f'<tbody>{"".join(rows_html)}</tbody></table></div>'
    )
    analysis_html = (
        f"<p>تتجه أنظار الجماهير اليوم نحو قمة <strong>{html.escape(top_home)}</strong> ضد "
        f"<strong>{html.escape(top_away)}</strong> في منافسات <strong>{html.escape(top_comp)}</strong>، "
        "حيث يسعى كل فريق لحسم النقاط الثلاث وتعزيز موقعه في جدول الترتيب، كما يمكنكم متابعة جدول مباريات الغد ونتائج مباريات الأمس عبر مبدل الأيام في الصفحة الرئيسية لمدرج 360.</p>"
    )

    body_blocks = [
        render_breadcrumb(breadcrumbs),
        render_editorial_hero(
            kicker=f"دليل مباريات اليوم • {date_str}",
            title=title,
            lead_html=lead_html,
            published_iso=published_iso,
            meta_note=f"{len(match_list)} مباريات",
        ),
        render_aeo_answer_box(aeo_summary, label="📌 ملخص جدول اليوم"),
        render_ad_slot("post-top", ads_enabled=show_ads),
        render_editorial_section("بطاقات مواجهات اليوم", f'<div class="m360-grid">{"".join(cards_html)}</div>'),
        render_ad_slot("post-mid", ads_enabled=show_ads),
        render_editorial_section(f"الجدول السريع لمباريات اليوم ({len(match_list)} مباريات)", table_html),
        render_editorial_section("قراءة سريعة لأبرز مواجهات اليوم", analysis_html),
        render_faq_accordion(faqs, heading="❓ الأسئلة الشائعة حول مباريات اليوم"),
        render_ad_slot("post-bottom", ads_enabled=show_ads),
    ]

    content = wrap_editorial_post(schema_json=schema_json, body_blocks=body_blocks, include_scoped_css=True)
    content = inject_internal_links(
        content,
        inventory=inventory,
        entities=[top_home, top_away, top_comp, "مباريات اليوم"],
    )

    return {
        "title": title,
        "slug": slug,
        "content": content,
        "hub_hash": compute_hub_hash(match_list),
        "match_count": len(match_list),
        "entities": [top_home, top_away, top_comp],
    }
