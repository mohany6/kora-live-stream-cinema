# -*- coding: utf-8 -*-
"""Algorithm-safe Arabic Facebook caption & first-comment builders for Kora Live."""

from __future__ import annotations

from datetime import datetime, timezone
import os
import re
from typing import Any, Mapping, Sequence
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from zoneinfo import ZoneInfo

DEFAULT_BLOGGER_URL = (
    (os.environ.get("BLOGGER_SITE_URL") or "https://modaraj360.blogspot.com").strip().rstrip("/") + "/"
)


def build_utm_url(
    base_url: str,
    *,
    source: str = "facebook",
    medium: str,
    campaign: str,
    content: str | None = None,
) -> str:
    """Append or update UTM parameters on ``base_url`` without losing existing query args."""
    clean = (base_url or DEFAULT_BLOGGER_URL).strip() or DEFAULT_BLOGGER_URL
    parts = urlsplit(clean)
    params = dict(parse_qsl(parts.query, keep_blank_values=True))
    params["utm_source"] = source
    params["utm_medium"] = medium
    params["utm_campaign"] = campaign
    if content:
        params["utm_content"] = content
    new_query = urlencode(params)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, new_query, parts.fragment))

_CAIRO_TZ = ZoneInfo("Africa/Cairo")
_MECCA_TZ = ZoneInfo("Asia/Riyadh")

_AR_WEEKDAYS = {
    0: "الإثنين",
    1: "الثلاثاء",
    2: "الأربعاء",
    3: "الخميس",
    4: "الجمعة",
    5: "السبت",
    6: "الأحد",
}

_AR_MONTHS = {
    1: "يناير",
    2: "فبراير",
    3: "مارس",
    4: "أبريل",
    5: "مايو",
    6: "يونيو",
    7: "يوليو",
    8: "أغسطس",
    9: "سبتمبر",
    10: "أكتوبر",
    11: "نوفمبر",
    12: "ديسمبر",
}


def _format_ar_12h(dt: datetime) -> str:
    hour = dt.hour % 12 or 12
    suffix = "ص" if dt.hour < 12 else "م"
    return f"{hour:02d}:{dt.minute:02d} {suffix}"


def format_cairo_mecca_times(kickoff_raw: Any) -> dict[str, str]:
    """Convert an ISO kickoff timestamp or datetime to formatted Cairo & Mecca 12h Arabic strings."""
    dt: datetime | None = None
    if isinstance(kickoff_raw, datetime):
        dt = kickoff_raw
    elif isinstance(kickoff_raw, str) and kickoff_raw.strip():
        try:
            dt = datetime.fromisoformat(kickoff_raw.strip().replace("Z", "+00:00"))
        except ValueError:
            dt = None

    if dt is None:
        return {"mecca": "يحدد لاحقاً", "cairo": "يحدد لاحقاً"}

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)

    return {
        "mecca": _format_ar_12h(dt.astimezone(_MECCA_TZ)),
        "cairo": _format_ar_12h(dt.astimezone(_CAIRO_TZ)),
    }


def format_arabic_date_label(now: datetime | None = None) -> str:
    """Return a clean Arabic date header like 'الجمعة 27 نوفمبر' in Mecca time."""
    cur = now or datetime.now(timezone.utc)
    if cur.tzinfo is None:
        cur = cur.replace(tzinfo=timezone.utc)
    local_dt = cur.astimezone(_MECCA_TZ)
    return f"{_AR_WEEKDAYS[local_dt.weekday()]} {local_dt.day} {_AR_MONTHS[local_dt.month]}"


_BANNED_FB_PHRASES = (
    "مشاهدة البث المباشر",
    "البث المباشر",
    "بث مباشر",
    "مشاهدة البث",
    "يلا شوت",
    "سيرفرات VIP",
    "سيرفر VIP",
    "سيرفرات البث",
    "سيرفر البث",
    "سيرفرات",
)


def _strip_urls(text: str) -> str:
    return re.sub(r"https?://\S+", "", text).replace("https://", "").replace("http://", "")


