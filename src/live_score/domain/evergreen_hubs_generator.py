# -*- coding: utf-8 -*-
"""Evergreen Daily Matches+Standings+Stats & Verified Football News Hub Generators."""

from __future__ import annotations

import hashlib
import html
import json
from datetime import datetime, timedelta, timezone
from typing import Any, Mapping, Sequence
from zoneinfo import ZoneInfo

from live_score.domain.blogger_post_layout import (
    DEFAULT_BLOG_URL,
    render_aeo_answer_box,
    render_breadcrumb,
    render_editorial_hero,
    render_editorial_section,
    resolve_discover_image,
    wrap_editorial_post,
)
from live_score.domain.news_aggregator import VERIFIED_TIER1_SOURCES

MATCHES_HUB_SLUG = "today-matches-standings-stats-live"
NEWS_HUB_SLUG = "today-football-news-verified-live"
DEFAULT_CINEMA_URL = "https://kora-stream-cinema.pages.dev"

_EXTRA_HUB_CSS = """
.m360-cta-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  background: linear-gradient(135deg, #065f46 0%, #047857 100%);
  color: #ffffff;
  border-radius: 14px;
  padding: 16px 20px;
  margin: 16px 0;
}
.m360-cta-bar p {
  margin: 0;
  font-size: 15px;
  font-weight: 800;
}
.m360-cta-btn {
  display: inline-block;
  background: #f5b700;
  color: #070812 !important;
  text-decoration: none;
  font-weight: 900;
  font-size: 14px;
  padding: 10px 18px;
  border-radius: 10px;
  white-space: nowrap;
}
.m360-table-wrap {
  overflow-x: auto;
  margin: 10px 0 18px;
  border: 1px solid var(--m360-border);
  border-radius: 12px;
}
.m360-hub-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
  min-width: 540px;
}
.m360-hub-table th {
  background: var(--m360-surface-alt);
  color: var(--m360-text);
  font-weight: 800;
  padding: 10px 8px;
  border-bottom: 1px solid var(--m360-border);
  text-align: center;
}
.m360-hub-table td {
  padding: 9px 8px;
  border-bottom: 1px solid var(--m360-border);
  color: var(--m360-text-secondary);
  text-align: center;
}
.m360-hub-table td.m360-team-cell {
  text-align: right;
  font-weight: 800;
  color: var(--m360-text);
}
.m360-match-cta {
  display: inline-block;
  background: var(--m360-emerald);
  color: #ffffff !important;
  text-decoration: none;
  font-size: 12px;
  font-weight: 800;
  padding: 5px 10px;
  border-radius: 8px;
  white-space: nowrap;
}
.m360-news-grid {
  display: grid;
  gap: 14px;
  margin-top: 10px;
}
.m360-news-card {
  background: var(--m360-surface-alt);
  border: 1px solid var(--m360-border);
  border-radius: 12px;
  padding: 16px;
}
.m360-news-card h3 {
  margin: 8px 0 6px;
  font-size: 17px;
  color: var(--m360-text);
}
.m360-news-card p {
  margin: 0 0 10px;
  color: var(--m360-text-secondary);
  font-size: 14px;
}
.m360-badge {
  display: inline-block;
  background: rgba(16, 185, 129, 0.16);
  color: var(--m360-emerald-text);
  font-size: 11px;
  font-weight: 800;
  padding: 3px 9px;
  border-radius: 999px;
}
.m360-stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 12px;
  margin: 10px 0 16px;
}
.m360-stat-card {
  background: var(--m360-surface-alt);
  border: 1px solid var(--m360-border);
  border-radius: 12px;
  padding: 14px;
}
.m360-stat-card h4 {
  margin: 0 0 6px;
  font-size: 13px;
  color: var(--m360-muted);
}
.m360-stat-card strong {
  font-size: 16px;
  color: var(--m360-text);
}
.m360-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 8px;
}
.m360-chip {
  background: var(--m360-surface-alt);
  border: 1px solid var(--m360-border);
  border-radius: 999px;
  padding: 4px 12px;
  font-size: 12px;
  color: var(--m360-text-secondary);
}
"""


