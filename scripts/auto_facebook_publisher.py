# -*- coding: utf-8 -*-
"""Automated Facebook Page Poster & First-Comment Publisher (Graph API v25.0 + Local 1-Click Mode)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

import requests

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.auto_blogger_publisher import (
    PUBLISHED_CACHE_PATH,
    _get_setting,
    get_top_trending_matches,
    load_env_vars,
    load_published_articles,
    resolve_blogger_post_urls_from_feed,
    save_published_articles,
)
from src.live_score.domain.facebook_caption import (
    DEFAULT_BLOGGER_URL,
    build_daily_results_copy,
    build_daily_schedule_copy,
    build_goal_alert_copy,
    build_match_copy,
    format_arabic_date_label,
)
from src.live_score.domain.facebook_poster import (
    build_daily_results_poster_html,
    build_daily_schedule_poster_html,
    build_goal_alert_poster_html,
    build_match_poster_html,
    build_official_lineup_poster_html,
    render_poster_png,
)
from src.live_score.domain.facebook_reel_script import fetch_club_star_player
from src.live_score.domain.facebook_seo import build_utm_url, optimize_facebook_caption, score_facebook_seo
from src.live_score.domain.lineup_fetcher import hydrate_match_lineups, is_demo_match

FB_CACHE_PATH = ROOT / "data" / "published_facebook.json"
MATCH_OVERRIDES_PATH = ROOT / "data" / "match_overrides.json"
FB_ASSETS_DIR = ROOT / "assets" / "facebook"
FB_GRAPH_VERSION = "v25.0"


def _load_match_overrides_map(overrides_path: Path = MATCH_OVERRIDES_PATH) -> dict[str, dict[str, Any]]:
    """Load per-match channel/commentator overrides cleanly if present."""
    if not overrides_path.exists():
        return {}
    try:
        data = json.loads(overrides_path.read_text(encoding="utf-8"))
        raw = data.get("matches") if isinstance(data, dict) else None
        if isinstance(raw, dict):
            return {str(k): dict(v) for k, v in raw.items() if isinstance(v, Mapping)}
    except (OSError, ValueError, TypeError):
        pass
    return {}


def _apply_override_metadata(
    match: Mapping[str, Any],
    overrides: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    """Merge channel and commentator overrides onto a serialized match dict."""
    updated = dict(match)
    entry = overrides.get(str(updated.get("id") or ""))
    if not entry:
        return updated
    for field in ("channel", "commentator"):
        val = entry.get(field)
        if val is not None and str(val).strip():
            updated[field] = str(val).strip()
    return updated


def load_fb_cache(cache_path: Path = FB_CACHE_PATH) -> dict[str, Any]:
    """Load Facebook deduplication cache safely."""
    if not cache_path.exists():
        return {"posts": {}}
    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("posts"), dict):
            return data
    except (OSError, ValueError, TypeError):
        pass
    return {"posts": {}}


def save_fb_cache(cache_data: Mapping[str, Any], cache_path: Path = FB_CACHE_PATH) -> None:
    """Persist Facebook deduplication cache atomically."""
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = cache_path.with_name(cache_path.name + ".tmp")
    tmp.write_text(json.dumps(cache_data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, cache_path)


def save_fb_credentials_to_env(page_id: str, access_token: str, env_path: Path | None = None) -> Path:
    """Persist FB_PAGE_ID and FB_PAGE_ACCESS_TOKEN cleanly into .env without clobbering other keys."""
    target = env_path or (ROOT / ".env")
    lines: list[str] = []
    if target.exists():
        lines = target.read_text(encoding="utf-8").splitlines()

    updates = {
        "FB_PAGE_ID": page_id.strip(),
        "FB_PAGE_ACCESS_TOKEN": access_token.strip(),
    }
    seen: set[str] = set()
    new_lines: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            k = stripped.split("=", 1)[0].strip()
            if k in updates:
                new_lines.append(f"{k}={updates[k]}")
                seen.add(k)
                continue
        new_lines.append(line)
    for k, v in updates.items():
        if k not in seen:
            new_lines.append(f"{k}={v}")

    target.write_text("\n".join(new_lines).rstrip() + "\n", encoding="utf-8")
    return target


def publish_photo_with_first_comment(
    *,
    page_id: str,
    access_token: str,
    image_path: Path,
    caption: str,
    first_comment: str,
    api_version: str = FB_GRAPH_VERSION,
) -> dict[str, Any]:
    """Upload PNG poster to /{page_id}/photos and attach Blogger link in /{post_id}/comments."""
    photo_url = f"https://graph.facebook.com/{api_version}/{page_id}/photos"
    with open(image_path, "rb") as img_file:
        resp = requests.post(
            photo_url,
            data={"caption": caption, "published": "true", "access_token": access_token},
            files={"source": (image_path.name, img_file, "image/png")},
            timeout=30,
        )

    photo_data = resp.json() if resp.content else {}
    if resp.status_code != 200:
        err_msg = photo_data.get("error", {}).get("message") or f"HTTP {resp.status_code}"
        raise RuntimeError(f"Facebook photo upload failed: {err_msg}")

    post_id = str(photo_data.get("post_id") or photo_data.get("id") or "")
    comment_id = ""
    if post_id and first_comment.strip():
        comment_url = f"https://graph.facebook.com/{api_version}/{post_id}/comments"
        c_resp = requests.post(
            comment_url,
            data={"message": first_comment, "access_token": access_token},
            timeout=20,
        )
        c_data = c_resp.json() if c_resp.content else {}
        if c_resp.status_code == 200:
            comment_id = str(c_data.get("id") or "")

    return {"post_id": post_id, "comment_id": comment_id, "photo_id": str(photo_data.get("id") or "")}


def _resolve_blogger_link(match_id: str | None, stage: str, blogger_cache: Mapping[str, Any]) -> str:
    if match_id:
        articles = blogger_cache.get("articles") or {}
        entry = articles.get(f"{match_id}:{stage}") or articles.get(f"{match_id}:pre_match")
        if isinstance(entry, Mapping) and entry.get("url"):
            return str(entry["url"])
    return DEFAULT_BLOGGER_URL


def _parse_kickoff_utc(raw_kickoff: Any) -> datetime | None:
    if not raw_kickoff:
        return None
    try:
        dt = datetime.fromisoformat(str(raw_kickoff).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


def _is_match_due_for_auto_post(
    match: Mapping[str, Any],
    now_utc: datetime,
    *,
    lead_minutes: int = 25,
    lineup_window_minutes: int = 75,
    min_pre_kickoff_minutes: int = 10,
    max_post_match_hours: int = 6,
) -> bool:
    """Return True when a real match is inside its optimal auto-post window.

    - Demo/fallback matches are NEVER due.
    - Post-match (`FINISHED`): due if kickoff was within `max_post_match_hours` (or unknown kickoff).
    - Pre-match:
      - Never due once kickoff is < `min_pre_kickoff_minutes` away or already started.
      - Due immediately inside `[min_pre_kickoff_minutes, lineup_window_minutes]` when `lineups_confirmed` is True.
      - Safe fallback inside `[min_pre_kickoff_minutes, lead_minutes]` even without confirmed lineups.
    """
    if is_demo_match(match):
        return False

    status = str(match.get("status") or "").upper()
    stage = str(match.get("stage") or ("post_match" if status == "FINISHED" else "pre_match"))
    kickoff_utc = _parse_kickoff_utc(match.get("kickoff_time"))

    if stage == "post_match" or status == "FINISHED":
        if kickoff_utc is None:
            return True
        elapsed = now_utc - kickoff_utc
        return elapsed <= timedelta(hours=max_post_match_hours)

    if kickoff_utc is None:
        return True

    mins_to_kickoff = (kickoff_utc - now_utc).total_seconds() / 60.0
    if mins_to_kickoff < min_pre_kickoff_minutes:
        return False

    raw_confirmed = match.get("lineups_confirmed")
    lineups_confirmed = (
        bool(raw_confirmed)
        if raw_confirmed is not None
        else (len(match.get("home_lineup") or []) >= 11 and len(match.get("away_lineup") or []) >= 11)
    )
    if lineups_confirmed and mins_to_kickoff <= lineup_window_minutes:
        return True
    return mins_to_kickoff <= lead_minutes


def _is_within_cooldown(
    fb_cache: Mapping[str, Any],
    now_utc: datetime,
    *,
    cooldown_minutes: int = 45,
) -> bool:
    """Return True if any Facebook Page post was published within `cooldown_minutes`."""
    posts = fb_cache.get("posts") if isinstance(fb_cache, Mapping) else None
    if not isinstance(posts, Mapping) or not posts:
        return False
    latest_dt: datetime | None = None
    for key, entry in posts.items():
        if not str(key).startswith("match:") or not isinstance(entry, Mapping):
            continue
        ts = _parse_kickoff_utc(entry.get("published_at"))
        if ts is not None and (latest_dt is None or ts > latest_dt):
            latest_dt = ts
    if latest_dt is None:
        return False
    return (now_utc - latest_dt) < timedelta(minutes=cooldown_minutes)


def _daily_results_ready(matches: list[dict[str, Any]], now_utc: datetime) -> bool:
    """Return True once today's matches have finished (or late evening >= 22:00 UTC with finished results)."""
    if not matches:
        return False
    finished = [m for m in matches if m.get("status") == "FINISHED"]
    if len(finished) == len(matches):
        return True
    return now_utc.hour >= 22 and len(finished) >= 1


