# -*- coding: utf-8 -*-
"""Evergreen League Standings Table HTML + JSON-LD Generator."""

from __future__ import annotations

import hashlib
import html
import json
from datetime import datetime, timezone
from typing import Any, Mapping, Sequence

from live_score.domain.blogger_post_layout import (
    DEFAULT_BLOG_URL,
    build_article_json_ld,
    is_blogger_ads_enabled,
    render_ad_slot,
    render_aeo_answer_box,
    render_breadcrumb,
    render_editorial_hero,
    render_editorial_section,
    render_faq_accordion,
    wrap_editorial_post,
)
from live_score.domain.seo_engine import inject_internal_links

PRIORITY_LEAGUES: tuple[tuple[str, str], ...] = (
    ("eng.1", "الدوري الإنجليزي الممتاز"),
    ("esp.1", "الدوري الإسباني"),
    ("uefa.champions", "دوري أبطال أوروبا"),
    ("ksa.1", "دوري روشن السعودي"),
    ("ita.1", "الدوري الإيطالي"),
    ("ger.1", "الدوري الألماني"),
    ("fra.1", "الدوري الفرنسي"),
    ("tur.1", "الدوري التركي"),
    ("caf.champions", "دوري أبطال أفريقيا"),
    ("afc.champions", "دوري أبطال آسيا للنخبة"),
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
    "caf.champions": "caf-champions-league-standings-table-live",
    "afc.champions": "afc-champions-league-standings-table-live",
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


def _format_season_label(season: int | str) -> str:
    try:
        yr = int(season)
        return f"{yr}/{yr + 1}"
    except (TypeError, ValueError):
        return str(season)


def _build_top_scorers_block(
    *,
    league_ar: str,
    season_label: str,
    top_scorers: Sequence[Mapping[str, Any]],
    row_list: Sequence[Mapping[str, Any]],
) -> tuple[str, str]:
    """Render Top Scorers table when available, or real attack-leaders table computed from standings."""
    if top_scorers:
        body_rows: list[str] = []
        top_player = ""
        top_val = ""
        for idx, s in enumerate(top_scorers[:10], start=1):
            player = html.escape(str(s.get("player") or s.get("name") or ""))
            val = html.escape(str(s.get("value") or s.get("goals") or ""))
            if idx == 1:
                top_player, top_val = player, val
            if player:
                body_rows.append(
                    f'<tr><td style="text-align:center;font-weight:800;">{idx}</td>'
                    f'<td style="font-weight:800;color:var(--m360-text);">{player}</td>'
                    f'<td style="text-align:center;color:var(--m360-emerald-text);font-weight:800;" dir="ltr">{val}</td></tr>'
                )
        if body_rows:
            table_html = (
                '<div class="m360-table-wrap"><table class="m360-table">'
                '<thead><tr><th>#</th><th>اللاعب</th><th>الأهداف / الإحصائية</th></tr></thead>'
                f'<tbody>{"".join(body_rows)}</tbody></table></div>'
            )
            faq_ans = f"يتصدر {top_player} قائمة ترتيب هدافي {league_ar} {season_label} ({top_val})."
            return table_html, faq_ans

    attack_sorted = sorted(
        row_list,
        key=lambda r: (int(r.get("goals_for") or 0), int(r.get("points") or 0)),
        reverse=True,
    )[:5]
    if not attack_sorted:
        return (
            f"<p>يتم تحديث قائمة ترتيب هدافي {html.escape(league_ar)} {html.escape(season_label)} مع كل جولة.</p>",
            f"يتم تحديث ترتيب هدافي {league_ar} {season_label} تلقائياً مع نهاية كل جولة.",
        )

    attack_rows: list[str] = []
    for idx, r in enumerate(attack_sorted, start=1):
        team = html.escape(str(r.get("team_name_ar") or r.get("team_name") or ""))
        gf = int(r.get("goals_for") or 0)
        played = max(int(r.get("played") or 0), 1)
        rate = round(gf / played, 2)
        attack_rows.append(
            f'<tr><td style="text-align:center;font-weight:800;">{idx}</td>'
            f'<td style="font-weight:800;color:var(--m360-text);">{team}</td>'
            f'<td style="text-align:center;font-weight:900;color:var(--m360-emerald-text);">{gf}</td>'
            f'<td style="text-align:center;" dir="ltr">{rate}</td></tr>'
        )
    best_team = str(attack_sorted[0].get("team_name_ar") or attack_sorted[0].get("team_name") or "")
    best_gf = int(attack_sorted[0].get("goals_for") or 0)
    table_html = (
        '<div class="m360-table-wrap"><table class="m360-table">'
        '<thead><tr><th>#</th><th>الفريق (الأقوى هجوماً)</th><th>الأهداف المسجلة</th><th>معدل/مباراة</th></tr></thead>'
        f'<tbody>{"".join(attack_rows)}</tbody></table></div>'
    )
    faq_ans = f"يمتلك فريق {best_team} أقوى خط هجوم في {league_ar} {season_label} برصيد {best_gf} هدفاً حتى الآن."
    return table_html, faq_ans


def generate_standings_article(
    *,
    league_slug: str,
    league_ar: str,
    rows: Sequence[Mapping[str, Any]],
    season: int | str = 2026,
    blog_url: str = DEFAULT_BLOG_URL,
    inventory: Sequence[Mapping[str, Any]] = (),
    top_scorers: Sequence[Mapping[str, Any]] = (),
    ads_enabled: bool | None = None,
) -> dict[str, Any]:
    """Generate an evergreen RTL HTML League Standings + Top Scorers post with 2026-compliant JSON-LD."""
    show_ads = is_blogger_ads_enabled(ads_enabled)
    row_list = [dict(r) for r in rows]
    season_label = _format_season_label(season)
    slug = _LEAGUE_SLUGS.get(league_slug, f"{league_slug.replace('.', '-')}-standings-table-live")
    title = f"جدول ترتيب {league_ar} {season_label} وترتيب الهدافين المحدث مباشر — المراكز والنقاط"
    leader = str(row_list[0].get("team_name_ar") or "") if row_list else ""
    leader_pts = int(row_list[0].get("points") or 0) if row_list else 0
    runner_up = str(row_list[1].get("team_name_ar") or "") if len(row_list) > 1 else ""
    runner_pts = int(row_list[1].get("points") or 0) if len(row_list) > 1 else 0
    now_iso = datetime.now(timezone.utc).isoformat()
    post_url = f"{blog_url.rstrip('/')}/{now_iso[:4]}/{now_iso[5:7]}/{slug}.html"
    description = (
        f"جدول ترتيب {league_ar} موسم {season_label} وترتيب الهدافين محدثاً مباشر: يتصدر {leader or 'المتصدر'} "
        f"برصيد {leader_pts} نقطة مع إحصائيات اللعب والفوز والأهداف."
    )

    breadcrumbs = [
        ("الرئيسية", blog_url),
        ("ترتيب الدوريات", f"{blog_url.rstrip('/')}/search/label/ترتيب%20الدوريات"),
        (f"ترتيب {league_ar}", post_url),
    ]
    webpage_node = {
        "@type": "WebPage",
        "name": title,
        "dateModified": now_iso,
        "inLanguage": "ar",
        "isPartOf": {"@type": "WebSite", "name": "مدرج 360", "url": blog_url},
    }
    schema_json = build_article_json_ld(
        headline=title,
        description=description,
        url=post_url,
        published_iso=now_iso,
        modified_iso=now_iso,
        breadcrumb_items=breadcrumbs,
        extra_nodes=[webpage_node],
        blog_url=blog_url,
    )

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
            f'<tr style="{zone_border}">'
            f'<td style="font-weight:800;text-align:center;">{pos}</td>'
            f'<td style="font-weight:800;color:var(--m360-text);">{team}</td>'
            f'<td style="text-align:center;">{p}</td>'
            f'<td style="text-align:center;">{w}</td>'
            f'<td style="text-align:center;">{d}</td>'
            f'<td style="text-align:center;">{l}</td>'
            f'<td style="text-align:center;" dir="ltr">{gd_str}</td>'
            f'<td style="text-align:center;font-weight:900;color:var(--m360-emerald-text);">{pts}</td>'
            f"</tr>"
        )

    scorers_block, scorers_faq_ans = _build_top_scorers_block(
        league_ar=league_ar,
        season_label=season_label,
        top_scorers=top_scorers,
        row_list=row_list,
    )

    faqs = [
        (
            f"من يتصدر جدول ترتيب {league_ar} حالياً؟",
            (
                f"يتصدر فريق {leader} جدول ترتيب {league_ar} برصيد {leader_pts} نقطة، يليه {runner_up} برصيد {runner_pts} نقطة."
                if leader
                else f"يتم تحديث متصدر جدول ترتيب {league_ar} تلقائياً بعد نهاية كل مباراة."
            ),
        ),
        (
            f"من يتصدر ترتيب هدافي وأقوى هجوم في {league_ar} {season_label}؟",
            scorers_faq_ans,
        ),
        (
            f"متى يتم تحديث جدول ترتيب {league_ar} على مدرج 360؟",
            "يتم تحديث الجدول آلياً على نفس الرابط فور انتهاء المباريات واعتماد النقاط وفارق الأهداف.",
        ),
    ]

    table_block = (
        '<div class="m360-table-wrap"><table class="m360-table">'
        '<thead><tr><th>#</th><th>الفريق</th><th>لعب</th><th>فاز</th><th>تعادل</th><th>خسر</th><th>+/-</th><th>النقاط</th></tr></thead>'
        f'<tbody>{"".join(trs)}</tbody></table></div>'
        '<div style="display:flex;flex-wrap:wrap;gap:14px;font-size:13px;color:var(--m360-muted);margin-top:8px;">'
        '<span>🟢 المربع الذهبي / التأهل القاري</span>'
        '<span>🔵 مراكز البطولات القارية</span>'
        '<span>🔴 منطقة الهبوط</span></div>'
    )
    summary_p = (
        f"<p>يتصدر <strong>{html.escape(leader or 'المتصدر')}</strong> الترتيب برصيد "
        f"<strong>{leader_pts}</strong> نقطة، وسط ملاحقة قوية من "
        f"<strong>{html.escape(runner_up or 'الوصيف')}</strong> صاحب الـ <strong>{runner_pts}</strong> "
        "نقطة في سباق مفتوح على اللقب والمقاعد المؤهلة للبطولات القارية.</p>"
    )
    lead_html = (
        f"تابع أحدث <strong>جدول ترتيب {html.escape(league_ar)}</strong> موسم {html.escape(str(season))}، "
        "مع إحصائيات عدد المباريات والفوز والتعادل والخسارة وفارق الأهداف ورصيد النقاط المحدث تلقائياً."
    )
    aeo_summary = (
        f"يتصدر <strong>{html.escape(leader or 'المتصدر')}</strong> جدول ترتيب "
        f"<strong>{html.escape(league_ar)}</strong> برصيد <strong>{leader_pts}</strong> نقطة"
        + (f" متقدماً على <strong>{html.escape(runner_up)}</strong> ({runner_pts} نقطة)." if runner_up else ".")
    )

    body_blocks = [
        render_breadcrumb(breadcrumbs),
        render_editorial_hero(
            kicker=f"جدول الترتيب المحدث • {season_label}",
            title=title,
            lead_html=lead_html,
            published_iso=now_iso,
            meta_note=league_ar,
        ),
        render_aeo_answer_box(aeo_summary, label="📌 متصدر الترتيب الآن"),
        render_ad_slot("post-top", ads_enabled=show_ads),
        render_editorial_section(f"📊 {title}", table_block),
        render_ad_slot("post-mid", ads_enabled=show_ads),
        render_editorial_section(f"⚽ ترتيب هدافي {league_ar} {season_label} وأقوى هجوم", scorers_block),
        render_editorial_section(f"قراءة سريعة لصراع الصدارة في {league_ar}", summary_p),
        render_faq_accordion(faqs),
        render_ad_slot("post-bottom", ads_enabled=show_ads),
    ]

    content = wrap_editorial_post(schema_json=schema_json, body_blocks=body_blocks, include_scoped_css=True)
    content = inject_internal_links(
        content,
        inventory=inventory,
        entities=[league_ar, leader, runner_up, "جدول ترتيب", "ترتيب هدافي", f"ترتيب {league_ar}"],
    )

    return {
        "title": title,
        "slug": slug,
        "content": content,
        "standings_hash": compute_standings_hash(row_list),
        "entities": [league_ar, leader, runner_up],
        "leader": leader,
    }
