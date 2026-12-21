# -*- coding: utf-8 -*-
"""Automated Daily Top 3-5 Trending Match Article Publisher for Blogger."""

from __future__ import annotations

import html as _html
import json
import os
import re
import sys
import time
import webbrowser
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

import requests

# Ensure src and root are on sys.path
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from live_score.api.fixtures import create_catalog, load_fixtures
from live_score.domain.article_generator import generate_blogger_article
from live_score.domain.lineup_fetcher import is_demo_match
from scripts.extract_tunnel_url import copy_to_clipboard

MAX_DAILY_MATCHES = max(1, int(os.environ.get("MAX_DAILY_MATCHES", "2") or "2"))
PUBLISHED_CACHE_PATH = ROOT / "data" / "published_articles.json"
DEFAULT_BLOGGER_SITE_URL = (os.environ.get("BLOGGER_SITE_URL") or "https://modaraj360.blogspot.com").strip().rstrip("/")
DEFAULT_BLOGGER_FEED_URL = f"{DEFAULT_BLOGGER_SITE_URL}/feeds/posts/default?alt=json&max-results=50"

# League prestige scores for automated trend detection (GCC-weighted for higher MENA RPM)
LEAGUE_WEIGHTS = {
    "دوري أبطال أوروبا": 100,
    "دوري روشن السعودي": 95,
    "دوري أبطال أفريقيا": 95,
    "الدوري الإنجليزي": 90,
    "الدوري الإسباني": 85,
    "الدوري الإيطالي": 75,
    "الدوري الألماني": 70,
    "كأس الكونفيدرالية الأفريقية": 70,
    "الدوري الفرنسي": 65,
    "الدوري المصري": 60,
    "كأس الملك": 65,
}

TOP_CLUBS = {
    "ريال مدريد", "برشلونة", "مانشستر سيتي", "ليفربول", "أرسنال",
    "مانشستر يونايتد", "بايرن ميونخ", "بوروسيا دورتموند", "نابولي",
    "باريس سان جيرمان", "الهلال", "النصر", "الاتحاد", "الأهلي السعودي",
    "الشباب", "التعاون", "القادسية", "الأهلي",
    "الزمالك", "مولودية الجزائر", "إنتر ميلان", "يوفنتوس", "أتلتيكو مدريد", "تشيلسي",
    "أستون فيلا", "غلطة سراي",
}

_LIVE_STATUSES = {"IN_PLAY", "HALFTIME", "EXTRA_TIME", "PENALTIES"}


def _extract_utc_date(kickoff: Any) -> str:
    """Extract YYYY-MM-DD in UTC from a datetime or ISO string."""
    if isinstance(kickoff, datetime):
        dt = kickoff if kickoff.tzinfo else kickoff.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%d")
    if isinstance(kickoff, str) and kickoff.strip():
        clean = kickoff.strip()
        try:
            dt = datetime.fromisoformat(clean.replace("Z", "+00:00"))
            dt = dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc).strftime("%Y-%m-%d")
        except ValueError:
            return clean[:10]
    return ""


def _status_value(match_obj: Any) -> str:
    raw = getattr(match_obj, "status", None)
    if hasattr(raw, "value"):
        return str(raw.value)
    return str(raw or "SCHEDULED")


def score_match_trend(match_obj: Any, target_date_str: str) -> int:
    """Calculate trending score strictly for today's active, upcoming, or finished matches."""
    if is_demo_match(match_obj):
        return -9999  # Strictly block fallback/demo fixtures from publishing

    kickoff = getattr(match_obj, "kickoff_time", None)
    if _extract_utc_date(kickoff) != target_date_str:
        return -9999  # Strictly discard past or future matches

    status_val = _status_value(match_obj)
    if status_val == "POSTPONED":
        return -9999

    score = 10
    if status_val in _LIVE_STATUSES:
        score += 200  # Highest priority: live right now
    elif status_val == "SCHEDULED":
        score += 50   # Upcoming today (pre-match preview)
    elif status_val == "FINISHED":
        score += 40   # Finished today (eligible for post-match highlights)

    league = getattr(match_obj, "league", None)
    league_name = (
        getattr(league, "name_ar", None) or getattr(league, "name_en", None) or ""
        if league is not None
        else ""
    )
    for key, weight in LEAGUE_WEIGHTS.items():
        if key in league_name:
            score += weight
            break

    home_team = getattr(match_obj, "home_team", None)
    away_team = getattr(match_obj, "away_team", None)
    home = (
        getattr(home_team, "name_ar", None) or getattr(home_team, "name_en", None) or ""
        if home_team is not None
        else ""
    )
    away = (
        getattr(away_team, "name_ar", None) or getattr(away_team, "name_en", None) or ""
        if away_team is not None
        else ""
    )

    if any(club in home for club in TOP_CLUBS):
        score += 60
    if any(club in away for club in TOP_CLUBS):
        score += 60

    if getattr(match_obj, "has_stream", False) or getattr(match_obj, "stream_servers", None):
        score += 30

    return score