def _emit_github_warning(title: str, message: str) -> None:
    """Emit a GitHub Actions annotation and append a Job Summary warning if running in CI."""
    clean_msg = " ".join(str(message).splitlines()).strip()
    print(f"::warning title={title}::{clean_msg}")
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY", "").strip()
    if summary_path:
        try:
            with open(summary_path, "a", encoding="utf-8") as fh:
                fh.write(f"\n### ⚠️ {title}\n\n`{clean_msg}`\n")
        except OSError:
            pass


def _run_single_facebook_post(
    *,
    mode: str,
    matches: list[dict[str, Any]],
    today_str: str,
    date_lbl: str,
    match_id: str | None,
    dry_run: bool,
    out_dir: Path,
    fb_cache: dict[str, Any],
    fb_cache_path: Path,
    blogger_cache: Mapping[str, Any],
    page_id: str,
    access_token: str,
    now_utc: datetime | None = None,
    soft_fail: bool = False,
) -> dict[str, Any]:
    if mode == "match":
        base_match = next((m for m in matches if str(m["id"]) == str(match_id)), matches[0]) if match_id else matches[0]
        target_match = dict(base_match)
        if not target_match.get("home_player_img"):
            target_match["home_player_img"] = fetch_club_star_player(
                str(target_match.get("home_team") or ""),
                team_name_en=str(target_match.get("home_team_en") or ""),
            )["image_url"]
        if not target_match.get("away_player_img"):
            target_match["away_player_img"] = fetch_club_star_player(
                str(target_match.get("away_team") or ""),
                team_name_en=str(target_match.get("away_team_en") or ""),
            )["image_url"]
        stage = str(target_match.get("stage") or ("post_match" if target_match.get("status") == "FINISHED" else "pre_match"))
        if stage == "pre_match":
            target_match = hydrate_match_lineups(target_match)
        lineups_confirmed = bool(target_match.get("lineups_confirmed"))
        cache_key = f"match:{target_match['id']}:{stage}:{today_str}"
        html = (
            build_official_lineup_poster_html(target_match)
            if (stage == "pre_match" and lineups_confirmed)
            else build_match_poster_html(target_match, stage=stage)
        )
        poster_path = out_dir / f"match_{target_match['id']}_{stage}_{today_str}.png"
        copy = build_match_copy(
            target_match,
            stage=stage,
            blogger_url=_resolve_blogger_link(str(target_match["id"]), stage, blogger_cache),
        )
    elif mode == "daily_results":
        finished = [m for m in matches if m.get("status") == "FINISHED"]
        chosen = finished if finished else matches
        cache_key = f"daily_results:{today_str}"
        html = build_daily_results_poster_html(chosen, date_label=date_lbl)
        poster_path = out_dir / f"today_results_{today_str}.png"
        copy = build_daily_results_copy(chosen, date_label=date_lbl, blogger_url=DEFAULT_BLOGGER_URL)
    else:
        cache_key = f"daily_slate:{today_str}"
        html = build_daily_schedule_poster_html(matches, date_label=date_lbl)
        poster_path = out_dir / f"today_matches_{today_str}.png"
        copy = build_daily_schedule_copy(matches, date_label=date_lbl, blogger_url=DEFAULT_BLOGGER_URL)

    render_poster_png(html, poster_path)
    (out_dir / "latest_caption.txt").write_text(copy["caption"], encoding="utf-8")
    (out_dir / "latest_first_comment.txt").write_text(copy["first_comment"], encoding="utf-8")

    if dry_run or not (page_id and access_token):
        msg = "تم تجهيز البوستر والنص محلياً (وضع المعاينة — أضف FB_PAGE_ID و FB_PAGE_ACCESS_TOKEN للنشر الآلي)."
        return {
            "ok": True,
            "posted": False,
            "skipped": True,
            "cache_key": cache_key,
            "poster_path": str(poster_path),
            "caption": copy["caption"],
            "first_comment": copy["first_comment"],
            "matches": matches,
            "status_message": msg,
        }

    if cache_key in fb_cache.get("posts", {}):
        return {
            "ok": True,
            "posted": False,
            "skipped": True,
            "already_published": True,
            "cache_key": cache_key,
            "poster_path": str(poster_path),
            "caption": copy["caption"],
            "first_comment": copy["first_comment"],
            "matches": matches,
            "status_message": f"تم نشر هذا المنشور مسبقاً ({cache_key}).",
        }

    try:
        res = publish_photo_with_first_comment(
            page_id=page_id,
            access_token=access_token,
            image_path=poster_path,
            caption=copy["caption"],
            first_comment=copy["first_comment"],
        )
    except (RuntimeError, requests.RequestException, OSError) as exc:
        if not soft_fail:
            raise
        err_msg = str(exc)
        _emit_github_warning(
            "Facebook Page Publisher Warning",
            f"{cache_key} failed (check FB_PAGE_ACCESS_TOKEN / Meta App status): {err_msg}",
        )
        return {
            "ok": False,
            "posted": False,
            "skipped": False,
            "soft_failed": True,
            "error": err_msg,
            "cache_key": cache_key,
            "poster_path": str(poster_path),
            "caption": copy["caption"],
            "first_comment": copy["first_comment"],
            "matches": matches,
            "status_message": f"تعذر النشر على فيسبوك ({cache_key}): {err_msg}",
        }
    fb_cache.setdefault("posts", {})[cache_key] = {
        "post_id": res["post_id"],
        "comment_id": res["comment_id"],
        "poster_path": str(poster_path),
        "published_at": (now_utc or datetime.now(timezone.utc)).isoformat(),
    }
    save_fb_cache(fb_cache, fb_cache_path)

    return {
        "ok": True,
        "posted": True,
        "cache_key": cache_key,
        "poster_path": str(poster_path),
        "caption": copy["caption"],
        "first_comment": copy["first_comment"],
        "post_id": res["post_id"],
        "comment_id": res["comment_id"],
        "matches": matches,
        "status_message": f"تم النشر على صفحة فيسبوك وإضافة رابط الموقع في أول تعليق! (Post ID: {res['post_id']})",
    }


