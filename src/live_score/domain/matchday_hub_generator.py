# -*- coding: utf-8 -*-
"""Daily Matchday News & Schedule Hub HTML + @graph JSON-LD Generator."""

from __future__ import annotations

import hashlib
import html
import json
from datetime import datetime, timezone
from typing import Any, Mapping, Sequence
from zoneinfo import ZoneInfo

from live_score.domain.seo_engine import inject_internal_links

DEFAULT_BLOG_URL = "https://modaraj360.blogspot.com"
DEFAULT_CINEMA_URL = "https://kora-stream-cinema.pages.dev"

_HUB_CSS = """<style>
  .m360-ucl-wrap { direction: rtl; font-family: 'Cairo', 'Segoe UI', Tahoma, sans-serif; color: #F8FAFC; background: #070812; border-radius: 18px; padding: 20px; border: 1px solid rgba(245, 183, 0, 0.24); line-height: 1.75; }
  .m360-ucl-hero { background: linear-gradient(135deg, #121528 0%, #1A1F38 60%, rgba(124, 58, 237, 0.28) 100%); border: 1.5px solid #F5B700; border-radius: 16px; padding: 20px; margin-bottom: 20px; }
  .m360-ucl-kicker { display: inline-block; background: #E11D48; color: #FFFFFF; font-size: 13px; font-weight: 800; padding: 4px 12px; border-radius: 999px; margin-bottom: 10px; }
  .m360-ucl-hero h2 { color: #FFFFFF; font-size: 24px; font-weight: 900; margin: 0 0 10px; line-height: 1.35; }
  .m360-ucl-hero p { color: #CBD5E1; margin: 0 0 14px; font-size: 15px; }
  .m360-ucl-sec-title { color: #F5B700; font-size: 20px; font-weight: 900; margin: 24px 0 12px; padding-right: 12px; border-right: 4px solid #E11D48; }
  .m360-ucl-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(270px, 1fr)); gap: 14px; }
  .m360-ucl-card { background: #121528; border: 1px solid rgba(148, 163, 184, 0.22); border-radius: 14px; padding: 15px; display: flex; flex-direction: column; gap: 12px; }
  .m360-ucl-card--hero { border: 1.5px solid #F5B700; background: linear-gradient(135deg, #121528, #1A1F38); }
  .m360-ucl-card__top { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; font-size: 12.5px; }
  .m360-badge { padding: 3px 10px; border-radius: 999px; font-weight: 800; font-size: 12px; background: rgba(245, 183, 0, 0.2); color: #F5B700; border: 1px solid rgba(245, 183, 0, 0.5); }
  .m360-ucl-teams { display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 10px; text-align: center; }
  .m360-ucl-team img { width: 46px; height: 46px; object-fit: contain; border-radius: 50%; background: rgba(255,255,255,0.06); padding: 4px; }
  .m360-ucl-team span { display: block; font-weight: 800; font-size: 14px; color: #FFFFFF; margin-top: 4px; }
  .m360-ucl-vs { font-weight: 900; font-size: 14px; color: #070812; background: #F5B700; padding: 4px 10px; border-radius: 8px; }
  .m360-ucl-meta { display: flex; justify-content: space-between; font-size: 12px; color: #94A3B8; border-top: 1px solid rgba(148,163,184,0.14); padding-top: 8px; }
  .m360-ucl-table-wrap { overflow-x: auto; margin: 14px 0 20px; border-radius: 12px; border: 1px solid rgba(148, 163, 184, 0.2); }
  .m360-ucl-table { width: 100%; border-collapse: collapse; font-size: 13.5px; background: #121528; min-width: 520px; }
  .m360-ucl-table th { background: #1A1F38; color: #F5B700; text-align: right; padding: 10px 12px; font-weight: 800; }
  .m360-ucl-table td { padding: 10px 12px; border-top: 1px solid rgba(148, 163, 184, 0.14); color: #E2E8F0; }
  .m360-ucl-faq-item { background: #121528; border: 1px solid rgba(148, 163, 184, 0.2); border-radius: 12px; padding: 12px 16px; margin-bottom: 10px; }
  .m360-ucl-faq-item summary { font-weight: 800; color: #FFFFFF; cursor: pointer; }
  .m360-ucl-faq-item p { margin: 8px 0 0; color: #CBD5E1; font-size: 14px; }
</style>"""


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
    return hashlib.sha1(json.dumps(canonical, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def generate_matchday_hub(
    matches: Sequence[Mapping[str, Any]],
    *,
    date_str: str,
    blog_url: str = DEFAULT_BLOG_URL,
    cinema_url: str = DEFAULT_CINEMA_URL,
    inventory: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """Generate the daily Matchday Hub HTML, title, slug, and @graph JSON-LD."""
    match_list = [dict(m) for m in matches]
    top_match = match_list[0] if match_list else {}
    top_home = str(top_match.get("home_team") or "أبرز القمم")
    top_away = str(top_match.get("away_team") or "مباريات اليوم")
    top_comp = str(top_match.get("competition") or "البطولات الكبرى")

    title = (
        f"مباريات اليوم {date_str}: جدول المواجهات والقنوات الناقلة — قمة {top_home} ضد {top_away}"
        if match_list
        else f"جدول مباريات اليوم {date_str} والقنوات الناقلة على مدرج 360"
    )
    slug = f"{date_str}-todays-matches-schedule-news"
    hub_url = f"{blog_url.rstrip('/')}/{date_str[:4]}/{date_str[5:7]}/{slug}.html"
    published_iso = f"{date_str}T12:00:00+00:00"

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
                    "url": str(m.get("article_url") or f"{cinema_url.rstrip('/')}/match/{m.get('id')}"),
                },
            }
        )

    faqs = [
        {
            "@type": "Question",
            "name": f"ما هي أبرز مباريات اليوم {date_str} والقنوات الناقلة؟",
            "acceptedAnswer": {
                "@type": "Answer",
                "text": f"تتصدر مواجهة {top_home} ضد {top_away} في {top_comp} جدول مباريات اليوم، ضمن {len(match_list)} مواجهات منقولة عبر شبكة beIN SPORTS.",
            },
        },
        {
            "@type": "Question",
            "name": "كيف أتابع نتائج وتشكيلات مباريات اليوم لحظة بلحظة؟",
            "acceptedAnswer": {
                "@type": "Answer",
                "text": "يوفر موقع مدرج 360 تحديثاً فورياً للنتائج والأهداف والخط الزمني وجداول الترتيب المحدثة في هذه الصفحة.",
            },
        },
    ]

    graph = [
        {
            "@type": "NewsArticle",
            "headline": title,
            "datePublished": published_iso,
            "dateModified": datetime.now(timezone.utc).isoformat(),
            "inLanguage": "ar",
            "image": [f"{blog_url.rstrip('/')}/favicon.ico"],
            "author": {"@type": "Organization", "name": "مدرج 360"},
            "publisher": {"@type": "Organization", "name": "مدرج 360", "url": blog_url},
            "mainEntityOfPage": hub_url,
        },
        {
            "@type": "ItemList",
            "name": f"جدول مباريات اليوم {date_str}",
            "numberOfItems": len(sports_events),
            "itemListElement": sports_events,
        },
        {"@type": "FAQPage", "mainEntity": faqs},
    ]
    schema_json = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")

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

        home_logo = html.escape(str(m.get("home_logo") or ""), quote=True)
        away_logo = html.escape(str(m.get("away_logo") or ""), quote=True)
        hero_cls = " m360-ucl-card--hero" if idx == 0 else ""
        target_link = html.escape(str(m.get("article_url") or f"{cinema_url.rstrip('/')}/match/{m_id}"), quote=True)

        cards_html.append(
            f'<article class="m360-ucl-card{hero_cls}" id="match-{m_id}">'
            f'<div class="m360-ucl-card__top"><span class="m360-badge">{comp} · {status_badge}</span><span>🕒 {time_label}</span></div>'
            f'<div class="m360-ucl-teams">'
            f'<div class="m360-ucl-team"><img src="{home_logo}" alt="{home}" loading="lazy"/><span>{home}</span></div>'
            f'<div class="m360-ucl-vs">{center_badge}</div>'
            f'<div class="m360-ucl-team"><img src="{away_logo}" alt="{away}" loading="lazy"/><span>{away}</span></div>'
            f'</div>'
            f'<div class="m360-ucl-meta"><span>📺 {channel}</span><span>🏟️ {venue}</span></div>'
            f'</article>'
        )
        rows_html.append(
            f"<tr><td><strong>{home} × {away}</strong></td><td>{comp}</td><td>{time_label}</td>"
            f"<td>{channel}</td><td><a href=\"{target_link}\" style=\"color:#F5B700;font-weight:800;\">التفاصيل</a></td></tr>"
        )

    faq_blocks = "\n".join(
        f'<details class="m360-ucl-faq-item" open><summary>{html.escape(q["name"])}</summary>'
        f'<p>{html.escape(q["acceptedAnswer"]["text"])}</p></details>'
        for q in faqs
    )

    content = f"""<script type="application/ld+json">{schema_json}</script>
{_HUB_CSS}
<div class="m360-ucl-wrap">
  <section class="m360-ucl-hero">
    <span class="m360-ucl-kicker">دليل مباريات اليوم • {html.escape(date_str)}</span>
    <h2>{html.escape(title)}</h2>
    <p>تغطية شاملة لجدول مباريات اليوم <strong>{html.escape(date_str)}</strong> عبر مدرج 360، تشمل <strong>{len(match_list)} مواجهات</strong> في أبرز البطولات العالمية والعربية مع المواعيد والقنوات الناقلة وتحديثات النتائج.</p>
    <div style="margin-top:12px;"><img src="{html.escape(blog_url.rstrip('/') + '/favicon.ico', quote=True)}" width="1200" height="675" alt="{html.escape(title, quote=True)}" style="display:none;"/></div>
  </section>

  <h2 class="m360-ucl-sec-title">بطاقات مواجهات اليوم</h2>
  <div class="m360-ucl-grid">
    {"".join(cards_html)}
  </div>

  <h2 class="m360-ucl-sec-title">الجدول السريع لمباريات اليوم ({len(match_list)} مباريات)</h2>
  <div class="m360-ucl-table-wrap">
    <table class="m360-ucl-table">
      <thead><tr><th>المباراة</th><th>البطولة</th><th>التوقيت</th><th>القناة الناقلة</th><th>التغطية</th></tr></thead>
      <tbody>{"".join(rows_html)}</tbody>
    </table>
  </div>

  <h3 class="m360-ucl-sec-title">قراءة سريعة لأبرز مواجهات اليوم</h3>
  <p style="color:#CBD5E1;">تتجه أنظار الجماهير اليوم نحو قمة <strong>{html.escape(top_home)}</strong> ضد <strong>{html.escape(top_away)}</strong> في منافسات <strong>{html.escape(top_comp)}</strong>، حيث يسعى كل فريق لحسم النقاط الثلاث وتعزيز موقعه في جدول الترتيب وسط متابعة جماهيرية واسعة عبر مدرج 360.</p>

  <h3 class="m360-ucl-sec-title">الأسئلة الشائعة حول مباريات اليوم</h3>
  {faq_blocks}
</div>"""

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
