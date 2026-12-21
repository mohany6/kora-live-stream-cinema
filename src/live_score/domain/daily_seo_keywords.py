# -*- coding: utf-8 -*-
"""Daily Arabic SEO Pack Generator (Keywords, Blogger Labels & Social Hashtags)."""

from __future__ import annotations

import re
from typing import Any, Mapping, Sequence

BASE_MATCHES_KEYWORDS: tuple[str, ...] = (
    "مباريات اليوم",
    "مباريات اليوم مباشر",
    "جدول مباريات اليوم",
    "ماتشات النهاردة",
    "نتائج مباريات اليوم",
    "ترتيب الدوري",
    "ترتيب الهدافين",
    "القنوات الناقلة والمفتوحة",
    "تشكيل",
    "تشكيلة",
)

BASE_NEWS_KEYWORDS: tuple[str, ...] = (
    "أخبار الكرة اليوم",
    "آخر أخبار كرة القدم",
    "أخبار الانتقالات والميركاتو",
    "إصابات اللاعبين",
    "تصريحات المدربين",
)

BASE_MAIN_SITE_KEYWORDS: tuple[str, ...] = (
    "مدرج 360",
    "مباريات اليوم مباشر",
    "نتائج المباريات لحظة بلحظة",
    "ترتيب الدوريات",
    "ترتيب الهدافين",
    "أخبار الكرة العالمية",
)

DEFAULT_MATCHES_LABELS: tuple[str, ...] = (
    "مباريات اليوم",
    "جدول المباريات",
    "ترتيب الدوري",
    "ترتيب الهدافين",
)

DEFAULT_NEWS_LABELS: tuple[str, ...] = (
    "أخبار الكرة",
    "أخبار اليوم",
    "انتقالات اللاعبين",
)

_MAX_BLOGGER_LABELS = 4
_MAX_BLOGGER_LABEL_BYTES = 160


def _dedupe(items: Sequence[str], *, limit: int | None = None) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for raw in items:
        clean = re.sub(r"\s+", " ", str(raw or "")).strip()
        if not clean:
            continue
        key = clean.lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(clean)
        if limit is not None and len(out) >= limit:
            break
    return out


def _cap_blogger_labels(
    items: Sequence[str],
    *,
    max_count: int = _MAX_BLOGGER_LABELS,
    max_utf8_bytes: int = _MAX_BLOGGER_LABEL_BYTES,
) -> list[str]:
    """Select up to max_count unique labels whose combined UTF-8 byte length stays safe for Blogger API v3."""
    deduped = _dedupe(items)
    selected: list[str] = []
    for label in deduped:
        candidate = [*selected, label]
        if len(", ".join(candidate).encode("utf-8")) > max_utf8_bytes:
            continue
        selected.append(label)
        if len(selected) >= max_count:
            break
    return selected


def _to_hashtag(label: str) -> str:
    clean = re.sub(r"[^\w\u0600-\u06FF\s]", "", str(label or "")).strip()
    clean = re.sub(r"\s+", "_", clean)
    return f"#{clean}" if clean else ""


def _extract_match_entities(matches: Sequence[Mapping[str, Any]]) -> tuple[list[str], list[str]]:
    clubs: list[str] = []
    leagues: list[str] = []
    for m in matches:
        home = str(m.get("home_team_ar") or m.get("home_team") or "").strip()
        away = str(m.get("away_team_ar") or m.get("away_team") or "").strip()
        if home:
            clubs.append(home)
        if away:
            clubs.append(away)
        comp = str(m.get("competition_ar") or m.get("competition") or "").strip()
        if comp:
            leagues.append(comp)
    return _dedupe(clubs, limit=12), _dedupe(leagues, limit=8)


def _extract_news_entities(news_items: Sequence[Mapping[str, Any]]) -> list[str]:
    entities: list[str] = []
    for item in news_items:
        for ent in item.get("entities") or ():
            val = str(ent or "").strip()
            if val:
                entities.append(val)
        cat = str(item.get("category") or "").strip()
        cat_map = {
            "injury": "إصابات اللاعبين",
            "lineup": "تشكيل المباريات",
            "press_conference": "تصريحات المدربين",
            "transfer": "الميركاتو",
            "match_preview": "قمة اليوم",
        }
        if cat in cat_map:
            entities.append(cat_map[cat])
    return _dedupe(entities, limit=10)