_HIGH_ENGAGEMENT_LEAGUES: tuple[str, ...] = (
    "دوري أبطال أوروبا",
    "دوري أبطال أفريقيا",
    "دوري روشن السعودي",
    "كأس الملك",
    "كأس الكونفيدرالية",
)

_HIGH_ENGAGEMENT_CLUBS: tuple[str, ...] = (
    "الهلال", "النصر", "الاتحاد", "الأهلي السعودي", "القادسية",
    "الأهلي", "الزمالك", "بيراميدز", "الوداد", "الرجاء", "الترجي",
    "ريال مدريد", "برشلونة", "أتلتيكو مدريد", "ليفربول", "مانشستر سيتي",
    "أرسنال", "مانشستر يونايتد", "تشيلسي", "توتنهام", "بايرن ميونخ",
    "باريس سان جيرمان", "إنتر ميلان", "ميلان", "يوفنتوس", "نابولي",
    "روما", "غلطة سراي", "طرابزون",
)


def is_high_engagement_fb_match(match: Mapping[str, Any]) -> bool:
    """Return True only for marquee leagues/clubs so weak fixtures do not tank Page reach."""
    comp = str(match.get("competition") or match.get("league") or "")
    home = str(match.get("home_team") or match.get("home_name") or "")
    away = str(match.get("away_team") or match.get("away_name") or "")
    if any(lg in comp for lg in _HIGH_ENGAGEMENT_LEAGUES):
        return True
    if any(club in home or club in away for club in _HIGH_ENGAGEMENT_CLUBS):
        return True
    return False


