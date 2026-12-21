# -*- coding: utf-8 -*-
"""Curated Sports RSS/Atom Aggregator, Relevance Scorer, and Deduplicator."""

from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Callable, Mapping, Sequence
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import requests

DEFAULT_RSS_FEEDS: tuple[tuple[str, str], ...] = (
    ("ESPN", "https://www.espn.com/espn/rss/soccer/news"),
    ("BBC Sport", "https://feeds.bbci.co.uk/sport/football/rss.xml"),
    ("Sky Sports", "https://www.skysports.com/rss/12040"),
    ("FIFA", "https://www.fifa.com/rss-feeds/news"),
)

VERIFIED_TIER1_SOURCES: frozenset[str] = frozenset({"ESPN", "BBC Sport", "Sky Sports", "FIFA"})

_CLUB_ALIASES: dict[str, tuple[str, ...]] = {
    "ريال مدريد": ("real madrid", "ريال مدريد", "bellingham", "mbappe", "vinicius", "ancelotti"),
    "برشلونة": ("barcelona", "barca", "برشلونة", "yamal", "raphinha", "lewandowski", "flick"),
    "مانشستر سيتي": ("manchester city", "man city", "مانشستر سيتي", "haaland", "guardiola"),
    "ليفربول": ("liverpool", "ليفربول", "salah", "arne slot"),
    "أرسنال": ("arsenal", "أرسنال", "saka", "arteta"),
    "مانشستر يونايتد": ("manchester united", "man utd", "مانشستر يونايتد", "amorim"),
    "تشيلسي": ("chelsea", "تشيلسي", "palmer"),
    "بايرن ميونخ": ("bayern", "بايرن ميونخ", "kane", "musiala"),
    "باريس سان جيرمان": ("paris saint-germain", "psg", "باريس سان جيرمان"),
    "إنتر ميلان": ("inter milan", "inter", "إنتر ميلان"),
    "ميلان": ("ac milan", "ميلان"),
    "يوفنتوس": ("juventus", "يوفنتوس"),
    "أتلتيكو مدريد": ("atletico madrid", "أتلتيكو مدريد"),
    "الهلال": ("al hilal", "al-hilal", "الهلال"),
    "النصر": ("al nassr", "al-nassr", "النصر", "ronaldo"),
    "الأهلي": ("al ahly", "الأهلي"),
    "الزمالك": ("zamalek", "الزمالك"),
}

_CATEGORY_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("injury", ("injury", "injured", "ruled out", "hamstring", "acl", "fitness", "sidelined", "إصابة", "غياب")),
    ("lineup", ("lineup", "starting xi", "team news", "squad", "tactical", "تشكيل", "القائمة")),
    ("press_conference", ("press conference", "manager", "coach", "reveals", "warns", "مؤتمر", "تصريحات")),
    ("transfer", ("transfer", "sign", "deal", "bid", "contract", "loan", "انتقالات", "صفقة", "تعاقد")),
    ("match_preview", ("preview", "clash", "derby", "champions league", "مواجهة", "قمة")),
)

_UTM_KEYS = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "fbclid", "gclid"}


def _canonicalize_url(raw_url: str) -> str:
    clean = (raw_url or "").strip()
    if not clean:
        return ""
    parts = urlsplit(clean)
    kept_q = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k.lower() not in _UTM_KEYS]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(kept_q), ""))


def _strip_ns(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower() if "}" in tag else tag.lower()


def _parse_pub_date(raw: str) -> str:
    clean = (raw or "").strip()
    if not clean:
        return datetime.now(timezone.utc).isoformat()
    try:
        dt = datetime.fromisoformat(clean.replace("Z", "+00:00"))
        return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).isoformat()
    except ValueError:
        pass
    try:
        dt2 = parsedate_to_datetime(clean)
        return (dt2 if dt2.tzinfo else dt2.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).isoformat()
    except (TypeError, ValueError):
        return datetime.now(timezone.utc).isoformat()


def parse_rss_or_atom_xml(xml_text: str, *, source_name: str = "RSS") -> list[dict[str, Any]]:
    """Parse RSS 2.0 or Atom XML safely using stdlib ElementTree."""
    if not xml_text or not xml_text.strip():
        return []
    try:
        root = ET.fromstring(xml_text.strip())
    except ET.ParseError:
        return []

    items: list[dict[str, Any]] = []
    root_name = _strip_ns(root.tag)

    if root_name == "feed":
        for entry in root:
            if _strip_ns(entry.tag) != "entry":
                continue
            title = ""
            link = ""
            summary = ""
            pub = ""
            image_url = ""
            for child in entry:
                cname = _strip_ns(child.tag)
                if cname == "title":
                    title = (child.text or "").strip()
                elif cname == "link":
                    rel = (child.attrib.get("rel") or "alternate").lower()
                    href = (child.attrib.get("href") or child.text or "").strip()
                    if href and (not link or rel == "alternate"):
                        link = href
                elif cname in {"summary", "content"} and not summary:
                    summary = re.sub(r"<[^>]+>", " ", (child.text or "")).strip()
                elif cname in {"updated", "published"} and not pub:
                    pub = (child.text or "").strip()
                elif cname in {"content", "thumbnail"} and child.attrib.get("url"):
                    image_url = child.attrib["url"].strip()
            clean_link = _canonicalize_url(link)
            if title and clean_link:
                items.append(
                    {
                        "title": title,
                        "link": clean_link,
                        "summary": summary[:500],
                        "published_at": _parse_pub_date(pub),
                        "image_url": image_url,
                        "source": source_name,
                        "category": classify_news_category(title, summary),
                    }
                )
        return items

    channel = next((c for c in root if _strip_ns(c.tag) == "channel"), root)
    for node in channel:
        if _strip_ns(node.tag) != "item":
            continue
        title = ""
        link = ""
        summary = ""
        pub = ""
        image_url = ""
        for child in node:
            cname = _strip_ns(child.tag)
            if cname == "title":
                title = (child.text or "").strip()
            elif cname == "link":
                link = (child.text or "").strip()
            elif cname == "description":
                summary = re.sub(r"<[^>]+>", " ", (child.text or "")).strip()
            elif cname in {"pubdate", "date"}:
                pub = (child.text or "").strip()
            elif cname in {"content", "thumbnail", "enclosure"} and child.attrib.get("url"):
                if not image_url:
                    image_url = child.attrib["url"].strip()
        clean_link = _canonicalize_url(link)
        if title and clean_link:
            items.append(
                {
                    "title": title,
                    "link": clean_link,
                    "summary": summary[:500],
                    "published_at": _parse_pub_date(pub),
                    "image_url": image_url,
                    "source": source_name,
                    "category": classify_news_category(title, summary),
                }
            )
    return items


