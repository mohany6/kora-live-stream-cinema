# -*- coding: utf-8 -*-
"""Evergreen League Standings Table HTML + JSON-LD Generator."""

from __future__ import annotations

import hashlib
import html
import json
from datetime import datetime, timezone
from typing import Any, Mapping, Sequence

from live_score.domain.seo_engine import inject_internal_links

DEFAULT_BLOG_URL = "https://modaraj360.blogspot.com"

PRIORITY_LEAGUES: tuple[tuple[str, str], ...] = (
    ("eng.1", "الدوري الإنجليزي الممتاز"),
    ("esp.1", "الدوري الإسباني"),
    ("uefa.champions", "دوري أبطال أوروبا"),
    ("ksa.1", "دوري روشن السعودي"),
    ("ita.1", "الدوري الإيطالي"),
    ("ger.1", "الدوري الألماني"),
    ("fra.1", "الدوري الفرنسي"),
    ("tur.1", "الدوري التركي"),
)

_LEAGUE_SLUGS: dict[str, str] = {
    "eng.1": "premier-league-standings-table-live",
    "esp.1": "la-liga-standings-table-live",
    "uefa.champions": "champions-league-standings-table-live",
    "ksa.1": "saudi-pro-league-standings-table-live",
    "ita.1": "serie-a-standings-table-live",
    "ger.1": "bundesliga-standings-table-live",
    "fra.1": "ligue-1-standings-table-live",
    "tur.1": "super-lig-standings-table-live",
}