def _maybe_publish_live_goal_alert(
    matches: Sequence[Mapping[str, Any]],
    *,
    today_str: str,
    dry_run: bool,
    out_dir: Path,
    fb_cache: dict[str, Any],
    fb_cache_path: Path,
    blogger_cache: Mapping[str, Any],
    page_id: str | None,
    access_token: str | None,
    soft_fail: bool = False,
) -> dict[str, Any] | None:
    """Publish at most one breaking GOAL alert poster for a live marquee match."""
    for m in matches:
        status = str(m.get("status") or "").upper()
        if status not in {"IN_PLAY", "HALFTIME"} or not is_high_engagement_fb_match(m):
            continue
        events = m.get("events") or []
        goal_events = [
            ev
            for ev in events
            if isinstance(ev, Mapping)
            and any(k in str(ev.get("type") or ev.get("event_type") or "").lower() for k in ("goal", "penalty"))
            and str(ev.get("player_name") or "").strip()
        ]
        if not goal_events:
            continue
        latest_goal = goal_events[-1]
        minute_val = str(latest_goal.get("minute") or "")
        player_val = str(latest_goal.get("player_name") or "").strip()
        cache_key = f"goal:{m['id']}:{minute_val}:{player_val}:{today_str}"
        if cache_key in fb_cache.get("posts", {}):
            continue

        blogger_url = _resolve_blogger_link(str(m["id"]), "pre_match", blogger_cache)
        html = build_goal_alert_poster_html(m, latest_goal)
        poster_path = out_dir / f"goal_{m['id']}_{minute_val}_{today_str}.png"
        copy = build_goal_alert_copy(m, latest_goal, blogger_url=blogger_url)
        render_poster_png(html, poster_path)

        if dry_run or not (page_id and access_token):
            return {
                "ok": True,
                "posted": False,
                "skipped": True,
                "cache_key": cache_key,
                "poster_path": str(poster_path),
                "caption": copy["caption"],
                "first_comment": copy["first_comment"],
                "status_message": f"تم تجهيز بوستر الهدف اللحظي ({cache_key}).",
            }
        try:
            pub = publish_photo_with_first_comment(
                page_id=page_id,
                access_token=access_token,
                image_path=poster_path,
                caption=copy["caption"],
                first_comment=copy["first_comment"],
            )
            fb_cache.setdefault("posts", {})[cache_key] = {
                "post_id": pub["post_id"],
                "comment_id": pub["comment_id"],
                "poster_path": str(poster_path),
                "published_at": datetime.now(timezone.utc).isoformat(),
            }
            save_fb_cache(fb_cache, fb_cache_path)
            return {
                "ok": True,
                "posted": True,
                "skipped": False,
                "cache_key": cache_key,
                "poster_path": str(poster_path),
                "post_id": pub["post_id"],
                "comment_id": pub["comment_id"],
                "caption": copy["caption"],
                "first_comment": copy["first_comment"],
                "status_message": f"تم نشر بوستر الهدف اللحظي! ({cache_key})",
            }
        except Exception as exc:
            if not soft_fail:
                raise
            return {
                "ok": False,
                "posted": False,
                "skipped": True,
                "cache_key": cache_key,
                "error": str(exc),
                "status_message": f"تعذر نشر بوستر الهدف: {exc}",
            }
    return None


