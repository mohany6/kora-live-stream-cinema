"""Official YouTube RSS highlight aggregator for Modaraj 360 (مدرج 360).

Fetches official match highlights and goal recaps from verified league, club,
and broadcaster YouTube Atom RSS feeds without requiring API keys or quotas,
and matches them to fixtures while strictly respecting ``playableInEmbed``.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
import logging
import re
from typing import Any, Mapping, Sequence
import urllib.request
import xml.etree.ElementTree as ET

logger = logging.getLogger(__name__)

_ATOM_NS = "{http://www.w3.org/2005/Atom}"
_YT_NS = "{http://www.youtube.com/xml/schemas/2015}"
_MEDIA_NS = "{http://search.yahoo.com/mrss/}"

_HIGHLIGHT_KEYWORDS = (
    "highlight",
    "highlights",
    "goals",
    "goal",
    "recap",
    "resumen",
    "résumé",
    "sintesi",
    "extended",
    "أهداف",
    "اهداف",
    "ملخص",
    "رباعية",
    "ثلاثية",
    "ثنائية",
)

# Bilingual aliases so Arabic match names match English/Spanish/Arabic video titles
_TEAM_ALIASES: tuple[tuple[str, ...], ...] = (
    ("برشلونة", "barcelona", "barca", "fcb"),
    ("ريال مدريد", "real madrid", "madrid"),
    ("مانشستر سيتي", "manchester city", "man city", "city"),
    ("مانشستر يونايتد", "manchester united", "man united", "man utd"),
    ("أرسنال", "ارسنال", "arsenal"),
    ("ليفربول", "liverpool"),
    ("تشيلسي", "chelsea"),
    ("توتنهام", "tottenham", "spurs"),
    ("أستون فيلا", "استون فيلا", "aston villa"),
    ("بايرن ميونخ", "bayern munich", "bayern munchen", "bayern", "fc bayern"),
    ("بوروسيا دورتموند", "dortmund", "bvb", "borussia dortmund"),
    ("لايبزيج", "rb leipzig", "leipzig"),
    ("شتوتغارت", "stuttgart", "vfb stuttgart"),
    ("باريس سان جيرمان", "paris saint-germain", "paris saint germain", "psg", "paris"),
    ("ليل", "lille", "losc"),
    ("لانس", "lens", "rc lens"),
    ("أتلتيكو مدريد", "اتلتيكو مدريد", "atletico madrid", "atlético madrid", "atletico"),
    ("فياريال", "villarreal"),
    ("ريال بيتيس", "real betis", "betis"),
    ("إنتر ميلان", "انتر ميلان", "إنتر", "انتر", "inter milan", "internazionale", "inter"),
    ("ميلان", "ac milan", "milan"),
    ("يوفنتوس", "juventus", "juve"),
    ("نابولي", "napoli"),
    ("روما", "as roma", "roma"),
    ("كومو", "como"),
    ("سبورتنغ لشبونة", "sporting cp", "sporting lisbon", "sporting"),
    ("بورتو", "fc porto", "porto"),
    ("أيندهوفن", "ايندهوفن", "psv eindhoven", "psv"),
    ("فينورد", "feyenoord"),
    ("كلوب بروج", "club brugge", "brugge"),
    ("سلافيا براغ", "slavia prague", "slavia praha", "slavia"),
    ("شاختار دونيتسك", "shakhtar donetsk", "shakhtar"),
    ("سلوفان براتيسلافا", "slovan bratislava", "slovan"),
    ("فنربخشة", "fenerbahce", "fenerbahçe"),
    ("غلطة سراي", "galatasaray"),
    ("أيك أثينا", "aek athens", "aek"),
    ("بودو/غليمت", "bodo/glimt", "bodo glimt", "bodø/glimt"),
    ("لاسك لينز", "lask linz", "lask"),
    ("فايكنغ", "viking fk", "viking"),
    ("صباح إف كيه", "sabah fk", "sabah"),
    ("الهلال", "al hilal", "al-hilal"),
    ("النصر", "al nassr", "al-nassr"),
    ("الاتحاد", "al ittihad", "al-ittihad"),
    ("الأهلي", "الاهلي", "al ahly", "al ahli"),
    ("الزمالك", "zamalek"),
)


@dataclass(frozen=True)
class OfficialChannel:
    """Verified official YouTube channel metadata."""

    handle: str
    channel_id: str
    display_name: str
    embeddable: bool
    language: str
    club_aliases: tuple[str, ...] = ()


OFFICIAL_CHANNELS: tuple[OfficialChannel, ...] = (
    OfficialChannel("@UEFA", "UCyGa1YEx9ST66rYrJTGIKOw", "UEFA", True, "en"),
    OfficialChannel("@LaLiga", "UCTv-XvfzLX3i4IGWAm4sbmA", "LaLiga", True, "es"),
    OfficialChannel("@seriea", "UCBJeMCIeLQos7wacox4hmLQ", "Serie A", True, "en"),
    OfficialChannel("@bundesliga", "UC6UL29enLNe4mqwTfAyeNuw", "Bundesliga", True, "en"),
    OfficialChannel("@Ligue1", "UCQsH5XtIc9hONE1BQjucM0g", "Ligue 1", True, "fr"),
    OfficialChannel(
        "@FCBarcelona",
        "UC14UlmYlSNiQCBe9Eookf_A",
        "FC Barcelona",
        True,
        "en",
        ("برشلونة", "barcelona", "barca"),
    ),
    OfficialChannel(
        "@realmadrid",
        "UCWV3obpZVGgJ3j9FVhEjF2Q",
        "Real Madrid",
        True,
        "en",
        ("ريال مدريد", "real madrid"),
    ),
    OfficialChannel(
        "@mancity",
        "UCkzCjdRMrW2vXLx8mvPVLdQ",
        "Manchester City",
        True,
        "en",
        ("مانشستر سيتي", "manchester city", "man city"),
    ),
    OfficialChannel(
        "@Arsenal",
        "UCpryVRk_VDudG8SHXgWcG0w",
        "Arsenal",
        True,
        "en",
        ("أرسنال", "ارسنال", "arsenal"),
    ),
    OfficialChannel(
        "@LiverpoolFC",
        "UC9LQwHZoucFT94I2h6JOcjw",
        "Liverpool FC",
        True,
        "en",
        ("ليفربول", "liverpool"),
    ),
    OfficialChannel(
        "@fcbayern",
        "UCZkcxFIsqW5htimoUQKA0iA",
        "FC Bayern Munich",
        True,
        "de",
        ("بايرن ميونخ", "bayern munich", "bayern"),
    ),
    OfficialChannel("@thmanyahsports", "UCj-2hfXdYPPNcLqcBeW3y8g", "رياضة ثمانية", True, "ar"),
    OfficialChannel("@SPL_EN", "UCDuG5AfFTqdL0oh8Whnusxg", "Saudi Pro League", True, "en"),
    # Empirically verified playableInEmbed=false — render strictly as outbound preview card
    OfficialChannel("@beINSPORTS", "UCJUCcJUeh0Cz2xyKwkw5Q1w", "beIN SPORTS", False, "ar"),
)


@dataclass(frozen=True)
class HighlightVideo:
    """Normalized official YouTube highlight item."""

    video_id: str
    title: str
    channel_name: str
    channel_handle: str
    embeddable: bool
    embed_url: str | None
    watch_url: str
    thumbnail_url: str
    published_at: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _normalize_text(value: str) -> str:
    text = (value or "").strip().lower()
    text = text.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
    text = text.replace("ة", "ه").replace("ى", "ي")
    text = re.sub(r"[^\w\s/\-]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _parse_iso_dt(raw: str | None) -> datetime | None:
    if not raw or not isinstance(raw, str):
        return None
    clean = raw.strip()
    if clean.endswith("Z"):
        clean = clean[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(clean)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


def _extract_team_aliases(team_name_ar: str, team_name_en: str = "") -> set[str]:
    candidates = {_normalize_text(team_name_ar), _normalize_text(team_name_en)}
    candidates.discard("")
    expanded = set(candidates)
    for group in _TEAM_ALIASES:
        norm_group = {_normalize_text(alias) for alias in group}
        if any(c and (c in norm_group or any(c in g or g in c for g in norm_group if len(g) >= 4)) for c in candidates):
            expanded.update(norm_group)
    return {a for a in expanded if len(a) >= 3}


def _contains_alias(normalized_title: str, aliases: set[str]) -> bool:
    padded = f" {normalized_title} "
    for alias in aliases:
        if f" {alias} " in padded:
            return True
        if len(alias) >= 5 and alias in normalized_title:
            return True
    return False


def parse_youtube_rss(xml_text: str, channel: OfficialChannel) -> list[HighlightVideo]:
    """Parse a YouTube Atom RSS XML payload into normalized HighlightVideo items."""
    if not xml_text or not xml_text.strip():
        return []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        logger.warning("Failed to parse YouTube RSS for %s: %s", channel.handle, exc)
        return []

    items: list[HighlightVideo] = []
    for entry in root.findall(f"{_ATOM_NS}entry"):
        vid_el = entry.find(f"{_YT_NS}videoId")
        title_el = entry.find(f"{_ATOM_NS}title")
        pub_el = entry.find(f"{_ATOM_NS}published")
        if vid_el is None or not (vid_el.text or "").strip():
            continue
        vid = vid_el.text.strip()
        title = (title_el.text or "").strip() if title_el is not None else ""
        published_at = (pub_el.text or "").strip() if pub_el is not None else ""

        thumb_url = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
        media_group = entry.find(f"{_MEDIA_NS}group")
        if media_group is not None:
            thumb_el = media_group.find(f"{_MEDIA_NS}thumbnail")
            if thumb_el is not None and thumb_el.attrib.get("url"):
                thumb_url = thumb_el.attrib["url"].strip()

        items.append(
            HighlightVideo(
                video_id=vid,
                title=title,
                channel_name=channel.display_name,
                channel_handle=channel.handle,
                embeddable=channel.embeddable,
                embed_url=f"https://www.youtube.com/embed/{vid}" if channel.embeddable else None,
                watch_url=f"https://www.youtube.com/watch?v={vid}",
                thumbnail_url=thumb_url,
                published_at=published_at,
            )
        )
    return items


def fetch_official_channel_videos(
    channels: Sequence[OfficialChannel] = OFFICIAL_CHANNELS,
    *,
    timeout: float = 6.0,
    max_workers: int = 6,
) -> list[HighlightVideo]:
    """Concurrently fetch Atom RSS videos from all configured official channels."""
    collected: list[HighlightVideo] = []

    def _fetch_one(ch: OfficialChannel) -> list[HighlightVideo]:
        rss_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={ch.channel_id}"
        req = urllib.request.Request(rss_url, headers={"User-Agent": "Mozilla/5.0 (Modaraj360/1.0)"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if getattr(resp, "status", 200) != 200:
                return []
            xml_text = resp.read().decode("utf-8", errors="replace")
        return parse_youtube_rss(xml_text, ch)

    with ThreadPoolExecutor(max_workers=max(1, min(max_workers, len(channels) or 1))) as pool:
        futures = {pool.submit(_fetch_one, ch): ch for ch in channels}
        for fut in as_completed(futures):
            ch = futures[fut]
            try:
                collected.extend(fut.result())
            except Exception as exc:  # noqa: BLE001
                logger.warning("YouTube RSS fetch failed for %s: %s", ch.handle, exc)

    return collected


def _team_names_from_match(match: Mapping[str, Any]) -> tuple[str, str, str, str]:
    ht = match.get("home_team") if isinstance(match.get("home_team"), Mapping) else {}
    at = match.get("away_team") if isinstance(match.get("away_team"), Mapping) else {}
    home_ar = str(ht.get("name_ar") or match.get("home") or "")
    home_en = str(ht.get("name_en") or "")
    away_ar = str(at.get("name_ar") or match.get("away") or "")
    away_en = str(at.get("name_en") or "")
    return home_ar, home_en, away_ar, away_en


def match_highlights_to_fixture(
    match: Mapping[str, Any],
    videos: Sequence[HighlightVideo],
    *,
    max_results: int = 3,
) -> list[dict[str, Any]]:
    """Match official highlight videos to a single fixture dict."""
    home_ar, home_en, away_ar, away_en = _team_names_from_match(match)
    home_aliases = _extract_team_aliases(home_ar, home_en)
    away_aliases = _extract_team_aliases(away_ar, away_en)
    if not home_aliases or not away_aliases:
        return []

    kickoff_dt = _parse_iso_dt(
        str(match.get("kickoff_utc") or match.get("start_time") or match.get("date") or "")
    )

    scored: list[tuple[int, bool, HighlightVideo]] = []
    seen_ids: set[str] = set()

    for video in videos:
        if video.video_id in seen_ids:
            continue
        norm_title = _normalize_text(video.title)
        if not norm_title:
            continue

        pub_dt = _parse_iso_dt(video.published_at)
        if kickoff_dt and pub_dt:
            delta = pub_dt - kickoff_dt
            if delta < timedelta(hours=-6) or delta > timedelta(days=7):
                continue

        has_home = _contains_alias(norm_title, home_aliases)
        has_away = _contains_alias(norm_title, away_aliases)
        has_kw = any(_normalize_text(kw) in norm_title for kw in _HIGHLIGHT_KEYWORDS)

        score = 0
        if has_home and has_away:
            score = 100 + (15 if has_kw else 0)
        elif (has_home or has_away) and has_kw:
            # Allow official club channels when mentioning highlight/goal/recap near kickoff
            club_match = any(
                ch.handle == video.channel_handle
                and ch.club_aliases
                and (
                    any(_normalize_text(a) in home_aliases for a in ch.club_aliases)
                    or any(_normalize_text(a) in away_aliases for a in ch.club_aliases)
                )
                for ch in OFFICIAL_CHANNELS
            )
            if club_match:
                score = 65

        if score > 0:
            seen_ids.add(video.video_id)
            scored.append((score, video.embeddable, video))

    # Highest score first, then embeddable=True first so primary iframe is playable
    scored.sort(key=lambda item: (item[0], 1 if item[1] else 0), reverse=True)
    return [item[2].to_dict() for item in scored[:max_results]]


def attach_official_highlights(
    matches: list[dict[str, Any]],
    *,
    videos: Sequence[HighlightVideo] | None = None,
    fetch_if_none: bool = True,
) -> int:
    """Enrich serialized match dicts in-place with official highlight videos.

    Only ``embeddable=True`` clips populate ``highlight_embed_url``,
    ``highlight_thumbnail_url``, and ``highlight_published_at``.
    """
    pool_videos = list(videos) if videos is not None else (fetch_official_channel_videos() if fetch_if_none else [])
    if not pool_videos:
        return 0

    enriched = 0
    for match in matches:
        matched = match_highlights_to_fixture(match, pool_videos)
        if not matched:
            continue
        match["highlight_videos"] = matched
        playable = next((v for v in matched if v.get("embeddable") and v.get("embed_url")), None)
        if playable:
            match["highlight_embed_url"] = playable["embed_url"]
            match["highlight_thumbnail_url"] = playable["thumbnail_url"]
            match["highlight_published_at"] = playable["published_at"]
        else:
            match["highlight_embed_url"] = None
        enriched += 1

    return enriched
