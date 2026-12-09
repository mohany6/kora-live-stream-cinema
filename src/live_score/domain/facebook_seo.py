# -*- coding: utf-8 -*-
"""Facebook Page SEO Optimizer, UTM First-Comment Builder & Anti-Spam Pacing."""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any, Mapping, Sequence
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from live_score.domain.facebook_caption import sanitize_clean_facebook_text

_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_HASHTAG_RE = re.compile(r"#[^\s#]+")


def build_utm_url(
    base_url: str,
    *,
    campaign: str,
    source: str = "facebook",
    medium: str = "first_comment",
) -> str:
    """Attach UTM attribution query parameters cleanly to a Blogger or Match Center URL."""
    clean = (base_url or "").strip()
    if not clean:
        return ""
    parts = urlsplit(clean)
    query_pairs = dict(parse_qsl(parts.query, keep_blank_values=True))
    query_pairs.update(
        {
            "utm_source": source,
            "utm_medium": medium,
            "utm_campaign": campaign,
        }
    )
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query_pairs), parts.fragment))


def _format_hashtag(raw: str) -> str:
    token = re.sub(r"\s+", "_", raw.strip().lstrip("#"))
    token = re.sub(r"[^\w\u0600-\u06FF]", "", token)
    return f"#{token}" if token else ""


def optimize_facebook_caption(
    raw_caption: str,
    *,
    entities: Sequence[str] = (),
    cta_question: str = "",
    hashtags: Sequence[str] = (),
    max_hashtags: int = 5,
) -> str:
    """Produce an algorithm-safe, search-optimized Arabic Facebook caption (zero URLs in body)."""
    cleaned = sanitize_clean_facebook_text(raw_caption or "")

    # Ensure primary search entities appear within the first 125 chars above "See More".
    clean_entities = [e.strip() for e in entities if e and e.strip()]
    head_125 = cleaned[:125]
    missing_in_head = [e for e in clean_entities[:3] if e not in head_125]
    if missing_in_head:
        prefix = " | ".join(missing_in_head)
        cleaned = f"{prefix}: {cleaned}" if cleaned else prefix

    parts: list[str] = [cleaned]

    if cta_question and cta_question.strip():
        q = cta_question.strip()
        if q not in cleaned:
            parts.append(f"👇 {q}")

    if "أول تعليق" not in cleaned:
        parts.append("📌 التفاصيل والرابط الكامل في أول تعليق ↓")

    formatted_tags: list[str] = []
    seen_tags: set[str] = set()
    for tag in hashtags:
        ft = _format_hashtag(tag)
        if ft and ft not in seen_tags:
            seen_tags.add(ft)
            formatted_tags.append(ft)
        if len(formatted_tags) >= max_hashtags:
            break

    if formatted_tags:
        parts.append(" ".join(formatted_tags))

    return sanitize_clean_facebook_text("\n\n".join(p for p in parts if p))


def score_facebook_seo(
    caption: str,
    *,
    entities: Sequence[str] = (),
    first_comment: str = "",
) -> dict[str, Any]:
    """Score a Facebook post + first comment for Facebook Search & Feed SEO (0-100)."""
    issues: list[str] = []
    text = caption or ""

    has_url_in_body = bool(_URL_RE.search(text))
    if has_url_in_body:
        issues.append("url_in_caption_body")

    score = 0
    # 1. Zero links in caption body (30 pts)
    if not has_url_in_body:
        score += 30

    # 2. Entities in first 125 chars (25 pts)
    head_125 = text[:125]
    clean_entities = [e.strip() for e in entities if e and e.strip()]
    if clean_entities:
        hits = sum(1 for e in clean_entities[:3] if e in head_125)
        if hits >= min(2, len(clean_entities)):
            score += 25
        elif hits >= 1:
            score += 15
        else:
            issues.append("entities_missing_in_first_125_chars")
    else:
        score += 15

    # 3. Conversational CTA question (15 pts)
    if "؟" in text or "?" in text:
        score += 15
    else:
        issues.append("missing_cta_question")

    # 4. 3-5 focused Arabic hashtags (15 pts)
    tags = _HASHTAG_RE.findall(text)
    if 3 <= len(tags) <= 5:
        score += 15
    elif 1 <= len(tags) <= 6:
        score += 8
    else:
        issues.append("suboptimal_hashtag_count")

    # 5. First comment UTM attribution (15 pts)
    if first_comment and ("http://" in first_comment or "https://" in first_comment):
        score += 15 if "utm_source=facebook" in first_comment else 10
    elif first_comment:
        score += 5

    return {
        "score": score,
        "passed": score >= 75 and not has_url_in_body,
        "issues": issues,
        "hashtag_count": len(tags),
    }


def _parse_iso_utc(raw: Any) -> datetime | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    try:
        dt = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def enforce_post_pacing(
    posts_map: Mapping[str, Mapping[str, Any]],
    *,
    kind: str,
    date_str: str,
    now: datetime | None = None,
    min_spacing_minutes: int = 45,
    daily_cap: int = 5,
) -> tuple[bool, str]:
    """Enforce daily cap and minimum spacing between Facebook posts of a given kind."""
    current_now = now or datetime.now(timezone.utc)
    if current_now.tzinfo is None:
        current_now = current_now.replace(tzinfo=timezone.utc)

    same_kind_today = [
        entry
        for entry in posts_map.values()
        if isinstance(entry, Mapping)
        and entry.get("kind") == kind
        and entry.get("date") == date_str
    ]
    if len(same_kind_today) >= daily_cap:
        return False, f"daily_cap_reached ({daily_cap})"

    min_delta = timedelta(minutes=min_spacing_minutes)
    for entry in same_kind_today:
        pub_dt = _parse_iso_utc(entry.get("published_at"))
        if pub_dt is not None and (current_now - pub_dt) < min_delta:
            return False, f"cooldown_active (<{min_spacing_minutes}m)"

    return True, "ok"