def build_daily_seo_pack(
    matches: Sequence[Mapping[str, Any]],
    news_items: Sequence[Mapping[str, Any]],
    standings_by_league: Mapping[str, Any],
    *,
    date_str: str,
) -> dict[str, Any]:
    """Generate a daily DMCA-safe Arabic SEO pack for both living hubs and the main site."""
    club_entities, league_entities = _extract_match_entities(matches)
    standings_leagues = _dedupe(
        [
            str(v.get("league_ar") or k).strip()
            if isinstance(v, Mapping)
            else str(k).strip()
            for k, v in (standings_by_league or {}).items()
        ],
        limit=10,
    )
    all_leagues = _dedupe([*league_entities, *standings_leagues], limit=10)
    news_entities = _extract_news_entities(news_items)

    top_clubs_snippet = " و".join(club_entities[:4]) if club_entities else "أبرز الأندية الأوروبية والعربية"
    top_league_label = all_leagues[0] if all_leagues else "الدوريات الكبرى"

    matches_title = (
        f"مباريات اليوم مباشر {date_str}: جدول المواعيد، القنوات الناقلة، ترتيب الدوريات والهدافين"
        + (f" — {club_entities[0]} ضد {club_entities[1]}" if len(club_entities) >= 2 else "")
    )
    matches_desc = (
        f"جدول مباريات اليوم {date_str} بتوقيت القاهرة ومكة والمغرب مع نتائج المباريات، "
        f"القنوات الناقلة والمفتوحة، ترتيب {top_league_label} والدوريات الكبرى وترتيب الهدافين والإحصائيات."
    )
    matches_secondary = _dedupe(
        [
            *[f"ترتيب {lg}" for lg in standings_leagues[:6]],
            *[f"موعد مباراة {c}" for c in club_entities[:6]],
            *all_leagues[:6],
        ],
        limit=16,
    )
    matches_labels = _cap_blogger_labels(
        [*DEFAULT_MATCHES_LABELS, *all_leagues[:3], *club_entities[:3]],
    )
    matches_hashtags = _dedupe(
        [
            _to_hashtag(t)
            for t in (
                "مباريات اليوم",
                "جدول المباريات",
                "ترتيب الدوري",
                "ترتيب الهدافين",
                "مدرج 360",
                *club_entities[:4],
                *all_leagues[:2],
            )
            if _to_hashtag(t)
        ],
        limit=10,
    )

    news_title = (
        f"أخبار الكرة اليوم {date_str}: آخر الأخبار العاجلة والموثقة والانتقالات — مدرج 360"
    )
    news_desc = (
        f"ملخص أحدث أخبار كرة القدم اليوم {date_str} خلال آخر 24 ساعة من مصادر عالمية موثقة "
        f"(BBC Sport, ESPN, Sky Sports, FIFA): {top_clubs_snippet} والميركاتو والإصابات."
    )
    news_secondary = _dedupe(
        [
            *news_entities,
            *[f"أخبار {c}" for c in club_entities[:4]],
            "أخبار الدوري الإنجليزي",
            "أخبار الدوري الإسباني",
            "أخبار دوري أبطال أوروبا",
        ],
        limit=14,
    )
    news_labels = _cap_blogger_labels(
        [*DEFAULT_NEWS_LABELS, *news_entities[:4], *club_entities[:3]],
    )
    news_hashtags = _dedupe(
        [
            _to_hashtag(t)
            for t in (
                "أخبار الكرة",
                "الميركاتو",
                "كرة القدم",
                "مدرج 360",
                *news_entities[:3],
                *club_entities[:3],
            )
            if _to_hashtag(t)
        ],
        limit=10,
    )

    main_title = f"مدرج 360 | مباريات اليوم مباشر {date_str} وترتيب الدوريات وأخبار الكرة الموثقة"
    main_desc = (
        f"مدرج 360 - جدول مباريات اليوم {date_str} بتوقيت القاهرة ومكة والمغرب، نتائج المباريات، "
        f"القنوات الناقلة والمفتوحة، ترتيب الدوريات والهدافين وأحدث أخبار الكرة الموثقة."
    )
    main_focus_keywords = _dedupe(
        [*BASE_MAIN_SITE_KEYWORDS, *club_entities[:4], *all_leagues[:4]],
        limit=14,
    )
    main_hashtags = _dedupe(
        [
            _to_hashtag(t)
            for t in ("مدرج 360", "مباريات اليوم", "نتائج مباشرة", "ترتيب الدوري", "أخبار الكرة", *club_entities[:3])
            if _to_hashtag(t)
        ],
        limit=8,
    )

    return {
        "date": date_str,
        "matches_hub": {
            "title": matches_title,
            "meta_description": matches_desc,
            "primary_keywords": list(BASE_MATCHES_KEYWORDS),
            "secondary_keywords": matches_secondary,
            "blogger_labels": matches_labels,
            "social_hashtags": matches_hashtags,
        },
        "news_hub": {
            "title": news_title,
            "meta_description": news_desc,
            "primary_keywords": list(BASE_NEWS_KEYWORDS),
            "secondary_keywords": news_secondary,
            "blogger_labels": news_labels,
            "social_hashtags": news_hashtags,
        },
        "main_site": {
            "recommended_title": main_title,
            "recommended_description": main_desc,
            "daily_focus_keywords": main_focus_keywords,
            "social_hashtags": main_hashtags,
        },
    }