def sanitize_clean_facebook_text(text: str) -> str:
    """Ensure Facebook Page copy stays 100% clean for Meta Content Monetization (zero piracy/URLs)."""
    cleaned = _strip_urls(str(text or ""))
    for phrase in _BANNED_FB_PHRASES:
        cleaned = re.sub(re.escape(phrase), "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def build_daily_schedule_copy(
    matches: Sequence[Mapping[str, Any]],
    *,
    date_label: str | None = None,
    blogger_url: str = DEFAULT_BLOGGER_URL,
) -> dict[str, str]:
    """Generate link-free Facebook daily schedule caption + Blogger link in first comment."""
    label = date_label or format_arabic_date_label()
    lines: list[str] = [f"🔥 جدول قمم ومباريات اليوم ({label}) — لا تفوّت المتعة الكروية! ⚽✨", ""]

    top_teams: list[str] = []
    for m in matches[:5]:
        home = str(m.get("home_team") or "")
        away = str(m.get("away_team") or "")
        comp = str(m.get("competition") or "بطولة كبرى")
        ch = str(m.get("channel") or "beIN SPORTS HD")
        times = format_cairo_mecca_times(m.get("kickoff_time"))
        lines.append(f"🏆 {comp}:")
        lines.append(f"⚽ {home} 🆚 {away}")
        lines.append(f"⏰ {times['cairo']} القاهرة | {times['mecca']} مكة • 📺 {ch}")
        lines.append("")
        if len(top_teams) < 2 and home:
            top_teams.append(home)

    lines.append("👇 رابط جدول المباريات المحدّث لحظة بلحظة والتشكيلات الرسمية في أول تعليق!")
    lines.append("")
    if len(top_teams) >= 2:
        lines.append(f"💬 شاركنا توقعك في التعليقات: ما أكثر مواجهة تنتظرها اليوم بين {top_teams[0]} و{top_teams[1]}؟ 👇🔥")
    else:
        lines.append("💬 شاركنا توقعك لنتائج مباريات اليوم في التعليقات! 👇🔥")
    lines.append("")
    lines.append("#كورة_لايف #مباريات_اليوم #نتائج_مباشرة #كرة_القدم")

    caption = _strip_urls("\n".join(lines))
    target_url = build_utm_url(
        (blogger_url or DEFAULT_BLOGGER_URL).strip(),
        medium="photo_comment",
        campaign="daily_slate",
    )
    first_comment = (
        "🔗 لمتابعة النتائج الحية لحظة بلحظة، التشكيلات الرسمية، وملخصات الأهداف فور انتهاء كل مباراة:\n"
        f"{target_url}"
    )
    return {"caption": caption, "first_comment": first_comment}