def _run_trending_matches_posts(
    *,
    matches: Sequence[Mapping[str, Any]],
    today_str: str,
    date_lbl: str,
    dry_run: bool,
    out_dir: Path,
    fb_cache: dict[str, Any],
    fb_cache_path: Path,
    blogger_cache: Mapping[str, Any],
    page_id: str | None,
    access_token: str | None,
    only_due_matches: bool = False,
    now_utc: datetime | None = None,
    soft_fail: bool = False,
) -> dict[str, Any]:
    """Generate or publish one individual post per trending match with anti-burst pacing."""
    real_matches = [m for m in matches if not is_demo_match(m)]
    if only_due_matches and now_utc is not None:
        marquee_matches = [m for m in real_matches if is_high_engagement_fb_match(m)]
        hydrated_matches = [
            hydrate_match_lineups(m) if str(m.get("stage") or "") != "post_match" and str(m.get("status") or "").upper() != "FINISHED" else dict(m)
            for m in marquee_matches
        ]
        eligible = [m for m in hydrated_matches if _is_match_due_for_auto_post(m, now_utc)]
    else:
        eligible = list(real_matches)

    if not eligible:
        if only_due_matches:
            goal_res = _maybe_publish_live_goal_alert(
                real_matches,
                today_str=today_str,
                dry_run=dry_run,
                out_dir=out_dir,
                fb_cache=fb_cache,
                fb_cache_path=fb_cache_path,
                blogger_cache=blogger_cache,
                page_id=page_id,
                access_token=access_token,
                soft_fail=soft_fail,
            )
            if goal_res is not None:
                return {
                    "ok": bool(goal_res.get("ok", True)),
                    "posted": bool(goal_res.get("posted")),
                    "skipped": bool(goal_res.get("skipped")),
                    "posted_count": 1 if goal_res.get("posted") else 0,
                    "posts": [goal_res],
                    "poster_path": goal_res.get("poster_path"),
                    "caption": goal_res.get("caption", ""),
                    "first_comment": goal_res.get("first_comment", ""),
                    "matches": list(matches),
                    "status_message": goal_res.get("status_message", ""),
                }
        return {
            "ok": True,
            "posted": False,
            "skipped": True,
            "posted_count": 0,
            "posts": [],
            "poster_path": None,
            "caption": "",
            "first_comment": "",
            "matches": list(matches),
            "status_message": "لا توجد مباريات ترند ضمن نافذة النشر (التشكيلة الرسمية أو 25 دقيقة قبل الانطلاق) حالياً.",
        }

    # Anti-burst pacing: cap live auto runs to 1 newly published match post per run (allow 1 slot if breaking confirmed lineup during cooldown)
    in_cooldown = False
    if only_due_matches and now_utc is not None and not dry_run and (page_id and access_token):
        in_cooldown = _is_within_cooldown(fb_cache, now_utc, cooldown_minutes=45)

    posts: list[dict[str, Any]] = []
    newly_posted = 0
    for match in eligible:
        m_stage = str(match.get("stage") or ("post_match" if match.get("status") == "FINISHED" else "pre_match"))
        m_key = f"match:{match['id']}:{m_stage}:{today_str}"
        already_cached = m_key in fb_cache.get("posts", {})
        if not already_cached and only_due_matches and now_utc is not None and not dry_run and (page_id and access_token):
            if newly_posted >= 1:
                continue
            if in_cooldown and not bool(match.get("lineups_confirmed")):
                continue
        res = _run_single_facebook_post(
            mode="match",
            matches=eligible,
            today_str=today_str,
            date_lbl=date_lbl,
            match_id=str(match["id"]),
            dry_run=dry_run,
            out_dir=out_dir,
            fb_cache=fb_cache,
            fb_cache_path=fb_cache_path,
            blogger_cache=blogger_cache,
            page_id=page_id,
            access_token=access_token,
            now_utc=now_utc,
            soft_fail=soft_fail,
        )
        posts.append(res)
        if res.get("posted"):
            newly_posted += 1

    if only_due_matches and newly_posted == 0:
        goal_res = _maybe_publish_live_goal_alert(
            real_matches,
            today_str=today_str,
            dry_run=dry_run,
            out_dir=out_dir,
            fb_cache=fb_cache,
            fb_cache_path=fb_cache_path,
            blogger_cache=blogger_cache,
            page_id=page_id,
            access_token=access_token,
            soft_fail=soft_fail,
        )
        if goal_res is not None:
            posts.append(goal_res)
            if goal_res.get("posted"):
                newly_posted += 1

    if not posts:
        return {
            "ok": True,
            "posted": False,
            "skipped": True,
            "posted_count": 0,
            "posts": [],
            "poster_path": None,
            "caption": "",
            "first_comment": "",
            "matches": list(matches),
            "status_message": "في فترة تهدئة لمنع النشر المتتالي (45 دقيقة بين المنشورات).",
        }

    posted_count = sum(1 for p in posts if p.get("posted"))
    errors = [str(p["error"]) for p in posts if p.get("error")]
    last = posts[-1]
    if dry_run or not (page_id and access_token):
        msg = f"تم تجهيز {len(posts)} منشورات لمباريات الترند محلياً (هاشتاجات مخصصة لكل مباراة)."
    elif posted_count:
        msg = f"تم نشر {posted_count} منشور جديد لمباريات الترند (إجمالي {len(posts)} مباراة) بهاشتاجات منفصلة!"
    elif errors:
        msg = f"تعذر نشر {len(errors)} منشور ترند على فيسبوك بسبب خطأ في التوكن/الصلاحيات."
    else:
        msg = f"جميع منشورات مباريات الترند ({len(posts)}) منشورة مسبقاً لليوم."

    return {
        "ok": len(errors) == 0,
        "posted": posted_count > 0,
        "skipped": posted_count == 0 and not errors,
        "soft_failed": bool(errors),
        "errors": errors,
        "posted_count": posted_count,
        "posts": posts,
        "poster_path": last.get("poster_path"),
        "caption": last.get("caption", ""),
        "first_comment": last.get("first_comment", ""),
        "matches": list(matches),
        "status_message": msg,
    }