def _format_times(raw_kickoff: Any) -> str:
    try:
        dt = datetime.fromisoformat(str(raw_kickoff).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        cairo = dt.astimezone(ZoneInfo("Africa/Cairo")).strftime("%H:%M")
        ksa = dt.astimezone(ZoneInfo("Asia/Riyadh")).strftime("%H:%M")
        ma = dt.astimezone(ZoneInfo("Africa/Casablanca")).strftime("%H:%M")
        return f"{cairo} القاهرة | {ksa} مكة | {ma} المغرب"
    except Exception:
        return html.escape(str(raw_kickoff or "اليوم"))


def _safe_int(val: Any, default: int = 0) -> int:
    try:
        return int(float(val))
    except (TypeError, ValueError):
        return default


def _parse_iso_utc(raw: Any) -> datetime | None:
    text = str(raw or "").strip()
    if not text:
        return None
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)
    except ValueError:
        return None


def _build_collection_json_ld(
    *,
    name: str,
    description: str,
    url: str,
    modified_iso: str,
    breadcrumb_items: Sequence[tuple[str, str]],
    list_items: Sequence[dict[str, Any]],
    blog_url: str = DEFAULT_BLOG_URL,
) -> str:
    graph: list[dict[str, Any]] = [
        {
            "@type": "CollectionPage",
            "name": name,
            "description": description,
            "url": url,
            "inLanguage": "ar",
            "dateModified": modified_iso,
            "publisher": {"@type": "Organization", "name": "مدرج 360", "url": blog_url},
        }
    ]
    if breadcrumb_items:
        graph.append(
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": idx,
                        "name": label,
                        "item": item_url or blog_url,
                    }
                    for idx, (label, item_url) in enumerate(breadcrumb_items, start=1)
                ],
            }
        )
    if list_items:
        graph.append(
            {
                "@type": "ItemList",
                "name": name,
                "numberOfItems": len(list_items),
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": idx,
                        "item": item,
                    }
                    for idx, item in enumerate(list_items, start=1)
                ],
            }
        )
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")


def _render_cta_bar(text: str, button_label: str, href: str) -> str:
    safe_href = html.escape(href, quote=True)
    return (
        '<div class="m360-cta-bar">\n'
        f"  <p>{html.escape(text)}</p>\n"
        f'  <a class="m360-cta-btn" href="{safe_href}" rel="nofollow noopener" target="_blank">'
        f"{html.escape(button_label)}</a>\n"
        "</div>"
    )


def _normalize_league_rows(raw_entry: Any) -> tuple[str, list[dict[str, Any]]]:
    if isinstance(raw_entry, Mapping):
        league_ar = str(raw_entry.get("league_ar") or raw_entry.get("name") or "").strip()
        rows = raw_entry.get("rows") or []
    elif isinstance(raw_entry, list):
        league_ar = ""
        rows = raw_entry
    else:
        return "", []
    clean_rows = [dict(r) for r in rows if isinstance(r, Mapping)]
    return league_ar, clean_rows


def _compute_attack_defense_leaders(
    standings_by_league: Mapping[str, Any],
) -> list[dict[str, str]]:
    cards: list[dict[str, str]] = []
    for slug, entry in standings_by_league.items():
        league_ar, rows = _normalize_league_rows(entry)
        if not rows:
            continue
        label = league_ar or slug
        with_gf = [r for r in rows if r.get("goals_for") is not None]
        with_ga = [r for r in rows if r.get("goals_against") is not None]
        best_attack = max(with_gf, key=lambda r: _safe_int(r.get("goals_for")), default=None)
        best_defense = min(with_ga, key=lambda r: _safe_int(r.get("goals_against"), 999), default=None)
        leader = rows[0]
        leader_name = str(leader.get("team_name_ar") or leader.get("team_name") or leader.get("team") or "")
        leader_pts = _safe_int(leader.get("points"))
        summary_parts = [f"المتصدر: {leader_name} ({leader_pts} نقطة)"]
        if best_attack:
            t = str(best_attack.get("team_name_ar") or best_attack.get("team_name") or best_attack.get("team") or "")
            summary_parts.append(f"أقوى هجوم: {t} ({_safe_int(best_attack.get('goals_for'))} هدف)")
        if best_defense:
            t = str(best_defense.get("team_name_ar") or best_defense.get("team_name") or best_defense.get("team") or "")
            summary_parts.append(f"أقوى دفاع: {t} ({_safe_int(best_defense.get('goals_against'))} هدفاً)")
        cards.append({"league": label, "summary": " • ".join(summary_parts)})
    return cards