def _sanitize_hashtag_token(raw: str) -> str:
    """Convert team or league names into clean Facebook-compatible hashtag tokens."""
    cleaned = re.sub(r"[^\w]+", "_", str(raw or "").strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    return cleaned


def build_match_hashtags(
    match: Mapping[str, Any],
    *,
    stage: str = "pre_match",
) -> list[str]:
    """Generate distinct, match-specific hashtags for a single trending fixture."""
    home = str(match.get("home_team") or "").strip()
    away = str(match.get("away_team") or "").strip()
    comp = str(match.get("competition") or "").strip()

    home_tag = _sanitize_hashtag_token(home)
    away_tag = _sanitize_hashtag_token(away)
    pair_tag = _sanitize_hashtag_token(f"{home}_{away}") if (home_tag and away_tag) else ""
    comp_tag = _sanitize_hashtag_token(comp)

    stage_tags = (
        ["ملخص_المباراة", "أهداف_اليوم"]
        if stage == "post_match"
        else ["مباريات_اليوم", "توقعات_المباريات"]
    )
    raw_tokens = [home_tag, away_tag, pair_tag, comp_tag, *stage_tags, "كورة_لايف"]

    seen: set[str] = set()
    tags: list[str] = []
    for token in raw_tokens:
        if not token or token in seen:
            continue
        seen.add(token)
        tags.append(f"#{token}")
    return tags


def _extract_starters(lineup: Any, *, limit: int = 11) -> list[dict[str, str]]:
    """Extract up to 11 starting XI players from lineup data."""
    if not isinstance(lineup, Sequence) or isinstance(lineup, (str, bytes)):
        return []
    starters = [p for p in lineup if isinstance(p, Mapping) and p.get("is_starter", True)]
    if not starters:
        starters = [p for p in lineup if isinstance(p, Mapping)]
    out: list[dict[str, str]] = []
    for p in starters[:limit]:
        name = str(p.get("name") or p.get("player_name") or "").strip()
        if not name:
            continue
        num = str(p.get("number") or "").strip()
        pos = str(p.get("position") or "").strip()
        out.append({"name": name, "number": num, "position": pos})
    return out


def _format_squad_caption_lines(match: Mapping[str, Any]) -> list[str]:
    if match.get("lineups_confirmed") is False:
        return []
    home = str(match.get("home_team") or "").strip()
    away = str(match.get("away_team") or "").strip()
    h_starters = _extract_starters(match.get("home_lineup"))
    a_starters = _extract_starters(match.get("away_lineup"))
    if not (h_starters or a_starters):
        return []

    lines = ["", "📋 التشكيلة الرسمية للمباراة:"]
    if h_starters:
        h_form = str(match.get("home_formation") or "").strip()
        h_hdr = f"🟢 {home} ({h_form}):" if h_form else f"🟢 {home}:"
        names = " • ".join(f"{p['name']} ({p['number']})" if p["number"] else p["name"] for p in h_starters)
        lines.append(f"{h_hdr} {names}")
    if a_starters:
        a_form = str(match.get("away_formation") or "").strip()
        a_hdr = f"🔵 {away} ({a_form}):" if a_form else f"🔵 {away}:"
        names = " • ".join(f"{p['name']} ({p['number']})" if p["number"] else p["name"] for p in a_starters)
        lines.append(f"{a_hdr} {names}")
    return lines


_IGNORED_PLACEHOLDERS = {"", "يحدد لاحقاً", "غير معروف", "ملعب اللقاء", "None", "null"}


def _row_val(row: Any, key: str, default: Any = None) -> Any:
    """Read a standings row field uniformly from either a Mapping or an object."""
    if isinstance(row, Mapping):
        return row.get(key, default)
    return getattr(row, key, default)


def _as_int(val: Any) -> int | None:
    try:
        return int(val) if val is not None else None
    except (TypeError, ValueError):
        return None


def _format_standings_caption_lines(match: Mapping[str, Any]) -> list[str]:
    """Build Meta-safe Arabic standings & points-gap storyline lines for a match caption."""
    raw_standings = match.get("standings")
    if not isinstance(raw_standings, Sequence) or isinstance(raw_standings, (str, bytes)):
        return []

    home = str(match.get("home_team") or "").strip()
    away = str(match.get("away_team") or "").strip()
    home_row = None
    away_row = None
    leader_row = None

    for row in raw_standings:
        if not isinstance(row, Mapping) and not hasattr(row, "position"):
            continue
        pos = _as_int(_row_val(row, "position"))
        name = str(_row_val(row, "team_name_ar") or "").strip()
        if pos == 1 and leader_row is None:
            leader_row = row
        if home_row is None and (_row_val(row, "is_home") is True or (home and name == home)):
            home_row = row
        if away_row is None and (_row_val(row, "is_away") is True or (away and name == away)):
            away_row = row

    if home_row is None and away_row is None:
        return []

    lines: list[str] = ["", "📊 موقف الفريقين في جدول الترتيب:"]
    for row, fallback_name in ((home_row, home), (away_row, away)):
        if row is None:
            continue
        team_name = str(_row_val(row, "team_name_ar") or fallback_name).strip()
        pos = _as_int(_row_val(row, "position"))
        pts = _as_int(_row_val(row, "points"))
        played = _as_int(_row_val(row, "played"))
        if not team_name or pos is None or pts is None:
            continue
        played_part = f" ({played} مباراة)" if played is not None else ""
        lines.append(f"▪ {team_name}: المركز {pos} برصيد {pts} نقطة{played_part}")

    if len(lines) == 2:
        return []

    hook_line = ""
    h_pts = _as_int(_row_val(home_row, "points")) if home_row is not None else None
    a_pts = _as_int(_row_val(away_row, "points")) if away_row is not None else None
    h_played = _as_int(_row_val(home_row, "played")) if home_row is not None else None
    a_played = _as_int(_row_val(away_row, "played")) if away_row is not None else None
    min_played = min((p for p in (h_played, a_played) if p is not None), default=0)

    if h_pts is not None and a_pts is not None and abs(h_pts - a_pts) <= 3 and (h_pts == a_pts or min_played >= 3):
        gap = abs(h_pts - a_pts)
        hook_line = (
            "🔥 مواجهة مباشرة متساوية النقاط في صراع الجدول!"
            if gap == 0
            else f"🔥 صراع مباشر متقارب بفارق {gap} نقطة فقط في جدول الترتيب!"
        )

    if not hook_line:
        for row, fallback_name in ((home_row, home), (away_row, away)):
            if row is None:
                continue
            r_pos = _as_int(_row_val(row, "position"))
            gf = _as_int(_row_val(row, "goals_for"))
            ga = _as_int(_row_val(row, "goals_against"))
            r_name = str(_row_val(row, "team_name_ar") or fallback_name).strip()
            if r_pos == 1 and ga == 0 and gf is not None and gf > 0 and r_name:
                hook_line = f"🏆 {r_name} يدخل اللقاء متصدراً بشباك نظيفة (+{gf} أهداف)!"
                break

    if not hook_line and leader_row is not None:
        l_pts = _as_int(_row_val(leader_row, "points"))
        l_name = str(_row_val(leader_row, "team_name_ar") or "").strip()
        for row, fallback_name in ((home_row, home), (away_row, away)):
            if row is None or l_pts is None or not l_name:
                continue
            r_pos = _as_int(_row_val(row, "position"))
            r_pts = _as_int(_row_val(row, "points"))
            r_name = str(_row_val(row, "team_name_ar") or fallback_name).strip()
            if r_pos is not None and 2 <= r_pos <= 4 and r_pts is not None and l_pts > r_pts:
                hook_line = f"⚡ {r_name} يلاحق المتصدر {l_name} ({l_pts} نقطة) بفارق {l_pts - r_pts} نقطة!"
                break

    if not hook_line and h_pts is not None and a_pts is not None and abs(h_pts - a_pts) <= 3:
        gap = abs(h_pts - a_pts)
        hook_line = f"🔥 صراع مباشر متقارب بفارق {gap} نقطة فقط في جدول الترتيب!"

    if hook_line:
        lines.append(hook_line)
    return lines


def build_match_copy(
    match: Mapping[str, Any],
    *,
    stage: str = "pre_match",
    blogger_url: str = DEFAULT_BLOGGER_URL,
) -> dict[str, str]:
    """Generate link-free Facebook caption + first comment for a single pre-match or post-match card."""
    home = str(match.get("home_team") or "")
    away = str(match.get("away_team") or "")
    comp = str(match.get("competition") or "مواجهة كبرى")
    ch = str(match.get("channel") or "beIN SPORTS HD")
    times = format_cairo_mecca_times(match.get("kickoff_time"))
    h_score = match.get("home_score") or 0
    a_score = match.get("away_score") or 0
    hashtags_line = " ".join(build_match_hashtags(match, stage=stage))

    if stage == "post_match":
        caption_lines = [
            f"🏁 صافرة النهاية | {home} ({h_score}) 🆚 ({a_score}) {away} 🔥⚽",
            f"🏆 {comp}",
            "",
            "👇 ملخص وأهداف المباراة وإحصائيات اللقاء كاملة في أول تعليق!",
            "",
            f"💬 برأيك من يستحق لقب رجل المباراة بين نجوم {home} و{away}؟ شاركنا رأيك! 👇",
            "",
            hashtags_line,
        ]
        comment_prefix = "🎥 لمتابعة ملخص وأهداف المباراة وتفاصيل اللقاء كاملة:"
    else:
        squad_lines = _format_squad_caption_lines(match)
        standings_lines = _format_standings_caption_lines(match)
        meta_extra_lines: list[str] = []
        commentator = str(match.get("commentator") or "").strip()
        venue = str(match.get("venue") or match.get("stadium") or "").strip()
        if commentator not in _IGNORED_PLACEHOLDERS:
            meta_extra_lines.append(f"🎙️ المعلق: {commentator}")
        if venue not in _IGNORED_PLACEHOLDERS:
            meta_extra_lines.append(f"🏟️ الملعب: {venue}")

        raw_confirmed = match.get("lineups_confirmed")
        lineups_confirmed = (
            bool(raw_confirmed)
            if raw_confirmed is not None
            else (
                len(_extract_starters(match.get("home_lineup"))) >= 11
                and len(_extract_starters(match.get("away_lineup"))) >= 11
            )
        )
        if lineups_confirmed:
            headline = f"📋 التشكيلة الرسمية نزلت! 🔥 | {home} 🆚 {away} ⚽"
            debate_q = (
                f"💬 مين نجم المباراة من التشكيلة دي؟ وهل المدرب أخطأ في أي مركز؟ "
                f"اكتب رأيك وتابع الصفحة عشان نتيجة وتقييمات اللقاء توصلّك فوراً 🔔👇"
            )
        else:
            headline = f"🔥 قمة منتظرة اليوم | {home} 🆚 {away} ⚽✨"
            debate_q = (
                f"💬 توقعك للنتيجة الصح قبل صافرة البداية؟ اكتب توقعك في كومنت 👇 "
                f"وتابع الصفحة عشان النتيجة والتشكيلة الرسمية توصلّك لحظة بلحظة 🔔🔥"
            )
        caption_lines = [
            headline,
            f"🏆 {comp}",
            f"⏰ {times['cairo']} بتوقيت القاهرة | {times['mecca']} بتوقيت مكة",
            f"📺 القناة الناقلة: {ch}",
            *meta_extra_lines,
            *standings_lines,
            *squad_lines,
            "",
            "👇 مركز المباراة والتشكيلة الكاملة والإحصائيات في أول تعليق!",
            "",
            debate_q,
            "",
            hashtags_line,
        ]
        comment_prefix = "🔗 مركز المباراة — التشكيلة الرسمية والإحصائيات والنتيجة المباشرة:"

    match_id = str(match.get("id") or "featured").strip() or "featured"
    target_url = build_utm_url(
        (blogger_url or DEFAULT_BLOGGER_URL).strip(),
        medium="photo_comment",
        campaign=f"match_{match_id}",
        content=stage,
    )
    return {
        "caption": sanitize_clean_facebook_text("\n".join(caption_lines)),
        "first_comment": f"{comment_prefix}\n{target_url}",
    }


def build_quiet_day_copy(
    *,
    title: str,
    rows: Sequence[str],
    debate_question: str,
    blogger_url: str = DEFAULT_BLOGGER_URL,
) -> dict[str, str]:
    """Generate a high-engagement quiet-day Arabic football debate post (Standings / Top Scorers / Comparison)."""
    lines = [
        f"🔥 {title} ⚽📊",
        "",
        *[f"▪ {r}" for r in rows[:6]],
        "",
        f"💬 {debate_question} 👇",
        "🔔 تابع الصفحة عشان أخبار وجداول وترتيب الدوريات توصلّك يومياً!",
        "",
        "#مدرج_360 #كرة_القدم #دوري_روشن #الدوري_الإنجليزي #تحليل_كروي",
    ]
    target_url = build_utm_url(
        (blogger_url or DEFAULT_BLOGGER_URL).strip(),
        medium="photo_comment",
        campaign="quiet_day_evergreen",
    )
    return {
        "caption": sanitize_clean_facebook_text("\n".join(lines)),
        "first_comment": f"📊 جدول الترتيب الكامل وأهم مباريات الأسبوع:\n{target_url}",
    }


def build_daily_results_copy(
    matches: Sequence[Mapping[str, Any]],
    *,
    date_label: str | None = None,
    blogger_url: str = DEFAULT_BLOGGER_URL,
) -> dict[str, str]:
    """Generate link-free Facebook caption + first comment summarizing today's final match results."""
    label = date_label or format_arabic_date_label()
    lines: list[str] = [f"🏁 حصاد ونتائج مباريات اليوم ({label}) — أرقام وإثارة حتى صافرة النهاية! 🔥⚽", ""]

    for m in matches[:5]:
        home = str(m.get("home_team") or "")
        away = str(m.get("away_team") or "")
        comp = str(m.get("competition") or "بطولة كبرى")
        h_score = int(m.get("home_score") or 0)
        a_score = int(m.get("away_score") or 0)
        lines.append(f"🏆 {comp}:")
        lines.append(f"✅ {home} ({h_score}) 🆚 ({a_score}) {away}")
        lines.append("")

    lines.append("👇 ملخصات الأهداف والترتيب المحدّث وإحصائيات كل مباراة في أول تعليق!")
    lines.append("")
    lines.append("💬 ما أكثر نتيجة فاجأتك اليوم، ومن هو نجم الجولة برأيك؟ شاركنا في التعليقات! 👇🔥")
    lines.append("")
    lines.append("#مدرج_360 #نتائج_مباريات_اليوم #أهداف_اليوم #كرة_القدم")

    target_url = build_utm_url(
        (blogger_url or DEFAULT_BLOGGER_URL).strip(),
        medium="photo_comment",
        campaign="daily_results",
    )
    first_comment = (
        "🎥 لمتابعة ملخصات وأهداف مباريات اليوم وجداول الترتيب المحدّثة:\n"
        f"{target_url}"
    )
    return {"caption": sanitize_clean_facebook_text("\n".join(lines)), "first_comment": first_comment}


def build_goal_alert_copy(
    match: Mapping[str, Any],
    goal_event: Mapping[str, Any],
    *,
    blogger_url: str = DEFAULT_BLOGGER_URL,
) -> dict[str, str]:
    """Generate a link-free instant GOAL alert Facebook caption with debate CTA + first comment URL."""
    home = str(match.get("home_team") or "")
    away = str(match.get("away_team") or "")
    comp = str(match.get("competition") or "بطولة كبرى")
    h_score = int(match.get("home_score") or 0)
    a_score = int(match.get("away_score") or 0)
    scorer = str(goal_event.get("player_name") or "هدف جديد")
    minute = str(goal_event.get("minute") or "")
    assist = str(goal_event.get("assist_player") or "").strip()

    lines = [
        f"🚨 جوووول! {scorer} يهز الشباك في الدقيقة {minute}' ⚽🔥",
        f"🏆 {comp}: {home} ({h_score}) 🆚 ({a_score}) {away}",
    ]
    if assist:
        lines.append(f"🎯 صناعة رائعة من: {assist}")
    lines.extend([
        "",
        "💬 هل تتوقع عودة الفريق المنافس أم حُسمت المباراة؟ اكتب توقعك الآن 👇",
        "📌 تغطية الأهداف والإحصائيات لحظة بلحظة في أول تعليق!",
        "",
        f"#مدرج_360 #أهداف_اليوم #{home.replace(' ', '_')} #{away.replace(' ', '_')}",
    ])

    target_url = build_utm_url(
        (blogger_url or DEFAULT_BLOGGER_URL).strip(),
        medium="photo_comment",
        campaign="goal_alert",
    )
    return {
        "caption": sanitize_clean_facebook_text("\n".join(lines)),
        "first_comment": f"⚽ لمتابعة تفاصيل الأهداف والإحصائيات لحظة بلحظة:\n{target_url}",
    }