def _run_live_lineups_posts(
    *,
    matches: Sequence[Mapping[str, Any]],
    today_str: str,
    dry_run: bool,
    out_dir: Path,
    fb_cache: dict[str, Any],
    fb_cache_path: Path,
    blogger_cache: Mapping[str, Any],
    page_id: str | None,
    access_token: str | None,
    now_utc: datetime,
    soft_fail: bool = False,
    max_posters_per_run: int = 4,
) -> dict[str, Any]:
    """Publish separate 3D-pitch Home & Away Starting XI posters for all confirmed tonight matches."""
    real_matches = [m for m in matches if not is_demo_match(m)]
    posts_map = fb_cache.setdefault("posts", {})
    posts: list[dict[str, Any]] = []
    errors: list[str] = []
    posted_count = 0

    for raw_match in real_matches:
        if posted_count >= max_posters_per_run:
            break
        status = str(raw_match.get("status") or "").upper()
        if status == "FINISHED":
            continue
        kickoff = _parse_kickoff_utc(raw_match.get("kickoff_time"))
        if kickoff is not None and (kickoff - now_utc) > timedelta(minutes=95):
            continue

        hydrated = (
            dict(raw_match)
            if raw_match.get("lineups_confirmed")
            else hydrate_match_lineups(raw_match)
        )
        if not hydrated.get("lineups_confirmed"):
            continue

        m_id = str(hydrated.get("id") or "")
        home = str(hydrated.get("home_team") or "")
        away = str(hydrated.get("away_team") or "")
        comp = str(hydrated.get("competition") or "مباريات اليوم")
        blogger_url = _resolve_blogger_link(m_id, "pre_match", blogger_cache)
        cinema_url = f"https://kora-stream-cinema.pages.dev/match/{m_id}"

        for side in ("home", "away"):
            if posted_count >= max_posters_per_run:
                break
            cache_key = f"lineup:{m_id}:{side}:{today_str}"
            if cache_key in posts_map:
                continue

            team_name = away if side == "away" else home
            opp_name = home if side == "away" else away
            formation = str(hydrated.get("away_formation" if side == "away" else "home_formation") or "4-2-3-1")
            starters = hydrated.get("away_lineup" if side == "away" else "home_lineup") or []
            starter_names = " • ".join(
                str(p.get("name") if isinstance(p, Mapping) else p).strip()
                for p in starters[:11]
                if str(p.get("name") if isinstance(p, Mapping) else p).strip()
            )

            poster_html = build_official_lineup_poster_html(hydrated, focus_side=side)
            poster_path = out_dir / f"lineup_{m_id}_{side}_{today_str}.png"
            render_poster_png(poster_html, poster_path)

            caption = optimize_facebook_caption(
                f"التشكيل الرسمي لنادي {team_name} أمام {opp_name} ({formation}) في {comp}!\n\n📋 الأسماء الأساسية:\n{starter_names}",
                entities=[team_name, opp_name, comp],
                cta_question=f"قيّم تشكيلة {team_name} من 10 في التعليقات! من نجم اللقاء الليلة؟",
                hashtags=[team_name, opp_name, comp, "التشكيلة_الرسمية", "مدرج_360"],
            )
            utm_blogger = build_utm_url(blogger_url, campaign=f"lineup_{side}_{today_str.replace('-', '')}")
            utm_cinema = build_utm_url(cinema_url, campaign=f"lineup_{side}_{today_str.replace('-', '')}")
            first_comment = f"📋 التغطية الكاملة ومركز المباراة المباشر:\n🔗 {utm_blogger}\n🏟️ {utm_cinema}"
            fb_seo = score_facebook_seo(caption, entities=[team_name, opp_name, comp], first_comment=first_comment)
            if not fb_seo["passed"]:
                continue

            if dry_run or not (page_id and access_token):
                posts.append({"cache_key": cache_key, "poster_path": str(poster_path), "posted": False})
                continue

            try:
                pub = publish_photo_with_first_comment(
                    page_id=page_id,
                    access_token=access_token,
                    image_path=poster_path,
                    caption=caption,
                    first_comment=first_comment,
                )
                posts_map[cache_key] = {
                    "kind": "lineup",
                    "side": side,
                    "post_id": pub["post_id"],
                    "comment_id": pub["comment_id"],
                    "poster_path": str(poster_path),
                    "published_at": datetime.now(timezone.utc).isoformat(),
                }
                save_fb_cache(fb_cache, fb_cache_path)
                posted_count += 1
                posts.append({"cache_key": cache_key, "post_id": pub["post_id"], "posted": True})
            except Exception as exc:
                if not soft_fail:
                    raise
                errors.append(f"{cache_key}: {exc}")

    return {
        "ok": not errors,
        "posted": posted_count > 0,
        "posted_count": posted_count,
        "posts": posts,
        "errors": errors,
        "status_message": f"تم نشر {posted_count} بوستر تشكيلة رسمية 3D.",
    }