def generate_evergreen_matches_stats_hub(
    matches: Sequence[Mapping[str, Any]],
    standings_by_league: Mapping[str, Any],
    scorers_by_league: Mapping[str, Sequence[Mapping[str, Any]]],
    *,
    date_str: str,
    seo_pack: Mapping[str, Any] | None = None,
    blog_url: str = DEFAULT_BLOG_URL,
    cinema_url: str = DEFAULT_CINEMA_URL,
    news_hub_url: str = "",
    modified_iso: str = "",
) -> dict[str, Any]:
    """Generate the permanent Daily Matches, Live Standings & All Stats Hub HTML + JSON-LD."""
    pack = (seo_pack or {}).get("matches_hub") if isinstance((seo_pack or {}).get("matches_hub"), Mapping) else {}
    title = str(
        pack.get("title")
        or f"مباريات اليوم مباشر {date_str}: جدول المواعيد، القنوات الناقلة، ترتيب الدوريات والهدافين"
    )
    description = str(
        pack.get("meta_description")
        or f"جدول مباريات اليوم {date_str} بتوقيت القاهرة ومكة والمغرب مع ترتيب الدوريات الكبرى والهدافين وإحصائيات الفرق."
    )
    labels = list(pack.get("blogger_labels") or ["مباريات اليوم", "جدول المباريات", "ترتيب الدوري", "ترتيب الهدافين"])
    stamp_iso = modified_iso or f"{date_str}T04:00:00+00:00"
    canonical_url = f"{blog_url.rstrip('/')}/{date_str[:4]}/{date_str[5:7]}/{MATCHES_HUB_SLUG}.html"

    match_list = [dict(m) for m in matches if isinstance(m, Mapping)]
    entities: list[str] = []
    match_rows_html: list[str] = []
    sports_events: list[dict[str, Any]] = []

    for m in match_list:
        mid = str(m.get("id") or "").strip()
        home = str(m.get("home_team_ar") or m.get("home_team") or "").strip()
        away = str(m.get("away_team_ar") or m.get("away_team") or "").strip()
        comp = str(m.get("competition_ar") or m.get("competition") or "مباراة كرة قدم").strip()
        kickoff = m.get("kickoff") or m.get("kickoff_utc") or m.get("start_time") or ""
        channel = str(m.get("channel") or "القنوات الناقلة الرسمية").strip()
        status = str(m.get("status") or "scheduled").strip()
        h_score = m.get("home_score")
        a_score = m.get("away_score")
        score_text = f"{h_score} - {a_score}" if h_score is not None and a_score is not None and status.lower() not in {"scheduled", "upcoming", "pre"} else "لم تبدأ"
        match_cta = f"{cinema_url.rstrip('/')}/?match={mid}" if mid else cinema_url.rstrip("/")

        if home and home not in entities:
            entities.append(home)
        if away and away not in entities:
            entities.append(away)

        match_rows_html.append(
            "<tr>"
            f"<td>{html.escape(comp)}</td>"
            f'<td class="m360-team-cell">{html.escape(home)} × {html.escape(away)}</td>'
            f'<td dir="ltr" style="font-weight:800;">{html.escape(score_text)}</td>'
            f"<td>{_format_times(kickoff)}</td>"
            f"<td>{html.escape(channel)}</td>"
            f'<td><a class="m360-match-cta" href="{html.escape(match_cta, quote=True)}" rel="nofollow noopener" target="_blank">مركز المباراة</a></td>'
            "</tr>"
        )
        start_dt = _parse_iso_utc(kickoff) or _parse_iso_utc(stamp_iso) or datetime.now(timezone.utc)
        start_iso = start_dt.isoformat()
        end_iso = (start_dt + timedelta(hours=2)).isoformat()
        venue_name = str(m.get("venue") or comp).strip() or comp
        event_status = (
            "https://schema.org/EventPostponed"
            if status.lower() == "postponed"
            else "https://schema.org/EventScheduled"
        )
        event_node: dict[str, Any] = {
            "@type": "SportsEvent",
            "name": f"{home} ضد {away}",
            "description": f"مباراة {home} ضد {away} في {comp} — القنوات الناقلة: {channel}",
            "startDate": start_iso,
            "endDate": end_iso,
            "eventStatus": event_status,
            "eventAttendanceMode": "https://schema.org/MixedEventAttendanceMode",
            "image": [resolve_discover_image(None)],
            "sport": "Soccer",
            "homeTeam": {"@type": "SportsTeam", "name": home},
            "awayTeam": {"@type": "SportsTeam", "name": away},
            "performer": [
                {"@type": "SportsTeam", "name": home},
                {"@type": "SportsTeam", "name": away},
            ],
            "organizer": {
                "@type": "Organization",
                "name": comp,
                "url": blog_url,
            },
            "offers": {
                "@type": "Offer",
                "url": match_cta,
                "price": "0",
                "priceCurrency": "USD",
                "availability": "https://schema.org/InStock",
                "validFrom": start_iso,
            },
            "location": {
                "@type": "Place",
                "name": venue_name,
                "address": {
                    "@type": "PostalAddress",
                    "addressLocality": comp,
                },
            },
        }
        sports_events.append(event_node)

    if match_rows_html:
        matches_section_body = (
            '<div class="m360-table-wrap"><table class="m360-hub-table">'
            "<thead><tr><th>البطولة</th><th>المباراة</th><th>النتيجة</th><th>التوقيت</th><th>القنوات الناقلة</th><th>التغطية</th></tr></thead>"
            f'<tbody>{"".join(match_rows_html)}</tbody></table></div>'
        )
    else:
        matches_section_body = (
            "<p>لا توجد مباريات كبرى مجدولة في هذه اللحظة — تابع بالأسفل جداول ترتيب الدوريات "
            "وترتيب الهدافين والإحصائيات المحدثة صباح اليوم.</p>"
        )

    # Standings tables
    standings_blocks: list[str] = []
    leagues_count = 0
    for slug, entry in (standings_by_league or {}).items():
        league_ar, rows = _normalize_league_rows(entry)
        if not rows:
            continue
        leagues_count += 1
        heading_name = league_ar or slug
        trs: list[str] = []
        for idx, row in enumerate(rows, start=1):
            pos = _safe_int(row.get("position"), idx)
            team = str(row.get("team_name_ar") or row.get("team_name") or row.get("team") or "")
            played = _safe_int(row.get("played"))
            won = _safe_int(row.get("won"))
            drawn = _safe_int(row.get("drawn"))
            lost = _safe_int(row.get("lost"))
            gf = _safe_int(row.get("goals_for"))
            ga = _safe_int(row.get("goals_against"))
            gd = row.get("goal_diff")
            gd_val = _safe_int(gd, gf - ga) if gd is not None else gf - ga
            pts = _safe_int(row.get("points"))
            trs.append(
                "<tr>"
                f"<td><strong>{pos}</strong></td>"
                f'<td class="m360-team-cell">{html.escape(team)}</td>'
                f"<td>{played}</td><td>{won}</td><td>{drawn}</td><td>{lost}</td>"
                f'<td dir="ltr">{gf}:{ga}</td>'
                f'<td dir="ltr">{gd_val:+d}</td>'
                f'<td style="color:var(--m360-emerald-text);font-weight:900;">{pts}</td>'
                "</tr>"
            )
        standings_blocks.append(
            f"<h3>🏆 جدول ترتيب {html.escape(heading_name)}</h3>"
            '<div class="m360-table-wrap"><table class="m360-hub-table">'
            "<thead><tr><th>#</th><th>الفريق</th><th>لعب</th><th>فاز</th><th>تعادل</th><th>خسر</th><th>له:عليه</th><th>الفارق</th><th>النقاط</th></tr></thead>"
            f'<tbody>{"".join(trs)}</tbody></table></div>'
        )
    standings_body = (
        "\n".join(standings_blocks)
        if standings_blocks
        else "<p>جاري تحديث جداول ترتيب الدوريات للنسخة الصباحية.</p>"
    )

    # All Stats: Top Scorers + Attack/Defense leaders
    stats_parts: list[str] = []
    leader_cards = _compute_attack_defense_leaders(standings_by_league or {})
    if leader_cards:
        cards_html = "".join(
            f'<div class="m360-stat-card"><h4>📊 {html.escape(c["league"])}</h4>'
            f'<strong>{html.escape(c["summary"])}</strong></div>'
            for c in leader_cards
        )
        stats_parts.append(f'<div class="m360-stats-grid">{cards_html}</div>')

    for slug, scorers in (scorers_by_league or {}).items():
        scorer_list = [dict(s) for s in (scorers or []) if isinstance(s, Mapping)]
        if not scorer_list:
            continue
        raw_entry = (standings_by_league or {}).get(slug)
        league_ar, _ = _normalize_league_rows(raw_entry)
        label = league_ar or slug
        s_rows = "".join(
            "<tr>"
            f"<td><strong>{_safe_int(s.get('rank'), idx)}</strong></td>"
            f'<td class="m360-team-cell">{html.escape(str(s.get("player") or s.get("name") or ""))}</td>'
            f'<td style="color:var(--m360-emerald-text);font-weight:900;">{html.escape(str(s.get("value") or s.get("goals") or ""))}</td>'
            "</tr>"
            for idx, s in enumerate(scorer_list[:10], start=1)
        )
        stats_parts.append(
            f"<h3>⚽ ترتيب هدافي {html.escape(label)}</h3>"
            '<div class="m360-table-wrap"><table class="m360-hub-table">'
            "<thead><tr><th>#</th><th>اللاعب</th><th>الأهداف</th></tr></thead>"
            f"<tbody>{s_rows}</tbody></table></div>"
        )
    stats_body = (
        "\n".join(stats_parts)
        if stats_parts
        else "<p>تظهر إحصائيات الهدافين وأقوى هجوم ودفاع تلقائياً عند توفر بيانات الموسم.</p>"
    )

    keywords_chips = "".join(
        f'<span class="m360-chip">{html.escape(k)}</span>'
        for k in list(pack.get("primary_keywords") or [])[:10]
    )
    news_link_html = (
        f'<p>📰 تابع أيضاً: <a href="{html.escape(news_hub_url, quote=True)}" style="color:var(--m360-link);font-weight:800;">'
        "أخبار الكرة اليوم من مصادر عالمية موثقة</a></p>"
        if news_hub_url
        else ""
    )

    breadcrumbs = [
        ("الرئيسية", blog_url),
        ("مباريات اليوم والترتيب والإحصائيات", canonical_url),
    ]
    schema_json = _build_collection_json_ld(
        name=title,
        description=description,
        url=canonical_url,
        modified_iso=stamp_iso,
        breadcrumb_items=breadcrumbs,
        list_items=sports_events,
        blog_url=blog_url,
    )

    body_blocks = [
        f"<style>{_EXTRA_HUB_CSS}</style>",
        render_breadcrumb(breadcrumbs),
        render_editorial_hero(
            kicker=f"تحديث صباحي • {date_str}",
            title=title,
            lead_html=html.escape(description),
            published_iso=stamp_iso,
            meta_note=f"{len(match_list)} مباراة • {leagues_count} دوري",
        ),
        _render_cta_bar(
            "تابع جميع المباريات المباشرة والنتائج لحظة بلحظة في مركز البث والسينما الرياضية",
            "شاهد مركز المباريات المباشرة ⬅",
            cinema_url,
        ),
        render_aeo_answer_box(
            f"يضم هذا الدليل المحدث يومياً بتاريخ <strong>{html.escape(date_str)}</strong> جدول مواعيد مباريات اليوم "
            f"بتوقيت القاهرة ومكة والمغرب ({len(match_list)} مباراة)، وجداول ترتيب {leagues_count} دوري، "
            "وترتيب الهدافين وأبرز إحصائيات الفرق مع روابط مباشرة لمركز المباريات."
        ),
        render_editorial_section("جدول مباريات اليوم والقنوات الناقلة", matches_section_body, section_id="today-matches"),
        render_editorial_section("جداول ترتيب الدوريات المحدثة", standings_body, section_id="league-standings"),
        render_editorial_section("جميع الإحصائيات وترتيب الهدافين", stats_body, section_id="all-stats"),
        render_editorial_section(
            "روابط وكلمات البحث اليومية",
            f'{news_link_html}<div class="m360-chips">{keywords_chips}</div>',
            section_id="daily-topics",
        ),
        _render_cta_bar(
            "انتقل الآن إلى المشغل ومركز المباريات المباشرة على مدرج 360",
            "افتح موقع المشاهدة الآن ⬅",
            cinema_url,
        ),
    ]

    content_html = wrap_editorial_post(schema_json=schema_json, body_blocks=body_blocks)
    hash_payload = {
        "schema_v": 2,
        "date": date_str,
        "matches": [
            (str(m.get("id") or ""), str(m.get("status") or ""), m.get("home_score"), m.get("away_score"))
            for m in match_list
        ],
        "leagues": sorted(
            (slug, len(_normalize_league_rows(v)[1]), (_normalize_league_rows(v)[1][0].get("points") if _normalize_league_rows(v)[1] else None))
            for slug, v in (standings_by_league or {}).items()
        ),
    }
    content_hash = hashlib.sha1(json.dumps(hash_payload, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]

    return {
        "slug": MATCHES_HUB_SLUG,
        "title": title,
        "content": content_html,
        "labels": labels,
        "content_hash": content_hash,
        "entities": entities[:12],
        "match_count": len(match_list),
        "leagues_count": leagues_count,
    }


def filter_verified_fresh_news(
    news_items: Sequence[Mapping[str, Any]],
    *,
    now: datetime | None = None,
    max_age_hours: int = 24,
    verified_sources: frozenset[str] = VERIFIED_TIER1_SOURCES,
) -> list[dict[str, Any]]:
    """Keep strictly fresh (<= max_age_hours) items from verified Tier-1 sources only."""
    ref_now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    cutoff = ref_now - timedelta(hours=max(1, int(max_age_hours)))
    allowed = {s.strip().lower() for s in verified_sources}

    kept: list[dict[str, Any]] = []
    seen_links: set[str] = set()
    for raw in news_items:
        if not isinstance(raw, Mapping):
            continue
        source = str(raw.get("source") or raw.get("source_name") or "").strip()
        if source.lower() not in allowed:
            continue
        pub_dt = _parse_iso_utc(raw.get("published_at"))
        if pub_dt is None or pub_dt < cutoff or pub_dt > ref_now + timedelta(hours=2):
            continue
        link = str(raw.get("link") or raw.get("source_url") or "").strip()
        title = str(raw.get("title") or "").strip()
        if not title or not link or link in seen_links:
            continue
        seen_links.add(link)
        normalized = dict(raw)
        normalized["source"] = source
        normalized["link"] = link
        normalized["published_at"] = pub_dt.isoformat()
        kept.append(normalized)

    kept.sort(key=lambda x: str(x.get("published_at") or ""), reverse=True)
    return kept


def generate_evergreen_verified_news_hub(
    news_items: Sequence[Mapping[str, Any]],
    *,
    date_str: str,
    seo_pack: Mapping[str, Any] | None = None,
    blog_url: str = DEFAULT_BLOG_URL,
    cinema_url: str = DEFAULT_CINEMA_URL,
    matches_hub_url: str = "",
    now: datetime | None = None,
    max_age_hours: int = 24,
    modified_iso: str = "",
) -> dict[str, Any]:
    """Generate the permanent Daily Verified Football News Hub HTML + JSON-LD."""
    ref_now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    fresh = filter_verified_fresh_news(news_items, now=ref_now, max_age_hours=max_age_hours)

    pack = (seo_pack or {}).get("news_hub") if isinstance((seo_pack or {}).get("news_hub"), Mapping) else {}
    title = str(
        pack.get("title")
        or f"أخبار الكرة اليوم {date_str}: آخر الأخبار العاجلة والموثقة والانتقالات — مدرج 360"
    )
    description = str(
        pack.get("meta_description")
        or f"أحدث أخبار كرة القدم اليوم {date_str} خلال آخر 24 ساعة من مصادر موثقة فقط (BBC Sport, ESPN, Sky Sports, FIFA)."
    )
    labels = list(pack.get("blogger_labels") or ["أخبار الكرة", "أخبار اليوم", "انتقالات اللاعبين"])
    stamp_iso = modified_iso or ref_now.isoformat()
    canonical_url = f"{blog_url.rstrip('/')}/{date_str[:4]}/{date_str[5:7]}/{NEWS_HUB_SLUG}.html"

    sources_used = sorted({str(item["source"]) for item in fresh})
    entities: list[str] = []
    cards_html: list[str] = []
    news_nodes: list[dict[str, Any]] = []

    for item in fresh[:20]:
        headline = str(item.get("title_ar") or item.get("title") or "").strip()
        summary = str(item.get("summary_ar") or item.get("summary") or "").strip()
        src_name = str(item["source"])
        src_url = str(item["link"])
        pub_iso = str(item["published_at"])
        for ent in item.get("entities") or ():
            val = str(ent or "").strip()
            if val and val not in entities:
                entities.append(val)

        cards_html.append(
            '<article class="m360-news-card">'
            f'<span class="m360-badge">مصدر موثق ✓ {html.escape(src_name)}</span> '
            f'<time datetime="{html.escape(pub_iso, quote=True)}" style="font-size:12px;color:var(--m360-muted);">{html.escape(pub_iso[:16].replace("T", " "))} UTC</time>'
            f"<h3>{html.escape(headline)}</h3>"
            f"<p>{html.escape(summary)}</p>"
            f'<a href="{html.escape(src_url, quote=True)}" rel="nofollow noopener" target="_blank" style="color:var(--m360-link);font-weight:700;font-size:13px;">'
            f"المصدر الرسمي: {html.escape(src_name)} ↗</a>"
            "</article>"
        )
        news_nodes.append(
            {
                "@type": "NewsArticle",
                "headline": headline,
                "datePublished": pub_iso,
                "dateModified": pub_iso,
                "inLanguage": "ar" if item.get("title_ar") else "en",
                "publisher": {"@type": "Organization", "name": src_name},
                "url": src_url,
            }
        )

    news_body = (
        f'<div class="m360-news-grid">{"".join(cards_html)}</div>'
        if cards_html
        else "<p>لم تصدر أخبار جديدة خلال آخر 24 ساعة من المصادر الموثقة المعتمدة. يتم التحديث تلقائياً كل صباح.</p>"
    )
    matches_link_html = (
        f'<p>⚽ طالع أيضاً: <a href="{html.escape(matches_hub_url, quote=True)}" style="color:var(--m360-link);font-weight:800;">'
        "جدول مباريات اليوم وترتيب الدوريات والهدافين</a></p>"
        if matches_hub_url
        else ""
    )
    keywords_chips = "".join(
        f'<span class="m360-chip">{html.escape(k)}</span>'
        for k in list(pack.get("primary_keywords") or [])[:8]
    )

    breadcrumbs = [
        ("الرئيسية", blog_url),
        ("أخبار الكرة الموثقة اليوم", canonical_url),
    ]
    schema_json = _build_collection_json_ld(
        name=title,
        description=description,
        url=canonical_url,
        modified_iso=stamp_iso,
        breadcrumb_items=breadcrumbs,
        list_items=news_nodes,
        blog_url=blog_url,
    )

    body_blocks = [
        f"<style>{_EXTRA_HUB_CSS}</style>",
        render_breadcrumb(breadcrumbs),
        render_editorial_hero(
            kicker=f"أخبار موثقة خلال 24 ساعة • {date_str}",
            title=title,
            lead_html=html.escape(description),
            published_iso=stamp_iso,
            meta_note=f"{len(fresh)} خبر موثق • {', '.join(sources_used) if sources_used else 'BBC / ESPN / Sky / FIFA'}",
        ),
        _render_cta_bar(
            "تابع مباريات اليوم مباشر والنتائج الحية على مركز البث الرياضي",
            "اذهب لمركز المباريات ⬅",
            cinema_url,
        ),
        render_aeo_answer_box(
            f"نشرة أخبار كرة القدم المحدثة بتاريخ <strong>{html.escape(date_str)}</strong> وتقتصر حصرياً على "
            f"الأخبار الجديدة خلال آخر {max_age_hours} ساعة من مصادر رياضية رسمية وموثقة "
            "(BBC Sport, ESPN, Sky Sports, FIFA)."
        ),
        render_editorial_section("أحدث أخبار كرة القدم الموثقة", news_body, section_id="verified-news"),
        render_editorial_section(
            "المصادر المعتمدة والروابط الداخلية",
            f'{matches_link_html}<p>المصادر المعتمدة: <strong>BBC Sport • ESPN • Sky Sports • FIFA</strong>.</p>'
            f'<div class="m360-chips">{keywords_chips}</div>',
            section_id="verified-sources",
        ),
        _render_cta_bar(
            "شاهد التغطية المباشرة ومركز المباريات على مدرج 360",
            "افتح موقع المشاهدة الآن ⬅",
            cinema_url,
        ),
    ]

    content_html = wrap_editorial_post(schema_json=schema_json, body_blocks=body_blocks)
    hash_payload = {
        "schema_v": 2,
        "date": date_str,
        "items": [(str(i["link"]), str(i["published_at"])) for i in fresh[:20]],
    }
    content_hash = hashlib.sha1(json.dumps(hash_payload, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]

    return {
        "slug": NEWS_HUB_SLUG,
        "title": title,
        "content": content_html,
        "labels": labels,
        "content_hash": content_hash,
        "entities": entities[:12],
        "news_count": len(fresh),
        "sources_used": sources_used,
    }