def _dump_items(items: Any) -> list[Any]:
    if not items:
        return []
    out: list[Any] = []
    for item in items:
        if hasattr(item, "model_dump"):
            out.append(item.model_dump())
        else:
            out.append(item)
    return out


def _serialize_match_detail(detail: Any, score: int, fallback_now: datetime) -> dict[str, Any]:
    m = detail.match if hasattr(detail, "match") else detail
    status_val = _status_value(m)
    stage = "post_match" if status_val == "FINISHED" else "pre_match"
    kickoff = getattr(m, "kickoff_time", None)
    kickoff_iso = kickoff.isoformat() if hasattr(kickoff, "isoformat") else fallback_now.isoformat()

    return {
        "id": str(m.id),
        "home_team": m.home_team.name_ar or m.home_team.name_en,
        "away_team": m.away_team.name_ar or m.away_team.name_en,
        "home_team_en": m.home_team.name_en,
        "away_team_en": m.away_team.name_en,
        "home_team_id": getattr(m.home_team, "id", None),
        "away_team_id": getattr(m.away_team, "id", None),
        "home_logo": getattr(m.home_team, "logo_url", None),
        "away_logo": getattr(m.away_team, "logo_url", None),
        "competition": m.league.name_ar or m.league.name_en,
        "league_logo": getattr(m.league, "logo_url", None),
        "kickoff_time": kickoff_iso,
        "status": status_val,
        "stage": stage,
        "home_score": getattr(m, "home_score", 0) or 0,
        "away_score": getattr(m, "away_score", 0) or 0,
        "channel": getattr(m, "channel", None) or "beIN SPORTS 1 HD",
        "commentator": getattr(m, "commentator", None) or "يحدد لاحقاً",
        "venue": getattr(m, "stadium", None) or getattr(m, "venue", None) or "ملعب اللقاء",
        "referee": getattr(m, "referee", None) or "طاقم التحكيم الرسمي",
        "events": _dump_items(getattr(detail, "events", None)),
        "home_lineup": _dump_items(getattr(detail, "home_lineup", None)),
        "away_lineup": _dump_items(getattr(detail, "away_lineup", None)),
        "home_formation": getattr(detail, "home_formation", None),
        "away_formation": getattr(detail, "away_formation", None),
        "stats": getattr(detail, "stats", None),
        "standings": getattr(detail, "standings", None) or [],
        "highlight_embed_url": getattr(m, "highlight_embed_url", None) or getattr(detail, "highlight_embed_url", None),
        "highlight_videos": getattr(detail, "highlight_videos", None) or [],
        "score": score,
    }


def get_top_trending_matches(
    limit: int = MAX_DAILY_MATCHES,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    """Fetch today's fixtures and strictly select up to top 5 highest-ranking matches."""
    capped_limit = max(0, min(int(limit), MAX_DAILY_MATCHES))
    if capped_limit == 0:
        return []

    current_now = now or datetime.now(timezone.utc)
    if current_now.tzinfo is None:
        current_now = current_now.replace(tzinfo=timezone.utc)
    target_date_str = current_now.astimezone(timezone.utc).strftime("%Y-%m-%d")

    cat = create_catalog(current_now)
    if cat is not None:
        if hasattr(cat, "refresh"):
            try:
                cat.refresh(current_now, force=True)
            except TypeError:
                cat.refresh(current_now)
        fixture_map = cat.fixture_map(current_now)
    else:
        fixture_map = {d.match.id: d for d in load_fixtures(current_now)}

    if not fixture_map:
        return []

    ranked: list[tuple[int, str, Any]] = []
    for match_id, detail in fixture_map.items():
        m = detail.match if hasattr(detail, "match") else detail
        rank_score = score_match_trend(m, target_date_str)
        if rank_score > 0:
            ranked.append((rank_score, str(match_id), detail))

    ranked.sort(key=lambda item: (item[0], item[1]), reverse=True)

    results: list[dict[str, Any]] = []
    for score, match_id, detail in ranked[:capped_limit]:
        resolved_detail = detail
        if cat is not None and hasattr(cat, "get_detail"):
            try:
                hydrated = cat.get_detail(match_id, current_now)
                if hydrated is not None:
                    resolved_detail = hydrated
            except Exception:
                pass
        results.append(_serialize_match_detail(resolved_detail, score, current_now))

    try:
        from live_score.domain.highlight_aggregator import attach_official_highlights

        attach_official_highlights(results)
    except Exception:
        pass

    return results


# ---------------------------------------------------------------------------
# Deduplication & Daily Rate-Limit Cache (`data/published_articles.json`)
# ---------------------------------------------------------------------------

def article_cache_key(match_id: str, stage: str) -> str:
    """Return canonical deduplication key for a (match_id, stage) pair."""
    return f"{match_id}:{stage}"


def load_published_articles(cache_path: Path = PUBLISHED_CACHE_PATH) -> dict[str, Any]:
    """Load published article cache safely, returning empty structure if absent/corrupt."""
    if not cache_path.exists():
        return {"articles": {}}
    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("articles"), dict):
            return data
    except (OSError, ValueError, TypeError):
        pass
    return {"articles": {}}