def run_facebook_publisher(
    *,
    mode: str = "daily_slate",
    match_id: str | None = None,
    limit: int = 5,
    dry_run: bool = False,
    out_dir: Path = FB_ASSETS_DIR,
    fb_cache_path: Path = FB_CACHE_PATH,
    blogger_cache_path: Path = PUBLISHED_CACHE_PATH,
    now: datetime | None = None,
    soft_fail: bool = False,
    env_vars: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Generate poster + caption/first-comment and publish via Graph API if configured.

    When ``mode='auto'``, publishes ``daily_slate`` once per day, one post per trending match
    with separate hashtags, and ``daily_results`` once per day after today's trending matches finish.
    """
    current_now = now or datetime.now(timezone.utc)
    if current_now.tzinfo is None:
        current_now = current_now.replace(tzinfo=timezone.utc)
    utc_now = current_now.astimezone(timezone.utc)
    today_str = utc_now.strftime("%Y-%m-%d")
    date_lbl = format_arabic_date_label(current_now)

    effective_limit = 12 if mode == "lineups" and limit == 5 else limit
    matches = get_top_trending_matches(limit=effective_limit, now=current_now)
    if not matches:
        return {"ok": False, "posted": False, "status_message": "لم يتم العثور على مباريات اليوم.", "matches": []}

    overrides_map = _load_match_overrides_map()
    if overrides_map:
        matches = [_apply_override_metadata(m, overrides_map) for m in matches]

    blogger_cache = load_published_articles(blogger_cache_path)
    if resolve_blogger_post_urls_from_feed(blogger_cache) > 0:
        save_published_articles(blogger_cache, blogger_cache_path)
    fb_cache = load_fb_cache(fb_cache_path)
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved_env = dict(env_vars) if env_vars is not None else load_env_vars()
    page_id = _get_setting("FB_PAGE_ID", resolved_env)
    access_token = _get_setting("FB_PAGE_ACCESS_TOKEN", resolved_env)

    if mode == "lineups":
        return _run_live_lineups_posts(
            matches=matches,
            today_str=today_str,
            dry_run=dry_run,
            out_dir=out_dir,
            fb_cache=fb_cache,
            fb_cache_path=fb_cache_path,
            blogger_cache=blogger_cache,
            page_id=page_id,
            access_token=access_token,
            now_utc=utc_now,
            soft_fail=soft_fail,
        )

    if mode == "trending_matches":
        return _run_trending_matches_posts(
            matches=matches,
            today_str=today_str,
            date_lbl=date_lbl,
            dry_run=dry_run,
            out_dir=out_dir,
            fb_cache=fb_cache,
            fb_cache_path=fb_cache_path,
            blogger_cache=blogger_cache,
            page_id=page_id,
            access_token=access_token,
            soft_fail=soft_fail,
        )

    if mode == "auto":
        slate_res = _run_single_facebook_post(
            mode="daily_slate",
            matches=matches,
            today_str=today_str,
            date_lbl=date_lbl,
            match_id=None,
            dry_run=dry_run,
            out_dir=out_dir,
            fb_cache=fb_cache,
            fb_cache_path=fb_cache_path,
            blogger_cache=blogger_cache,
            page_id=page_id,
            access_token=access_token,
            soft_fail=soft_fail,
        )
        trending_res = _run_trending_matches_posts(
            matches=matches,
            today_str=today_str,
            date_lbl=date_lbl,
            dry_run=dry_run,
            out_dir=out_dir,
            fb_cache=fb_cache,
            fb_cache_path=fb_cache_path,
            blogger_cache=blogger_cache,
            page_id=page_id,
            access_token=access_token,
            only_due_matches=True,
            now_utc=utc_now,
            soft_fail=soft_fail,
        )
        results_res: dict[str, Any] | None = None
        if _daily_results_ready(matches, utc_now):
            results_res = _run_single_facebook_post(
                mode="daily_results",
                matches=matches,
                today_str=today_str,
                date_lbl=date_lbl,
                match_id=None,
                dry_run=dry_run,
                out_dir=out_dir,
                fb_cache=fb_cache,
                fb_cache_path=fb_cache_path,
                blogger_cache=blogger_cache,
                page_id=page_id,
                access_token=access_token,
                soft_fail=soft_fail,
            )
        all_errors: list[str] = []
        for sub_res in (slate_res, trending_res, results_res):
            if isinstance(sub_res, dict):
                if sub_res.get("error"):
                    all_errors.append(str(sub_res["error"]))
                all_errors.extend(str(e) for e in sub_res.get("errors", []))
        final = dict(results_res if (results_res and results_res.get("posted")) else (trending_res if trending_res.get("posted") else slate_res))
        final["daily_slate"] = slate_res
        final["trending_posts"] = trending_res["posts"]
        final["daily_results"] = results_res
        if all_errors:
            final["ok"] = False
            final["soft_failed"] = True
            final["errors"] = all_errors
            final["status_message"] = f"اكتمل التشغيل مع {len(all_errors)} تحذير في النشر على فيسبوك: {all_errors[0]}"
        return final

    return _run_single_facebook_post(
        mode=mode,
        matches=matches,
        today_str=today_str,
        date_lbl=date_lbl,
        match_id=match_id,
        dry_run=dry_run,
        out_dir=out_dir,
        fb_cache=fb_cache,
        fb_cache_path=fb_cache_path,
        blogger_cache=blogger_cache,
        page_id=page_id,
        access_token=access_token,
        soft_fail=soft_fail,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Kora Live Automated Facebook Page Publisher")
    parser.add_argument(
        "--mode",
        choices=["auto", "daily_slate", "daily_results", "trending_matches", "match", "lineups"],
        default="daily_slate",
    )
    parser.add_argument("--match-id", default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--soft-fail", action="store_true")
    args = parser.parse_args()

    result = run_facebook_publisher(
        mode=args.mode,
        match_id=args.match_id,
        dry_run=args.dry_run,
        soft_fail=args.soft_fail,
    )
    print(f"[*] {result['status_message']}")
    for err in result.get("errors", []):
        print(f"[!] Facebook warning: {err}")
    if result.get("poster_path"):
        print(f"[✓] Poster PNG: {result['poster_path']}")


if __name__ == "__main__":
    main()