def classify_news_category(title: str, summary: str) -> str:
    """Classify a football news story into injury/lineup/press_conference/transfer/match_preview/general."""
    hay = f"{title or ''} {summary or ''}".lower()
    for category, keywords in _CATEGORY_KEYWORDS:
        if any(kw in hay for kw in keywords):
            return category
    return "general"


def compute_news_fingerprint(url: str, title: str) -> str:
    """Return deterministic SHA-1 fingerprint for URL + normalized title deduplication."""
    norm_url = _canonicalize_url(url).lower()
    norm_title = re.sub(r"\W+", " ", (title or "").lower()).strip()
    raw = f"{norm_url}|{norm_title}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:20]


def score_news_relevance(
    item: Mapping[str, Any],
    *,
    todays_matches: Sequence[Mapping[str, Any]] = (),
) -> int:
    """Score RSS news item by club prestige, category urgency, and overlap with today's fixtures."""
    hay = f"{item.get('title', '')} {item.get('summary', '')}".lower()
    score = 10

    cat = str(item.get("category") or "general")
    cat_weights = {
        "injury": 35,
        "lineup": 35,
        "press_conference": 25,
        "transfer": 20,
        "match_preview": 20,
        "general": 5,
    }
    score += cat_weights.get(cat, 5)

    matched_ar_clubs: set[str] = set()
    for ar_name, aliases in _CLUB_ALIASES.items():
        if any(alias in hay for alias in aliases):
            score += 40
            matched_ar_clubs.add(ar_name)

    for m in todays_matches:
        home = str(m.get("home_team") or m.get("home_team_ar") or "")
        away = str(m.get("away_team") or m.get("away_team_ar") or "")
        if home in matched_ar_clubs or away in matched_ar_clubs:
            score += 45
            break

    return score


def select_top_news_candidates(
    items: Sequence[Mapping[str, Any]],
    *,
    todays_matches: Sequence[Mapping[str, Any]] = (),
    published_fingerprints: set[str] | None = None,
    limit: int = 5,
) -> list[dict[str, Any]]:
    """Deduplicate, score, and select top breaking news candidates."""
    seen = set(published_fingerprints or set())
    candidates: list[dict[str, Any]] = []
    for raw in items:
        fp = compute_news_fingerprint(str(raw.get("link") or ""), str(raw.get("title") or ""))
        if fp in seen:
            continue
        seen.add(fp)
        enriched = dict(raw)
        enriched["fingerprint"] = fp
        enriched["relevance_score"] = score_news_relevance(enriched, todays_matches=todays_matches)
        candidates.append(enriched)

    candidates.sort(key=lambda x: (int(x.get("relevance_score", 0)), str(x.get("published_at", ""))), reverse=True)
    return candidates[: max(0, int(limit))]


def fetch_rss_feeds(
    feed_urls: Sequence[str] | None = None,
    *,
    fetch_fn: Callable[[str], str] | None = None,
    timeout: int = 12,
) -> list[dict[str, Any]]:
    """Fetch and parse multiple RSS/Atom feeds with per-feed fault isolation."""
    targets: list[tuple[str, str]] = []
    if feed_urls:
        for idx, url in enumerate(feed_urls, start=1):
            clean = str(url or "").strip()
            if clean:
                low = clean.lower()
                label = (
                    "ESPN"
                    if "espn" in low
                    else (
                        "BBC Sport"
                        if "bbc" in low
                        else (
                            "Sky Sports"
                            if "sky" in low
                            else ("FIFA" if "fifa.com" in low else f"Feed-{idx}")
                        )
                    )
                )
                targets.append((label, clean))
    else:
        targets = list(DEFAULT_RSS_FEEDS)

    all_items: list[dict[str, Any]] = []
    for source_name, url in targets:
        try:
            if fetch_fn is not None:
                xml_text = fetch_fn(url)
            else:
                resp = requests.get(url, headers={"User-Agent": "Modaraj360Bot/1.0"}, timeout=timeout)
                resp.raise_for_status()
                xml_text = resp.text
            all_items.extend(parse_rss_or_atom_xml(xml_text, source_name=source_name))
        except Exception:
            continue
    return all_items