def save_published_articles(
    cache_data: Mapping[str, Any],
    cache_path: Path = PUBLISHED_CACHE_PATH,
) -> None:
    """Persist published article cache atomically as UTF-8 JSON."""
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = cache_path.with_name(cache_path.name + ".tmp")
    temp_path.write_text(
        json.dumps(cache_data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    os.replace(temp_path, cache_path)


def is_article_published(
    cache_data: Mapping[str, Any],
    match_id: str,
    stage: str,
) -> bool:
    """Return True if the exact (match_id, stage) article was already published."""
    articles = cache_data.get("articles")
    if not isinstance(articles, Mapping):
        return False
    return article_cache_key(str(match_id), stage) in articles


def published_match_ids_for_date(
    cache_data: Mapping[str, Any],
    date_str: str,
) -> set[str]:
    """Return distinct match IDs already published on ``date_str``."""
    articles = cache_data.get("articles")
    if not isinstance(articles, Mapping):
        return set()
    return {
        str(entry["match_id"])
        for entry in articles.values()
        if isinstance(entry, Mapping)
        and entry.get("date") == date_str
        and entry.get("match_id")
    }


def record_published_article(
    cache_data: dict[str, Any],
    *,
    match_id: str,
    stage: str,
    date_str: str,
    title: str,
    labels: list[str] | None = None,
    method: str = "email",
    post_url: str | None = None,
    post_id: str | None = None,
    slug: str | None = None,
) -> dict[str, Any]:
    """Record a published article entry in ``cache_data`` in place."""
    articles = cache_data.setdefault("articles", {})
    key = article_cache_key(str(match_id), stage)
    entry: dict[str, Any] = {
        "match_id": str(match_id),
        "stage": stage,
        "date": date_str,
        "title": title,
        "labels": list(labels or []),
        "method": method,
        "published_at": datetime.now(timezone.utc).isoformat(),
    }
    if post_url:
        entry["url"] = post_url
    if post_id:
        entry["post_id"] = str(post_id)
    if slug:
        entry["slug"] = str(slug)
    articles[key] = entry
    return cache_data


def reconcile_unverified_email_entries(
    cache_data: dict[str, Any],
    *,
    feed_url: str = DEFAULT_BLOGGER_FEED_URL,
    min_age_minutes: int = 20,
    current_now: datetime | None = None,
    session: Any = None,
) -> list[str]:
    """Evict stale unverified email-published entries that never appeared in Blogger's feed.

    First resolves any newly appeared URLs from ``feed_url``. Only entries with
    ``method == 'email'``, no ``url``, and ``published_at`` older than ``min_age_minutes``
    are removed so Blogger API v3 can republish them cleanly with proper permalinks.
    """
    articles = cache_data.get("articles")
    if not isinstance(articles, dict) or not articles:
        return []

    resolve_blogger_post_urls_from_feed(cache_data, feed_url=feed_url, session=session)

    now_utc = current_now or datetime.now(timezone.utc)
    if now_utc.tzinfo is None:
        now_utc = now_utc.replace(tzinfo=timezone.utc)

    evicted: list[str] = []
    for key, entry in list(articles.items()):
        if not isinstance(entry, Mapping):
            continue
        if entry.get("method") != "email" or str(entry.get("url") or "").strip():
            continue
        raw_ts = str(entry.get("published_at") or "").strip()
        if not raw_ts:
            continue
        try:
            pub_dt = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
            if pub_dt.tzinfo is None:
                pub_dt = pub_dt.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        age_minutes = (now_utc - pub_dt).total_seconds() / 60.0
        if age_minutes >= min_age_minutes:
            del articles[key]
            evicted.append(key)
    return evicted


def _normalize_feed_title(title: str) -> str:
    """Normalize Blogger post title for resilient feed-to-cache matching."""
    return re.sub(r"\s+", " ", (title or "").strip()).casefold()


def resolve_blogger_post_urls_from_feed(
    cache_data: dict[str, Any],
    *,
    feed_url: str = DEFAULT_BLOGGER_FEED_URL,
    session: Any = None,
    timeout: int = 15,
) -> int:
    """Backfill missing article URLs in ``cache_data`` from Blogger's public JSON feed."""
    articles = cache_data.get("articles")
    if not isinstance(articles, dict) or not articles:
        return 0

    missing_entries = [
        entry
        for entry in articles.values()
        if isinstance(entry, dict) and not str(entry.get("url") or "").strip() and entry.get("title")
    ]
    if not missing_entries:
        return 0

    client = session or requests
    try:
        resp = client.get(feed_url, timeout=timeout)
        if getattr(resp, "status_code", 0) != 200:
            return 0
        payload = resp.json()
    except Exception:
        return 0

    entries = (payload.get("feed") or {}).get("entry") if isinstance(payload, dict) else None
    if not isinstance(entries, list):
        return 0

    title_to_url: dict[str, str] = {}
    for item in entries:
        if not isinstance(item, Mapping):
            continue
        raw_title = ((item.get("title") or {}).get("$t") if isinstance(item.get("title"), Mapping) else "") or ""
        norm_title = _normalize_feed_title(str(raw_title))
        if not norm_title:
            continue
        links = item.get("link") or []
        if not isinstance(links, list):
            continue
        alt_url = next(
            (
                str(link.get("href")).strip()
                for link in links
                if isinstance(link, Mapping) and link.get("rel") == "alternate" and link.get("href")
            ),
            "",
        )
        if alt_url and norm_title not in title_to_url:
            title_to_url[norm_title] = alt_url

    updated = 0
    for entry in missing_entries:
        matched_url = title_to_url.get(_normalize_feed_title(str(entry["title"])))
        if matched_url:
            entry["url"] = matched_url
            updated += 1
    return updated


def load_env_vars() -> dict[str, str]:
    """Load key-value pairs from .env if present."""
    env_file = ROOT / ".env"
    env_vars: dict[str, str] = {}
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env_vars[k.strip()] = v.strip()
    return env_vars


def _get_setting(key: str, env_vars: Mapping[str, str]) -> str:
    return (os.environ.get(key) or env_vars.get(key) or "").strip()


def _exchange_oauth_refresh_token(
    client_id: str,
    client_secret: str,
    refresh_token: str,
) -> str | None:
    """Exchange a Google OAuth2 refresh token for a fresh Blogger access token."""
    try:
        resp = requests.post(
            "https://oauth2.googleapis.com/token",
            data={
                "client_id": client_id,
                "client_secret": client_secret,
                "refresh_token": refresh_token,
                "grant_type": "refresh_token",
            },
            timeout=15,
        )
        if not getattr(resp, "ok", True) and getattr(resp, "status_code", 200) >= 400:
            detail = (getattr(resp, "text", "") or "")[:240]
            print(f"  [-] تعذر تجديد رمز Blogger OAuth (HTTP {resp.status_code}): {detail}")
            return None
        resp.raise_for_status()
        access_token = resp.json().get("access_token")
        if access_token:
            return str(access_token)
    except Exception as exc:
        print(f"  [-] تعذر تجديد رمز Blogger OAuth: {exc}")
    return None


def _extract_oauth_client_credentials(
    env_vars: Mapping[str, str],
) -> tuple[str | None, str | None, str | None, str | None]:
    """Return ``(client_id, client_secret, refresh_token, legacy_token)`` from env/secrets."""
    client_id = _get_setting("BLOGGER_CLIENT_ID", env_vars) or None
    client_secret = _get_setting("BLOGGER_CLIENT_SECRET", env_vars) or None
    refresh_token = _get_setting("BLOGGER_REFRESH_TOKEN", env_vars) or None
    legacy_token: str | None = None

    raw_secrets = _get_setting("BLOGGER_CLIENT_SECRETS", env_vars)
    if raw_secrets:
        try:
            parsed = json.loads(raw_secrets)
            if isinstance(parsed, dict):
                creds_block = parsed.get("installed") or parsed.get("web") or parsed
                client_id = client_id or creds_block.get("client_id")
                client_secret = client_secret or creds_block.get("client_secret")
                refresh_token = (
                    refresh_token
                    or parsed.get("refresh_token")
                    or creds_block.get("refresh_token")
                )
                if parsed.get("token"):
                    legacy_token = str(parsed["token"])
        except ValueError:
            pass

    return client_id, client_secret, refresh_token, legacy_token


def blogger_api_is_configured(env_vars: Mapping[str, str] | None = None) -> bool:
    """Return True when BLOGGER_BLOG_ID and OAuth token/refresh credentials are available."""
    resolved = env_vars if env_vars is not None else load_env_vars()
    if not _get_setting("BLOGGER_BLOG_ID", resolved):
        return False
    if _get_setting("BLOGGER_ACCESS_TOKEN", resolved):
        return True
    cid, csec, rtok, legacy_tok = _extract_oauth_client_credentials(resolved)
    return bool((cid and csec and rtok) or legacy_tok)


def _resolve_blogger_access_token(env_vars: Mapping[str, str]) -> str | None:
    """Resolve a Blogger OAuth2 Bearer token from env/secrets if configured."""
    direct_token = _get_setting("BLOGGER_ACCESS_TOKEN", env_vars)
    if direct_token:
        return direct_token

    client_id, client_secret, refresh_token, legacy_token = _extract_oauth_client_credentials(env_vars)
    if client_id and client_secret and refresh_token:
        refreshed = _exchange_oauth_refresh_token(client_id, client_secret, refresh_token)
        if refreshed:
            return refreshed

    return legacy_token


def _patch_blogger_post_title(
    endpoint_base: str,
    post_id: str,
    arabic_title: str,
    token: str,
) -> dict[str, Any] | None:
    """Patch post display title without altering its locked English SEO permalink."""
    patch_fn = getattr(requests, "patch", None)
    if not callable(patch_fn):
        return None
    resp = patch_fn(
        f"{endpoint_base.rstrip('/')}/{post_id}",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json={"title": arabic_title},
        timeout=20,
    )
    resp.raise_for_status()
    try:
        body = resp.json()
        return body if isinstance(body, dict) else None
    except Exception:
        return None


def _update_blogger_post_via_api(
    endpoint_base: str,
    post_id: str,
    title: str,
    html_content: str,
    labels: list[str] | None,
    token: str,
) -> dict[str, Any] | None:
    """Update an existing Blogger post in-place (prevents duplicate URLs per match)."""
    patch_fn = getattr(requests, "patch", None)
    if not callable(patch_fn):
        return None
    resp = patch_fn(
        f"{endpoint_base.rstrip('/')}/{post_id}",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json={
            "title": title,
            "content": html_content,
            "labels": list(labels or []),
        },
        timeout=20,
    )
    resp.raise_for_status()
    try:
        body = resp.json()
        return body if isinstance(body, dict) else None
    except Exception:
        return None


def publish_article_via_blogger_api(
    title: str,
    html_content: str,
    labels: list[str] | None = None,
    out_meta: dict[str, Any] | None = None,
    *,
    slug: str | None = None,
    existing_post_id: str | None = None,
) -> bool | None:
    """Publish or update in-place via Blogger REST API v3 if credentials are configured.

    When ``existing_post_id`` is provided, patches the existing post so pre-match
    and post-match goals/summary live on a single canonical URL.
    When ``slug`` is supplied for a new post, uses a two-step publish (insert with
    ASCII ``slug`` to lock a clean SEO permalink, then immediately ``PATCH`` the Arabic ``title``).

    Returns ``None`` if Blogger API credentials are not configured, ``True`` on
    publish success, and ``False`` on delivery failure.
    """
    env_vars = load_env_vars()
    blog_id = _get_setting("BLOGGER_BLOG_ID", env_vars)
    if not blog_id:
        return None

    token = _resolve_blogger_access_token(env_vars)
    if not token:
        return None

    clean_slug = (slug or "").strip()
    use_two_step_slug = bool(clean_slug and clean_slug != title)
    initial_title = clean_slug if use_two_step_slug else title

    endpoint = f"https://www.googleapis.com/blogger/v3/blogs/{blog_id}/posts/"
    clean_existing_id = str(existing_post_id or "").strip()
    if clean_existing_id:
        try:
            updated_body = _update_blogger_post_via_api(
                endpoint, clean_existing_id, title, html_content, labels, token
            )
            post_url = str((updated_body or {}).get("url") or "").strip()
            if out_meta is not None:
                if post_url:
                    out_meta["url"] = post_url
                out_meta["post_id"] = clean_existing_id
                out_meta["updated_in_place"] = True
            print(f"  [♻️] تم تحديث مقال المباراة الموحد عبر Blogger API v3 بنجاح! {post_url or clean_existing_id}")
            return True
        except Exception as exc:
            print(f"  [!] تعذر تحديث المقال ({clean_existing_id})، سيتم نشر مقال جديد: {exc}")

    payload = {
        "kind": "blogger#post",
        "blog": {"id": blog_id},
        "title": initial_title,
        "content": html_content,
        "labels": list(labels or []),
    }
    try:
        resp = requests.post(
            endpoint,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=20,
        )
        resp.raise_for_status()

        post_id = ""
        post_url = ""
        try:
            body = resp.json()
            if isinstance(body, dict):
                post_id = str(body.get("id") or "").strip()
                post_url = str(body.get("url") or "").strip()
        except Exception:
            body = None

        if use_two_step_slug and post_id:
            try:
                patched = _patch_blogger_post_title(endpoint, post_id, title, token)
                if isinstance(patched, dict) and patched.get("url"):
                    post_url = str(patched["url"]).strip()
            except Exception as patch_exc:
                print(f"  [!] نُشر المقال بالرابط الدائم ({post_url or post_id}) لكن تعذر تحديث العنوان العربي: {patch_exc}")

        if out_meta is not None:
            if post_url:
                out_meta["url"] = post_url
            if post_id:
                out_meta["post_id"] = post_id
            if use_two_step_slug:
                out_meta["slug"] = clean_slug

        bing_key = _get_setting("BING_WEBMASTER_API_KEY", env_vars)
        if post_url and bing_key:
            try:
                from scripts.indexnow_ping import submit_bing_webmaster_urls

                submit_bing_webmaster_urls([post_url], api_key=bing_key)
            except Exception:
                pass

        print(f"  [🎉] تم النشر عبر Blogger API v3 بنجاح! {post_url or ''}".strip())
        return True
    except Exception as exc:
        detail = ""
        resp_obj = getattr(exc, "response", None)
        if resp_obj is not None:
            detail = f" | {str(getattr(resp_obj, 'text', '') or '')[:500]}"
        print(f"  [-] تعذر النشر عبر Blogger API v3: {exc}{detail}")
        return False


def _email_is_configured(env_vars: Mapping[str, str]) -> bool:
    return bool(
        _get_setting("SMTP_USER", env_vars)
        and _get_setting("SMTP_PASSWORD", env_vars)
        and _get_setting("BLOGGER_PUBLISH_EMAIL", env_vars)
    )


_EMAIL_STRIP_SCRIPT_RE = re.compile(r"<script\b[^>]*>[\s\S]*?</script>", re.I)
_EMAIL_STRIP_COMMENT_RE = re.compile(r"<!--[\s\S]*?-->")
_EMAIL_STRIP_HIDDEN_DIV_RE = re.compile(
    r'<div\b[^>]*\bstyle=["\'][^"\']*display\s*:\s*none[^"\']*["\'][^>]*>[\s\S]*?</div>',
    re.I,
)
_EMAIL_AD_LINK_BLOCK_RE = re.compile(
    r'<div\b[^>]*>(?:(?!</div>).)*?(?:budgetezy\.org|asiafilm\.org|czernik\.org)(?:(?!</div>).)*?</div>',
    re.I | re.S,
)
_EMAIL_AD_ANCHOR_RE = re.compile(
    r'<a\b[^>]*href=["\'][^"\']*(?:budgetezy\.org|asiafilm\.org|czernik\.org)[^"\']*["\'][^>]*>[\s\S]*?</a>',
    re.I,
)


def _sanitize_html_for_blogger_email(html_content: str) -> str:
    """Strip scripts, hidden divs, and external ad-network URLs that trigger @blogger.com blocks."""
    cleaned = _EMAIL_STRIP_SCRIPT_RE.sub("", html_content or "")
    cleaned = _EMAIL_STRIP_HIDDEN_DIV_RE.sub("", cleaned)
    cleaned = _EMAIL_AD_LINK_BLOCK_RE.sub("", cleaned)
    cleaned = _EMAIL_AD_ANCHOR_RE.sub("", cleaned)
    cleaned = _EMAIL_STRIP_COMMENT_RE.sub("", cleaned)
    # Remove any empty banner wrappers and "Adsterra Direct Link" captions left behind
    cleaned = re.sub(r"<div\b[^>]*>\s*خادم بديل[^<]*</div>", "", cleaned, flags=re.I)
    cleaned = re.sub(r"<div\b[^>]*>\s*</div>", "", cleaned, flags=re.I)
    return re.sub(r"\n{3,}", "\n\n", cleaned).strip()


def _html_to_plain_text(html_content: str) -> str:
    """Produce a readable plain-text alternative for multipart MIME delivery."""
    text = re.sub(r"<(?:br|/p|/div|/h[1-6]|/li|/tr)\b[^>]*>", "\n", html_content, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = _html.unescape(text)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def publish_article_via_email(title: str, html_content: str) -> bool:
    """Send generated article to Blogger via Mail-to-Blogger secret email address."""
    import smtplib
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText
    from email.utils import formatdate, make_msgid

    env_vars = load_env_vars()
    smtp_user = _get_setting("SMTP_USER", env_vars)
    smtp_pwd = _get_setting("SMTP_PASSWORD", env_vars)
    to_email = _get_setting("BLOGGER_PUBLISH_EMAIL", env_vars)
    smtp_host = _get_setting("SMTP_HOST", env_vars) or "smtp.gmail.com"
    smtp_port = int(_get_setting("SMTP_PORT", env_vars) or 587)

    if not (smtp_user and smtp_pwd and to_email):
        return False

    clean_html = _sanitize_html_for_blogger_email(html_content)
    plain_body = _html_to_plain_text(clean_html) or title

    print(f"\n[*] جاري إرسال ونشر المقال تلقائياً إلى بلوجر ({to_email})...")
    msg = MIMEMultipart("alternative")
    msg["Subject"] = title
    msg["From"] = smtp_user
    msg["To"] = to_email
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=smtp_user.split("@")[-1] if "@" in smtp_user else "kora.local")
    msg.attach(MIMEText(plain_body, "plain", "utf-8"))
    msg.attach(MIMEText(clean_html, "html", "utf-8"))

    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(smtp_user, smtp_pwd)
            server.sendmail(smtp_user, [to_email], msg.as_string())
        print("  [🎉] تم النشر في مدونة بلوجر تلقائياً بنجاح بنسبة 100%!")
        return True
    except Exception as e:
        print(f"  [-] تعذر النشر التلقائي عبر البريد: {e}")
        return False


def _resolve_platform_base_url(explicit_url: str | None, env_vars: Mapping[str, str]) -> str:
    if explicit_url is not None:
        return explicit_url.strip()
    from_env = _get_setting("STREAM_PLATFORM_URL", env_vars)
    if from_env:
        return from_env
    tunnel_file = ROOT / "data" / "tunnel_url.txt"
    if tunnel_file.exists():
        try:
            return tunnel_file.read_text(encoding="utf-8").strip()
        except OSError:
            pass
    return ""


def _should_open_browser(explicit: bool | None) -> bool:
    if explicit is not None:
        return explicit
    return not (
        os.environ.get("CI")
        or os.environ.get("GITHUB_ACTIONS")
        or os.environ.get("PYTEST_CURRENT_TEST")
    )


def run_auto_publisher(
    *,
    limit: int = MAX_DAILY_MATCHES,
    cache_path: Path = PUBLISHED_CACHE_PATH,
    output_dir: Path | None = None,
    platform_base_url: str | None = None,
    now: datetime | None = None,
    open_browser: bool | None = None,
    record_unconfigured: bool = False,
) -> list[dict[str, Any]]:
    """Find today's top 3-5 trending matches, deduplicate, generate & publish articles."""
    print("=" * 65)
    print("  ⚽ محرك كورة لايف التلقائي لكشف ونشر أكثر المباريات طلباً (Trend) ⚽")
    print("=" * 65)

    current_now = now or datetime.now(timezone.utc)
    if current_now.tzinfo is None:
        current_now = current_now.replace(tzinfo=timezone.utc)
    today_str = current_now.astimezone(timezone.utc).strftime("%Y-%m-%d")

    capped_limit = max(1, min(int(limit), MAX_DAILY_MATCHES))
    print(f"[*] جاري فحص جدول مباريات اليوم ({today_str}) بحد أقصى {capped_limit} مباريات...")
    trending = get_top_trending_matches(limit=capped_limit, now=current_now)

    if not trending:
        print("[-] لم يتم العثور على مباريات مجدولة اليوم في المصدر المباشر.")
        return []

    env_vars = load_env_vars()
    resolved_base_url = _resolve_platform_base_url(platform_base_url, env_vars)
    out_dir = output_dir or (ROOT / "data" / "daily_articles")
    out_dir.mkdir(parents=True, exist_ok=True)

    cache_data = load_published_articles(cache_path)
    if blogger_api_is_configured(env_vars):
        evicted_keys = reconcile_unverified_email_entries(cache_data, current_now=current_now)
        if evicted_keys:
            save_published_articles(cache_data, cache_path)
            print(f"  [↻] إعادة جدولة {len(evicted_keys)} مقالات لم تظهر في الخلاصة للنشر عبر Blogger API v3.")

    published_today_ids = published_match_ids_for_date(cache_data, today_str)
    processed: list[dict[str, Any]] = []
    first_unpublished_article: dict[str, Any] | None = None
    first_unpublished_file: Path | None = None

    disable_email_fallback = _get_setting("BLOGGER_DISABLE_EMAIL_FALLBACK", env_vars).lower() == "true"
    api_sent_count = 0
    email_sent_count = 0
    for match in trending:
        match_id = str(match["id"])
        stage = match.get("stage") or (
            "post_match" if match.get("status") == "FINISHED" else "pre_match"
        )

        if is_article_published(cache_data, match_id, stage):
            print(f"  [SKIP] تم نشر مقال ({stage}) مسبقاً للمباراة {match_id}.")
            continue

        if match_id not in published_today_ids and len(published_today_ids) >= MAX_DAILY_MATCHES:
            print(f"  [CAP] تم بلوغ الحد الأقصى اليومي ({MAX_DAILY_MATCHES} مباريات).")
            break

        print(f"\n[🔥] معالجة مواجهة: {match['home_team']} ضد {match['away_team']} [{stage}]")
        article = generate_blogger_article(
            match,
            platform_base_url=resolved_base_url,
            stage=stage,
        )

        safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", str(match_id))
        out_file = out_dir / f"{today_str}_{safe_id}_{stage}.html"
        out_file.write_text(article["content"], encoding="utf-8")

        if api_sent_count > 0 and blogger_api_is_configured(env_vars) and not os.environ.get("PYTEST_CURRENT_TEST"):
            time.sleep(1.5)

        existing_pre = (cache_data.get("articles") or {}).get(f"{match_id}:pre_match")
        existing_post_id = (
            str(existing_pre.get("post_id") or "").strip() or None
            if (stage == "post_match" and isinstance(existing_pre, Mapping))
            else None
        )

        api_meta: dict[str, Any] = {}
        api_kwargs: dict[str, Any] = {
            "labels": article.get("labels"),
            "out_meta": api_meta,
            "slug": article.get("slug"),
        }
        if existing_post_id:
            api_kwargs["existing_post_id"] = existing_post_id
        api_result = publish_article_via_blogger_api(
            article["title"],
            article["content"],
            **api_kwargs,
        )
        method = ""
        published = False

        if api_result is True:
            published = True
            method = "blogger_api"
            api_sent_count += 1
        elif api_result is None:
            if not disable_email_fallback and _email_is_configured(env_vars):
                if email_sent_count > 0 and not os.environ.get("PYTEST_CURRENT_TEST"):
                    try:
                        delay = float(_get_setting("BLOGGER_EMAIL_DELAY_SECONDS", env_vars) or "10")
                    except ValueError:
                        delay = 10.0
                    if delay > 0:
                        time.sleep(delay)
                if publish_article_via_email(article["title"], article["content"]):
                    published = True
                    method = "email"
                    email_sent_count += 1
            elif record_unconfigured:
                published = True
                method = "local_archive"
        elif api_result is False and record_unconfigured:
            published = True
            method = "local_archive"

        if published:
            record_published_article(
                cache_data,
                match_id=match_id,
                stage=stage,
                date_str=today_str,
                title=article["title"],
                labels=article.get("labels"),
                method=method,
                post_url=api_meta.get("url"),
                post_id=api_meta.get("post_id"),
                slug=api_meta.get("slug") or article.get("slug"),
            )
            published_today_ids.add(match_id)
            save_published_articles(cache_data, cache_path)
            print(f"  [✓] نُشر وحُفظ في السجل: {article['title']}")
        else:
            if first_unpublished_article is None:
                first_unpublished_article = article
                first_unpublished_file = out_file

        processed.append(
            {
                "match_id": match_id,
                "stage": stage,
                "title": article["title"],
                "slug": article.get("slug", ""),
                "url": api_meta.get("url", ""),
                "labels": article.get("labels", []),
                "output_file": str(out_file),
                "published": published,
                "method": method or "archive_only",
            }
        )

    if first_unpublished_article is not None and first_unpublished_file is not None:
        if _should_open_browser(open_browser):
            copied = copy_to_clipboard(first_unpublished_article["content"])
            print(f"\n📌 عنوان المقال: {first_unpublished_article['title']}")
            print(f"📁 المسار: {first_unpublished_file}")
            if copied:
                print("📋 تم نسخ كود HTML للمقال إلى الحافظة!")
            try:
                webbrowser.open("https://www.blogger.com/go/create-post")
            except Exception:
                pass

    if resolve_blogger_post_urls_from_feed(cache_data) > 0:
        save_published_articles(cache_data, cache_path)

    return processed


if __name__ == "__main__":
    run_auto_publisher()