def compute_standings_hash(rows: Sequence[Mapping[str, Any]]) -> str:
    """Compute a deterministic hash of team positions, games played, GD, and points."""
    canonical = [
        {
            "pos": int(r.get("position") or 0),
            "team": str(r.get("team_name_ar") or r.get("team_name") or ""),
            "p": int(r.get("played") or 0),
            "w": int(r.get("won") or 0),
            "d": int(r.get("drawn") or 0),
            "l": int(r.get("lost") or 0),
            "pts": int(r.get("points") or 0),
        }
        for r in rows
    ]
    return hashlib.sha1(json.dumps(canonical, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def generate_standings_article(
    *,
    league_slug: str,
    league_ar: str,
    rows: Sequence[Mapping[str, Any]],
    season: int | str = 2026,
    blog_url: str = DEFAULT_BLOG_URL,
    inventory: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """Generate an evergreen RTL HTML League Standings post with WebPage + FAQPage JSON-LD."""
    row_list = [dict(r) for r in rows]
    slug = _LEAGUE_SLUGS.get(league_slug, f"{league_slug.replace('.', '-')}-standings-table-live")
    title = f"جدول ترتيب {league_ar} {season} المحدث لحظة بلحظة — المراكز والنقاط"
    leader = str(row_list[0].get("team_name_ar") or "") if row_list else ""
    leader_pts = int(row_list[0].get("points") or 0) if row_list else 0
    runner_up = str(row_list[1].get("team_name_ar") or "") if len(row_list) > 1 else ""
    runner_pts = int(row_list[1].get("points") or 0) if len(row_list) > 1 else 0
    now_iso = datetime.now(timezone.utc).isoformat()

    faqs = [
        {
            "@type": "Question",
            "name": f"من يتصدر جدول ترتيب {league_ar} حالياً؟",
            "acceptedAnswer": {
                "@type": "Answer",
                "text": (
                    f"يتصدر فريق {leader} جدول ترتيب {league_ar} برصيد {leader_pts} نقطة، يليه {runner_up} برصيد {runner_pts} نقطة."
                    if leader
                    else f"يتم تحديث متصدر جدول ترتيب {league_ar} تلقائياً بعد نهاية كل مباراة."
                ),
            },
        },
        {
            "@type": "Question",
            "name": f"متى يتم تحديث جدول ترتيب {league_ar} على مدرج 360؟",
            "acceptedAnswer": {
                "@type": "Answer",
                "text": "يتم تحديث الجدول آلياً على نفس الرابط فور انتهاء المباريات واعتماد النقاط وفارق الأهداف.",
            },
        },
    ]

    graph = [
        {
            "@type": "WebPage",
            "name": title,
            "dateModified": now_iso,
            "inLanguage": "ar",
            "isPartOf": {"@type": "WebSite", "name": "مدرج 360", "url": blog_url},
        },
        {"@type": "FAQPage", "mainEntity": faqs},
    ]
    schema_json = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")

    total_teams = len(row_list)
    trs: list[str] = []
    for idx, r in enumerate(row_list, start=1):
        pos = int(r.get("position") or idx)
        team = html.escape(str(r.get("team_name_ar") or r.get("team_name") or ""))
        p = int(r.get("played") or 0)
        w = int(r.get("won") or 0)
        d = int(r.get("drawn") or 0)
        l = int(r.get("lost") or 0)
        gf = int(r.get("goals_for") or 0)
        ga = int(r.get("goals_against") or 0)
        gd = gf - ga
        gd_str = f"+{gd}" if gd > 0 else str(gd)
        pts = int(r.get("points") or 0)

        if pos <= 4:
            zone_border = "border-right:4px solid #10b981;"
        elif pos in (5, 6):
            zone_border = "border-right:4px solid #0ea5e9;"
        elif total_teams >= 10 and pos > total_teams - 3:
            zone_border = "border-right:4px solid #ef4444;"
        else:
            zone_border = ""

        trs.append(
            f'<tr style="border-bottom:1px solid #e2e8f0;{zone_border}">'
            f'<td style="padding:10px;font-weight:800;text-align:center;">{pos}</td>'
            f'<td style="padding:10px;font-weight:800;color:#0f172a;">{team}</td>'
            f'<td style="padding:10px;text-align:center;">{p}</td>'
            f'<td style="padding:10px;text-align:center;">{w}</td>'
            f'<td style="padding:10px;text-align:center;">{d}</td>'
            f'<td style="padding:10px;text-align:center;">{l}</td>'
            f'<td style="padding:10px;text-align:center;" dir="ltr">{gd_str}</td>'
            f'<td style="padding:10px;text-align:center;font-weight:900;color:#059669;">{pts}</td>'
            f"</tr>"
        )

    faq_html = "\n".join(
        f'<details style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:12px;margin-bottom:10px;" open>'
        f'<summary style="font-weight:800;cursor:pointer;">{html.escape(q["name"])}</summary>'
        f'<p style="margin:8px 0 0;color:#334155;">{html.escape(q["acceptedAnswer"]["text"])}</p></details>'
        for q in faqs
    )

    content = f"""<script type="application/ld+json">{schema_json}</script>
<div dir="rtl" style="font-family:Cairo,Tahoma,sans-serif;line-height:1.8;color:#0f172a;">
  <h2 style="font-size:22px;font-weight:900;margin-bottom:10px;">📊 {html.escape(title)}</h2>
  <p style="font-size:15px;color:#334155;">
    تابع أحدث <strong>جدول ترتيب {html.escape(league_ar)}</strong> موسم {html.escape(str(season))}، مع إحصائيات عدد المباريات، الفوز، التعادل، الخسارة، فارق الأهداف، ورصيد النقاط المحدث تلقائياً عبر مدرج 360.
  </p>
  <img src="{html.escape(blog_url.rstrip('/') + '/favicon.ico', quote=True)}" width="1200" height="675" alt="{html.escape(title, quote=True)}" style="display:none;"/>
  <div style="overflow-x:auto;margin:18px 0;border:1px solid #cbd5e1;border-radius:12px;">
    <table style="width:100%;border-collapse:collapse;font-size:14px;background:#ffffff;min-width:520px;">
      <thead>
        <tr style="background:#0f172a;color:#f5b700;">
          <th style="padding:12px;">#</th>
          <th style="padding:12px;text-align:right;">الفريق</th>
          <th style="padding:12px;">لعب</th>
          <th style="padding:12px;">فاز</th>
          <th style="padding:12px;">تعادل</th>
          <th style="padding:12px;">خسر</th>
          <th style="padding:12px;">+/-</th>
          <th style="padding:12px;">النقاط</th>
        </tr>
      </thead>
      <tbody>{"".join(trs)}</tbody>
    </table>
  </div>
  <div style="display:flex;flex-wrap:wrap;gap:14px;font-size:13px;color:#475569;margin-bottom:20px;">
    <span>🟢 المربع الذهبي / التأهل القاري</span>
    <span>🔵 مراكز البطولات القارية</span>
    <span>🔴 منطقة الهبوط</span>
  </div>
  <h3 style="font-size:18px;margin:20px 0 10px;">قراءة سريعة لصراع الصدارة في {html.escape(league_ar)}</h3>
  <p style="font-size:15px;color:#334155;">
    يتصدر <strong>{html.escape(leader or 'المتصدر')}</strong> الترتيب برصيد <strong>{leader_pts}</strong> نقطة، وسط ملاحقة قوية من <strong>{html.escape(runner_up or 'الوصيف')}</strong> صاحب الـ <strong>{runner_pts}</strong> نقطة في سباق مفتوح على اللقب والمقاعد المؤهلة للبطولات القارية.
  </p>
  <h3 style="font-size:18px;margin:20px 0 10px;">الأسئلة الشائعة</h3>
  {faq_html}
</div>"""

    content = inject_internal_links(
        content,
        inventory=inventory,
        entities=[league_ar, leader, runner_up, "جدول ترتيب"],
    )

    return {
        "title": title,
        "slug": slug,
        "content": content,
        "standings_hash": compute_standings_hash(row_list),
        "entities": [league_ar, leader, runner_up],
        "leader": leader,
    }
