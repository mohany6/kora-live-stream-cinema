# -*- coding: utf-8 -*-
"""Cyber-Stadium 1200x1200 HTML-to-PNG poster generator via Headless Chrome/Edge."""

from __future__ import annotations

import html
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Mapping, Sequence

from src.live_score.domain.facebook_caption import (
    format_arabic_date_label,
    format_cairo_mecca_times,
)

FALLBACK_LOGO_URL = "https://cdn-icons-png.flaticon.com/512/53/53283.png"
STADIUM_BACKDROP_PATH = Path(__file__).resolve().parents[3] / "assets" / "facebook" / "stadium_backdrop.jpg"


def _stadium_backdrop_css() -> str:
    if not STADIUM_BACKDROP_PATH.exists():
        return ""
    uri = STADIUM_BACKDROP_PATH.resolve().as_uri()
    return f"""
    .canvas::before {{
      content: "";
      position: absolute;
      inset: 0;
      background: url("{uri}") center top/cover no-repeat;
      filter: blur(1px) brightness(0.62) contrast(1.16) saturate(1.22);
      z-index: 0;
    }}
    .canvas::after {{
      content: "";
      position: absolute;
      inset: 0;
      background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='0.06'/%3E%3C/svg%3E");
      pointer-events: none;
      z-index: 1;
    }}"""

_BROWSER_CANDIDATES = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "google-chrome",
    "chromium",
    "chromium-browser",
    "msedge",
)

_BASE_POSTER_CSS = """
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body {
      width: 1200px;
      height: 1200px;
      overflow: hidden;
      background: #070812;
      font-family: 'Cairo', system-ui, sans-serif;
      color: #f8fafc;
    }
    .canvas {
      position: relative;
      width: 1200px;
      height: 1200px;
      padding: 36px 46px 32px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      overflow: hidden;
      background:
        radial-gradient(circle at 20% 15%, rgba(124, 58, 237, 0.24) 0%, transparent 48%),
        radial-gradient(circle at 80% 15%, rgba(245, 183, 0, 0.18) 0%, transparent 45%),
        linear-gradient(180deg, rgba(7, 8, 18, 0.50) 0%, rgba(18, 21, 40, 0.82) 48%, rgba(7, 8, 18, 0.97) 100%);
    }
    .pitch-bg {
      position: absolute;
      inset: 22px;
      border: 1px solid rgba(16, 185, 129, 0.14);
      border-radius: 28px;
      pointer-events: none;
    }
    .pitch-circle {
      position: absolute;
      top: 50%;
      left: 50%;
      width: 340px;
      height: 340px;
      transform: translate(-50%, -50%);
      border-radius: 50%;
      border: 1px solid rgba(6, 182, 212, 0.08);
      pointer-events: none;
    }
    .header {
      position: relative;
      z-index: 2;
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding-bottom: 22px;
      border-bottom: 1px solid rgba(255, 255, 255, 0.09);
    }
    .brand { display: flex; align-items: center; gap: 18px; }
    .brand-badge {
      width: 72px; height: 72px; border-radius: 20px;
      background: linear-gradient(135deg, #10b981 0%, #06b6d4 100%);
      display: flex; align-items: center; justify-content: center;
      font-size: 36px; box-shadow: 0 8px 28px rgba(16, 185, 129, 0.45);
    }
    .brand-text h1 { font-size: 40px; font-weight: 900; line-height: 1.1; }
    .brand-text h1 span { color: #34d399; }
    .brand-text p { font-size: 18px; font-weight: 700; color: #94a3b8; margin-top: 2px; }
    .date-pill {
      background: rgba(16, 185, 129, 0.14);
      border: 1.5px solid rgba(16, 185, 129, 0.45);
      color: #34d399;
      padding: 12px 26px;
      border-radius: 999px;
      font-size: 22px;
      font-weight: 800;
    }
    .footer {
      position: relative; z-index: 2;
      display: flex; align-items: center; justify-content: space-between;
      padding-top: 18px; border-top: 1px solid rgba(255, 255, 255, 0.09);
    }
    .cta-box { display: flex; align-items: center; gap: 12px; font-size: 22px; font-weight: 800; color: #e2e8f0; }
    .cta-pill {
      background: linear-gradient(135deg, #10b981 0%, #059669 100%);
      color: #ffffff; padding: 8px 22px; border-radius: 999px;
      font-size: 19px; font-weight: 900;
    }
    .site-tag { font-family: 'Chakra Petch', sans-serif; font-size: 20px; font-weight: 700; color: #34d399; }
"""


def find_headless_browser() -> str | None:
    """Locate Chrome or Edge executable on Windows or Linux CI."""
    for candidate in _BROWSER_CANDIDATES:
        p = Path(candidate)
        if p.is_absolute():
            if p.exists():
                return str(p)
        else:
            found = shutil.which(candidate)
            if found:
                return found
    return None


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


def build_daily_schedule_poster_html(
    matches: Sequence[Mapping[str, Any]],
    *,
    date_label: str | None = None,
) -> str:
    """Build 1200x1200 Cyber-Stadium HTML for up to 5 top daily matches."""
    label = _esc(date_label or format_arabic_date_label())
    cards_html: list[str] = []

    for idx, m in enumerate(matches[:5]):
        home = _esc(m.get("home_team") or "")
        away = _esc(m.get("away_team") or "")
        h_logo = _esc(m.get("home_logo") or FALLBACK_LOGO_URL)
        a_logo = _esc(m.get("away_logo") or FALLBACK_LOGO_URL)
        comp = _esc(m.get("competition") or "بطولة كبرى")
        ch = _esc(m.get("channel") or "beIN SPORTS HD")
        times = format_cairo_mecca_times(m.get("kickoff_time"))
        cls = "card featured" if idx < 2 else "card"
        cards_html.append(
            f"""
      <div class="{cls}">
        <div class="team home">
          <div class="logo-wrap"><img src="{h_logo}" alt="{home}" onerror="this.onerror=null;this.src='{FALLBACK_LOGO_URL}';"/></div>
          <div class="team-name">{home}</div>
        </div>
        <div class="center">
          <span class="league-tag">{comp}</span>
          <div class="time-box">{_esc(times['mecca'])}</div>
          <div class="time-sub">مكة • {_esc(times['cairo'])} القاهرة</div>
          <div class="channel-tag">📺 <bdi>{ch}</bdi></div>
        </div>
        <div class="team away">
          <div class="team-name">{away}</div>
          <div class="logo-wrap"><img src="{a_logo}" alt="{away}" onerror="this.onerror=null;this.src='{FALLBACK_LOGO_URL}';"/></div>
        </div>
      </div>"""
        )

    backdrop_uri = STADIUM_BACKDROP_PATH.resolve().as_uri() if STADIUM_BACKDROP_PATH.exists() else ""
    bg_img_css = f'background-image: url("{backdrop_uri}");' if backdrop_uri else ""

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8" />
  <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@700;800;900&family=Chakra+Petch:wght@700;800&display=swap" rel="stylesheet" />
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: 1080px; height: 1350px; overflow: hidden;
      font-family: 'Cairo', sans-serif; color: #f8fafc; background: #07131d;
    }}
    .poster {{
      position: relative; width: 1080px; height: 1350px; overflow: hidden;
      {bg_img_css} background-size: cover; background-position: center;
    }}
    .wash {{
      position: absolute; inset: 0; z-index: 1;
      background: linear-gradient(128deg, rgba(200, 16, 46, 0.86) 0%, rgba(15, 23, 42, 0.78) 42%, rgba(2, 132, 199, 0.72) 74%, rgba(6, 28, 24, 0.94) 100%);
    }}
    .spine {{
      position: absolute; left: 18px; top: 50%;
      writing-mode: vertical-rl; transform: translateY(-50%) rotate(180deg);
      font-family: 'Chakra Petch', sans-serif; font-size: 90px; font-weight: 800; letter-spacing: 5px;
      color: #ffffff; white-space: nowrap; z-index: 3;
      text-shadow: 0 8px 28px rgba(0, 0, 0, 0.72); pointer-events: none;
    }}
    .layout {{
      position: relative; z-index: 2; width: 100%; height: 100%;
      padding: 44px 40px 36px 136px;
      display: flex; flex-direction: column; justify-content: space-between; gap: 18px;
    }}
    .header {{ display: flex; justify-content: space-between; align-items: center; gap: 14px; }}
    .brand-text h1 {{ font-size: 40px; font-weight: 900; color: #ffffff; line-height: 1.1; text-shadow: 0 4px 16px rgba(0,0,0,0.6); }}
    .brand-text h1 span {{ color: #34d399; }}
    .brand-text p {{ font-size: 17px; font-weight: 800; color: #e2e8f0; margin-top: 4px; }}
    .date-pill {{
      background: #c8102e; color: #ffffff; font-size: 20px; font-weight: 900;
      padding: 10px 22px; border-radius: 12px; box-shadow: 0 10px 24px rgba(0,0,0,0.4); white-space: nowrap;
    }}
    .matches {{ display: flex; flex-direction: column; gap: 14px; flex: 1; justify-content: center; }}
    .card {{
      background: rgba(8, 22, 34, 0.68); backdrop-filter: blur(8px);
      border: 1px solid rgba(255, 255, 255, 0.16); border-radius: 16px; padding: 15px 20px;
      display: grid; grid-template-columns: 1fr 220px 1fr; align-items: center; gap: 12px;
      box-shadow: 0 12px 30px rgba(0, 0, 0, 0.35);
    }}
    .card.featured {{
      border-color: rgba(52, 211, 153, 0.6);
      background: rgba(8, 28, 38, 0.78);
    }}
    .team {{ display: flex; align-items: center; gap: 12px; }}
    .team.away {{ justify-content: flex-end; }}
    .logo-wrap {{
      width: 62px; height: 62px; border-radius: 50%; background: rgba(255, 255, 255, 0.96);
      border: 3px solid #ffffff; display: flex; align-items: center; justify-content: center;
      padding: 7px; flex-shrink: 0; box-shadow: 0 6px 16px rgba(0,0,0,0.35);
    }}
    .logo-wrap img {{ width: 46px; height: 46px; object-fit: contain; }}
    .team-name {{ font-size: 22px; font-weight: 900; color: #ffffff; line-height: 1.2; }}
    .center {{ display: flex; flex-direction: column; align-items: center; text-align: center; gap: 4px; }}
    .league-tag {{
      font-size: 12px; font-weight: 900; color: #ffffff;
      background: rgba(200, 16, 46, 0.85); padding: 2px 12px; border-radius: 999px; white-space: nowrap;
    }}
    .time-box {{ font-family: 'Chakra Petch', 'Cairo', sans-serif; font-size: 30px; font-weight: 800; color: #ffffff; }}
    .time-box.score-mode {{ display: inline-flex; align-items: center; justify-content: center; gap: 10px; font-size: 36px; color: #34d399; direction: rtl; }}
    .time-sub {{ font-size: 13px; font-weight: 800; color: #34d399; }}
    .channel-tag {{ display: inline-flex; align-items: center; justify-content: center; gap: 4px; font-size: 12px; font-weight: 800; color: #cbd5e1; }}
    .ribbon {{
      background: #c8102e; color: #ffffff; text-align: center;
      font-size: 24px; font-weight: 900; padding: 12px 22px; border-radius: 10px;
      box-shadow: 0 10px 24px rgba(0,0,0,0.4);
    }}
    .foot-panel {{
      background: rgba(6, 16, 26, 0.78); border: 1px solid rgba(255,255,255,0.14);
      border-radius: 12px; padding: 13px 20px; text-align: center;
      font-size: 19px; font-weight: 900; color: #34d399;
    }}
  </style>
</head>
<body>
  <div class="poster">
    <div class="wash"></div>
    <div class="spine">TODAY MATCHES</div>
    <div class="layout">
      <header class="header">
        <div class="brand-text">
          <h1>أهم مباريات <span>اليوم</span></h1>
          <p>كورة لايف — جدول القمم والتغطية اللحظية</p>
        </div>
        <div class="date-pill">{label}</div>
      </header>
      <main class="matches">
        {"".join(cards_html)}
      </main>
      <div class="ribbon">التشكيلات والتفاصيل في أول تعليق  •  KORA LIVE</div>
      <div class="foot-panel">⚽ تابع النتائج والتشكيلات وملخصات الأهداف لحظة بلحظة 🔔</div>
    </div>
  </div>
</body>
</html>"""


def build_daily_results_poster_html(
    matches: Sequence[Mapping[str, Any]],
    *,
    date_label: str | None = None,
) -> str:
    """Build 1200x1200 Cyber-Stadium HTML summarizing today's final match results."""
    label = _esc(date_label or format_arabic_date_label())
    cards_html: list[str] = []

    for idx, m in enumerate(matches[:5]):
        home = _esc(m.get("home_team") or "")
        away = _esc(m.get("away_team") or "")
        h_logo = _esc(m.get("home_logo") or FALLBACK_LOGO_URL)
        a_logo = _esc(m.get("away_logo") or FALLBACK_LOGO_URL)
        comp = _esc(m.get("competition") or "بطولة كبرى")
        h_score = int(m.get("home_score") or 0)
        a_score = int(m.get("away_score") or 0)
        cls = "card featured" if idx < 2 else "card"
        cards_html.append(
            f"""
      <div class="{cls}">
        <div class="team home">
          <div class="logo-wrap"><img src="{h_logo}" alt="{home}" onerror="this.onerror=null;this.src='{FALLBACK_LOGO_URL}';"/></div>
          <div class="team-name">{home}</div>
        </div>
        <div class="center">
          <span class="league-tag">{comp}</span>
          <div class="time-box score-mode" data-score="{h_score} - {a_score}" dir="rtl"><span class="score-home">{h_score}</span><span class="score-sep">-</span><span class="score-away">{a_score}</span></div>
          <div class="time-sub">نتيجة نهائية</div>
        </div>
        <div class="team away">
          <div class="team-name">{away}</div>
          <div class="logo-wrap"><img src="{a_logo}" alt="{away}" onerror="this.onerror=null;this.src='{FALLBACK_LOGO_URL}';"/></div>
        </div>
      </div>"""
        )

    base = build_daily_schedule_poster_html([], date_label=label)
    return (
        base.replace("TODAY MATCHES", "DAILY RESULTS")
        .replace("<h1>أهم مباريات <span>اليوم</span></h1>", "<h1>نتائج مباريات <span>اليوم</span></h1>")
        .replace("<main class=\"matches\">\n        \n      </main>", f"<main class=\"matches\">\n        {''.join(cards_html)}\n      </main>")
        .replace("تابع النتائج والتشكيلات وملخصات الأهداف", "ملخصات الأهداف وترتيب الفرق في أول تعليق")
    )


def _render_squad_column(team_name: str, formation: Any, lineup: Any, accent_cls: str) -> str:
    starters = [p for p in (lineup or []) if isinstance(p, Mapping) and p.get("is_starter", True)][:11]
    if not starters and isinstance(lineup, Sequence) and not isinstance(lineup, (str, bytes)):
        starters = [p for p in lineup if isinstance(p, Mapping)][:11]
    form_badge = f"<span class='form-badge'>{_esc(formation)}</span>" if formation else ""
    rows = []
    for p in starters:
        name = _esc(p.get("name") or p.get("player_name") or "")
        if not name:
            continue
        num = _esc(p.get("number") or "-")
        pos = _esc(p.get("position") or "")
        pos_html = f"<span class='pos-tag'>{pos}</span>" if pos else ""
        rows.append(
            f"<div class='player-row'><span class='jersey'>{num}</span><span class='p-name'>{name}</span>{pos_html}</div>"
        )
    if not rows:
        rows.append("<div class='player-empty'>التشكيلة لم تُعلن بعد</div>")
    return f"""
        <div class="squad-col {accent_cls}">
          <div class="squad-head"><span>{_esc(team_name)}</span>{form_badge}</div>
          <div class="squad-list">{''.join(rows)}</div>
        </div>"""


def _render_post_match_panel(match: Mapping[str, Any]) -> str:
    """Render winner verdict banner and RTL-aligned goalscorers grid for post-match posters."""
    home_raw = str(match.get("home_team") or "").strip()
    away_raw = str(match.get("away_team") or "").strip()
    home_en = str(match.get("home_team_en") or "").strip().lower()
    away_en = str(match.get("away_team_en") or "").strip().lower()
    home_id = str(match.get("home_team_id") or "").strip()
    away_id = str(match.get("away_team_id") or "").strip()
    h_score = int(match.get("home_score") or 0)
    a_score = int(match.get("away_score") or 0)

    if h_score > a_score:
        verdict = f"🏆 انتصار مثير لصالح {_esc(home_raw)}"
    elif a_score > h_score:
        verdict = f"🏆 انتصار مثير لصالح {_esc(away_raw)}"
    else:
        verdict = f"🤝 نهاية اللقاء بالتعادل الإيجابي ({h_score} - {a_score})" if h_score > 0 else "🤝 نهاية اللقاء بالتعادل السلبي (0 - 0)"

    home_goals: list[str] = []
    away_goals: list[str] = []
    for ev in match.get("events") or []:
        if not isinstance(ev, Mapping):
            continue
        ev_type = str(ev.get("type") or ev.get("event_type") or "").strip().lower()
        if "goal" not in ev_type and "penalty" not in ev_type:
            continue
        player = _esc(ev.get("player_name") or ev.get("player") or "هدف")
        minute = _esc(ev.get("minute") or "")
        min_html = f"<span class='g-min'><bdi>{minute}'</bdi></span>" if minute else ""
        chip = f"<div class='goal-item'><span>⚽ <bdi>{player}</bdi></span>{min_html}</div>"

        ev_tid = str(ev.get("team_id") or "").strip()
        ev_tname = str(ev.get("team_name_ar") or ev.get("team_name") or ev.get("team") or "").strip().lower()
        is_home_ev = (
            (home_id and ev_tid == home_id)
            or (ev_tname and (ev_tname == home_raw.lower() or (home_en and ev_tname == home_en)))
        )
        is_away_ev = (
            (away_id and ev_tid == away_id)
            or (ev_tname and (ev_tname == away_raw.lower() or (away_en and ev_tname == away_en)))
        )
        if is_home_ev and not is_away_ev:
            home_goals.append(chip)
        elif is_away_ev and not is_home_ev:
            away_goals.append(chip)

    def _cap_col(items: list[str]) -> str:
        if not items:
            return "<div class='goal-empty'>—</div>"
        if len(items) > 6:
            return "".join(items[:5]) + f"<div class='goal-more'>+{len(items) - 5} أهداف أخرى</div>"
        return "".join(items)

    goals_html = ""
    if home_goals or away_goals:
        goals_html = f"""
        <div class="goals-grid">
          <div class="goals-col">
            <div class="goals-hdr">أهداف {_esc(home_raw)} ({h_score})</div>
            {_cap_col(home_goals)}
          </div>
          <div class="goals-col">
            <div class="goals-hdr">أهداف {_esc(away_raw)} ({a_score})</div>
            {_cap_col(away_goals)}
          </div>
        </div>"""

    return f"""
      <div class="post-summary-wrap">
        <div class="verdict-banner">{verdict}</div>
        {goals_html}
      </div>"""


def build_match_poster_html(match: Mapping[str, Any], *, stage: str = "pre_match") -> str:
    """Build 4:5 (1080x1350) Stadium Editorial HTML for a pre-match VS or post-match result card."""
    home = _esc(match.get("home_team") or "")
    away = _esc(match.get("away_team") or "")
    h_logo = _esc(match.get("home_logo") or FALLBACK_LOGO_URL)
    a_logo = _esc(match.get("away_logo") or FALLBACK_LOGO_URL)
    comp = _esc(match.get("competition") or "مواجهة كبرى")
    ch = _esc(match.get("channel") or "beIN SPORTS HD")
    venue = _esc(match.get("venue") or match.get("stadium") or "ملعب اللقاء")
    times = format_cairo_mecca_times(match.get("kickoff_time"))
    h_score = int(match.get("home_score") or 0)
    a_score = int(match.get("away_score") or 0)

    is_post = stage == "post_match"
    home_winner = is_post and h_score > a_score
    away_winner = is_post and a_score > h_score
    raw_confirmed = match.get("lineups_confirmed")
    has_squads = (not is_post) and (raw_confirmed is not False) and bool(match.get("home_lineup") or match.get("away_lineup"))
    badge_text = "النتيجة النهائية" if is_post else ("التشكيلة الرسمية" if has_squads else "قمة اليوم")
    spine_text = "FULL TIME" if is_post else "MATCHDAY CLASH"
    if is_post:
        h_cls = " winner" if home_winner else ""
        a_cls = " winner" if away_winner else ""
        center_html = (
            f"<div class='score-hero' data-score='{h_score} - {a_score}' dir='rtl'>"
            f"<span class='score-num home{h_cls}'>{h_score}</span>"
            f"<span class='score-sep'>-</span>"
            f"<span class='score-num away{a_cls}'>{a_score}</span>"
            f"</div>"
        )
    else:
        center_html = "<div class='score-hero'>VS</div>"
    center_sub = "ملخص الأهداف والتقييمات في أول تعليق" if is_post else f"{times['mecca']} مكة • {times['cairo']} القاهرة"
    ribbon_text = "من نجم المباراة؟ اكتب رأيك  •  FULL TIME" if is_post else "اكتب توقعك للنتيجة الآن  •  MATCHDAY"

    primary_accent, sky_accent = _resolve_club_palette(str(match.get("home_team") or ""))
    if is_post:
        primary_accent = "#d97706"
    backdrop_uri = STADIUM_BACKDROP_PATH.resolve().as_uri() if STADIUM_BACKDROP_PATH.exists() else ""
    bg_img_css = f'background-image: url("{backdrop_uri}");' if backdrop_uri else ""

    squads_html = ""
    if is_post:
        squads_html = _render_post_match_panel(match)
    elif has_squads:
        h_col = _render_squad_column(str(match.get("home_team") or ""), match.get("home_formation"), match.get("home_lineup"), "home-col")
        a_col = _render_squad_column(str(match.get("away_team") or ""), match.get("away_formation"), match.get("away_lineup"), "away-col")
        squads_html = f"<div class='squads-grid'>{h_col}{a_col}</div>"

    h_player_img = _esc(match.get("home_player_img") or "")
    a_player_img = _esc(match.get("away_player_img") or "")
    h_player_html = f"<img class='player-cutout home' src='{h_player_img}' alt='' onerror='this.style.display=\"none\"'/>" if h_player_img else ""
    a_player_html = f"<img class='player-cutout away' src='{a_player_img}' alt='' onerror='this.style.display=\"none\"'/>" if a_player_img else ""

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8" />
  <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@700;800;900&family=Chakra+Petch:wght@700;800&display=swap" rel="stylesheet" />
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: 1080px; height: 1350px; overflow: hidden;
      font-family: 'Cairo', sans-serif; color: #f8fafc; background: #07131d;
    }}
    .poster {{
      position: relative; width: 1080px; height: 1350px; overflow: hidden;
      {bg_img_css} background-size: cover; background-position: center;
    }}
    .wash {{
      position: absolute; inset: 0; z-index: 1;
      background: linear-gradient(128deg, {primary_accent}dd 0%, {primary_accent}88 34%, {sky_accent}99 68%, rgba(6, 28, 24, 0.94) 100%);
    }}
    .spine {{
      position: absolute; left: 18px; top: 50%;
      writing-mode: vertical-rl; transform: translateY(-50%) rotate(180deg);
      font-family: 'Chakra Petch', sans-serif; font-size: 88px; font-weight: 800; letter-spacing: 5px;
      color: #ffffff; white-space: nowrap; z-index: 3;
      text-shadow: 0 8px 28px rgba(0, 0, 0, 0.72); pointer-events: none;
    }}
    .layout {{
      position: relative; z-index: 2; width: 100%; height: 100%;
      padding: 34px 42px 28px 136px;
      display: flex; flex-direction: column; justify-content: space-between; gap: 14px;
    }}
    .top-bar {{ display: flex; justify-content: space-between; align-items: center; }}
    .comp-pill {{
      background: {primary_accent}; color: #ffffff;
      padding: 10px 26px; border-radius: 12px; font-size: 22px; font-weight: 900;
      box-shadow: 0 10px 24px rgba(0,0,0,0.4);
    }}
    .stage-pill {{
      background: rgba(5, 8, 17, 0.85); color: #34d399; border: 1.5px solid rgba(52,211,153,0.5);
      padding: 8px 24px; border-radius: 999px; font-size: 20px; font-weight: 900;
    }}
    .hero-card {{
      position: relative; flex: 1; min-height: 0; overflow: hidden;
      background: rgba(8, 22, 34, 0.66); backdrop-filter: blur(10px);
      border: 1.5px solid rgba(255, 255, 255, 0.18); border-radius: 24px;
      padding: 16px 24px; display: flex; flex-direction: column;
      align-items: center; justify-content: center; gap: 10px;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.55);
    }}
    .player-cutout {{
      position: absolute; top: 18px; width: 250px; height: 300px; object-fit: contain; object-position: top center;
      opacity: 0.92; pointer-events: none; z-index: 1;
      -webkit-mask-image: linear-gradient(to bottom, black 72%, transparent 100%);
      mask-image: linear-gradient(to bottom, black 72%, transparent 100%);
    }}
    .player-cutout.home {{ right: 12px; filter: drop-shadow(0 0 22px rgba(16, 185, 129, 0.65)); }}
    .player-cutout.away {{ left: 12px; filter: drop-shadow(0 0 22px rgba(56, 189, 248, 0.65)); }}
    .hero-card > *:not(.player-cutout) {{ position: relative; z-index: 2; }}
    .vs-grid {{ width: 100%; display: grid; grid-template-columns: 1fr 220px 1fr; align-items: center; gap: 14px; }}
    .big-team {{ display: flex; flex-direction: column; align-items: center; gap: 14px; text-align: center; }}
    .crest-wrap {{
      width: 150px; height: 150px; border-radius: 50%; background: rgba(255,255,255,0.96);
      border: 6px solid #ffffff; padding: 14px; display: flex; align-items: center; justify-content: center;
      box-shadow: 0 16px 38px rgba(0, 0, 0, 0.5);
    }}
    .crest-wrap img {{ width: 100%; height: 100%; object-fit: contain; }}
    .big-name {{ font-size: 30px; font-weight: 900; color: #ffffff; text-shadow: 0 4px 16px rgba(0,0,0,0.9); }}
    .crest-wrap.winner {{ border-color: #34d399; box-shadow: 0 0 36px rgba(52, 211, 153, 0.55); }}
    .win-pill {{ background: linear-gradient(135deg, #10b981 0%, #059669 100%); color: #ffffff; font-size: 14px; font-weight: 900; padding: 3px 14px; border-radius: 999px; }}
    .score-hero {{
      font-family: 'Chakra Petch', sans-serif; font-size: 84px; font-weight: 800; color: #ffffff;
      display: flex; align-items: center; justify-content: center; gap: 18px;
      text-shadow: 0 6px 28px rgba(0,0,0,0.7); direction: rtl;
    }}
    .score-num.winner {{ color: #34d399; text-shadow: 0 0 28px rgba(52, 211, 153, 0.55); }}
    .score-sep {{ color: rgba(255, 255, 255, 0.6); font-size: 56px; }}
    .meta-glass {{
      width: 100%; background: rgba(5, 12, 22, 0.78); border: 1px solid rgba(255,255,255,0.14);
      border-radius: 16px; padding: 16px 22px; display: flex; flex-direction: column; align-items: center; gap: 8px;
    }}
    .info-bar {{ font-size: 24px; font-weight: 900; color: #34d399; }}
    .channel-sub {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: 10px; font-size: 19px; font-weight: 800; color: #cbd5e1; }}
    .meta-chip {{ display: inline-flex; align-items: center; gap: 6px; }}
    .post-summary-wrap {{ width: 100%; display: flex; flex-direction: column; gap: 12px; }}
    .verdict-banner {{
      width: 100%; text-align: center; background: rgba(16, 185, 129, 0.16);
      border: 1px solid rgba(52, 211, 153, 0.45); color: #ecfdf5;
      border-radius: 12px; padding: 7px 14px; font-size: 18px; font-weight: 900;
    }}
    .goals-grid {{ width: 100%; display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }}
    .goals-col {{ background: rgba(5, 12, 22, 0.8); border-radius: 14px; padding: 8px 12px; border: 1px solid rgba(255,255,255,0.14); display: flex; flex-direction: column; gap: 4px; }}
    .goals-hdr {{ font-size: 16px; font-weight: 900; color: #fbbf24; padding-bottom: 4px; border-bottom: 1px solid rgba(255,255,255,0.14); }}
    .goal-item {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; font-size: 14px; font-weight: 800; color: #f8fafc; }}
    .g-min {{ font-family: 'Chakra Petch', sans-serif; color: #34d399; font-size: 13px; }}
    .goal-empty, .goal-more {{ font-size: 13px; color: #94a3b8; font-weight: 700; text-align: center; }}
    .squads-grid {{ width: 100%; display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }}
    .squad-col {{ background: rgba(5, 12, 22, 0.8); border-radius: 14px; padding: 10px 14px; border: 1px solid rgba(255,255,255,0.14); }}
    .squad-head {{ display: flex; justify-content: space-between; font-size: 17px; font-weight: 900; margin-bottom: 6px; padding-bottom: 4px; border-bottom: 1px solid rgba(255,255,255,0.14); }}
    .form-badge {{ background: #34d399; color: #050811; padding: 1px 8px; border-radius: 999px; font-size: 13px; }}
    .player-row {{ display: flex; align-items: center; gap: 8px; font-size: 14px; font-weight: 800; padding: 2px 0; }}
    .jersey {{ font-family: 'Chakra Petch', sans-serif; color: #fbbf24; width: 24px; text-align: center; }}
    .p-name {{ flex: 1; text-align: right; }}
    .ribbon {{
      background: {primary_accent}; color: #ffffff; text-align: center;
      font-size: 26px; font-weight: 900; padding: 13px 24px; border-radius: 10px;
      box-shadow: 0 10px 26px rgba(0,0,0,0.45);
    }}
    .foot-panel {{
      background: rgba(6, 16, 26, 0.78); border: 1px solid rgba(255,255,255,0.14);
      border-radius: 12px; padding: 14px 22px; text-align: center;
      font-size: 20px; font-weight: 900; color: #34d399;
    }}
  </style>
</head>
<body>
  <div class="poster">
    <div class="wash"></div>
    <div class="spine">{spine_text}</div>
    <div class="layout">
      <div class="top-bar">
        <div class="comp-pill">🏆 {comp}</div>
        <div class="stage-pill">{_esc(badge_text)}</div>
      </div>
      <div class="hero-card">
        {h_player_html}
        {a_player_html}
        <div class="vs-grid">
          <div class="big-team">
            <div class="crest-wrap{' winner' if home_winner else ''}"><img src="{h_logo}" alt="{home}" onerror="this.onerror=null;this.src='{FALLBACK_LOGO_URL}';"/></div>
            <div class="big-name">{home}</div>
            {'<div class="win-pill">🏆 الفائز</div>' if home_winner else ''}
          </div>
          {center_html}
          <div class="big-team">
            <div class="crest-wrap{' winner' if away_winner else ''}"><img src="{a_logo}" alt="{away}" onerror="this.onerror=null;this.src='{FALLBACK_LOGO_URL}';"/></div>
            <div class="big-name">{away}</div>
            {'<div class="win-pill">🏆 الفائز</div>' if away_winner else ''}
          </div>
        </div>
        <div class="meta-glass">
          <div class="info-bar">{_esc(center_sub)}</div>
          <div class="channel-sub"><span class="meta-chip">📺 <bdi>{ch}</bdi></span><span class="meta-dot">•</span><span class="meta-chip">🏟️ <bdi>{venue}</bdi></span></div>
        </div>
        {squads_html}
      </div>
      <div class="ribbon">{ribbon_text}</div>
      <div class="foot-panel">⚽ كورة لايف — تابع الصفحة للتشكيلات والنتائج لحظة بلحظة 🔔</div>
    </div>
  </div>
</body>
</html>"""


def render_poster_png(
    html_content: str,
    out_path: Path,
    *,
    browser_bin: str | None = None,
    timeout_s: int = 25,
) -> Path:
    """Render HTML poster content to a 1200x1200 PNG using headless Chrome or Edge."""
    browser = browser_bin or find_headless_browser()
    if not browser:
        raise RuntimeError("No Chrome or Edge browser executable found for poster rendering.")

    out_path = Path(out_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.NamedTemporaryFile("w", suffix=".html", encoding="utf-8", delete=False) as tmp:
        tmp.write(html_content)
        tmp_html = Path(tmp.name)

    try:
        win_size = "1080,1350" if ("1350px" in html_content and "1080px" in html_content) else "1200,1200"
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--force-device-scale-factor=1",
            f"--window-size={win_size}",
            "--hide-scrollbars",
            "--virtual-time-budget=6000",
            f"--screenshot={out_path}",
            tmp_html.as_uri(),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
        if result.returncode != 0 or not out_path.exists():
            raise RuntimeError(f"Headless browser failed (rc={result.returncode}): {result.stderr}")
        return out_path
    finally:
        try:
            tmp_html.unlink(missing_ok=True)
        except OSError:
            pass


_CLUB_COLOR_PALETTE: dict[str, tuple[str, str]] = {
    "بايرن": ("#dc052d", "#0284c7"),
    "ريال مدريد": ("#1e3a8a", "#f59e0b"),
    "برشلونة": ("#a50044", "#004d98"),
    "ليفربول": ("#c8102e", "#0f766e"),
    "أرسنال": ("#ef0107", "#1e3a8a"),
    "مانشستر سيتي": ("#0284c7", "#1e293b"),
    "مانشستر يونايتد": ("#da291c", "#111827"),
    "تشيلسي": ("#034694", "#0ea5e9"),
    "الهلال": ("#0052a5", "#0ea5e9"),
    "النصر": ("#ca8a04", "#1d4ed8"),
    "الاتحاد": ("#d97706", "#111827"),
    "الأهلي": ("#c8102e", "#0f172a"),
    "الزمالك": ("#dc2626", "#1e293b"),
    "نوتنغهام": ("#dd0000", "#0284c7"),
}


def _resolve_club_palette(team_name: str) -> tuple[str, str]:
    clean = str(team_name or "").strip()
    for key, pair in _CLUB_COLOR_PALETTE.items():
        if key in clean:
            return pair
    return ("#c8102e", "#0284c7")


def _layout_players_by_formation(players: Any, formation: str = "") -> list[list[dict[str, str]]]:
    """Group up to 11 starters into [GK] + outfield formation rows (e.g. [1, 4, 2, 3, 1])."""
    normalized: list[dict[str, str]] = []
    for p in list(players or [])[:11]:
        if isinstance(p, Mapping):
            name = str(p.get("name") or p.get("player_name") or "").strip()
            if not name:
                continue
            normalized.append(
                {
                    "name": name,
                    "number": str(p.get("number") or "•").strip(),
                    "headshot_url": str(p.get("headshot_url") or "").strip(),
                }
            )
        else:
            name = str(p).strip()
            if name:
                normalized.append({"name": name, "number": "•", "headshot_url": ""})

    if not normalized:
        return []

    raw_nums = [int(x) for x in re.findall(r"\d+", str(formation or "")) if int(x) > 0]
    if sum(raw_nums) != 10 or len(raw_nums) < 2:
        raw_nums = [4, 3, 3]

    rows: list[list[dict[str, str]]] = [[normalized[0]]]
    idx = 1
    for count in raw_nums:
        chunk = normalized[idx : idx + count]
        if chunk:
            rows.append(chunk)
        idx += count
    if idx < len(normalized):
        rows.append(normalized[idx:])
    return rows


def build_team_3d_pitch_lineup_poster_html(
    match: Mapping[str, Any],
    *,
    side: str = "home",
) -> str:
    """Build a 1080x1350 (4:5) 3D-perspective Stadium Pitch Official Lineup poster for one team."""
    focus = "away" if side == "away" else "home"
    home = html.escape(str(match.get("home_team") or "الفريق المضيف"))
    away = html.escape(str(match.get("away_team") or "الفريق الضيف"))
    team_name = away if focus == "away" else home
    comp = html.escape(str(match.get("competition") or "دوري أبطال أوروبا"))
    formation = html.escape(
        str(match.get("away_formation" if focus == "away" else "home_formation") or "4-2-3-1")
    )
    h_logo = html.escape(str(match.get("home_logo") or FALLBACK_LOGO_URL), quote=True)
    a_logo = html.escape(str(match.get("away_logo") or FALLBACK_LOGO_URL), quote=True)
    players = match.get("away_lineup" if focus == "away" else "home_lineup") or []

    home_accent, _ = _resolve_club_palette(str(match.get("home_team") or ""))
    away_accent, _ = _resolve_club_palette(str(match.get("away_team") or ""))
    focus_accent = away_accent if focus == "away" else home_accent
    backdrop_uri = STADIUM_BACKDROP_PATH.resolve().as_uri() if STADIUM_BACKDROP_PATH.exists() else ""
    bg_img_css = f'background-image: url("{backdrop_uri}");' if backdrop_uri else ""

    # Render striker row at top of 3D pitch down to GK at bottom.
    gk_first_rows = _layout_players_by_formation(players, formation)
    top_down_rows = list(reversed(gk_first_rows))

    pitch_rows_html: list[str] = []
    for r_idx, row in enumerate(top_down_rows):
        n_cols = len(row)
        avatar_sz = 68 if n_cols >= 5 else (76 if n_cols == 4 else 84)
        nodes: list[str] = []
        for p in row:
            short_name = html.escape(p["name"].split()[-1] if len(p["name"]) > 14 else p["name"])
            num = html.escape(p["number"] or "•")
            hs = html.escape(p["headshot_url"], quote=True)
            img_tag = (
                f'<img src="{hs}" alt="" onerror="this.style.display=\'none\';this.nextElementSibling.style.display=\'flex\';"/>'
                if hs
                else ""
            )
            fallback_disp = "none" if hs else "flex"
            badge_tag = f'<span class="p-badge">{num}</span>' if hs else ""
            nodes.append(
                f'<div class="p-node">'
                f'<div class="p-avatar" style="width:{avatar_sz}px;height:{avatar_sz}px;">'
                f"{img_tag}"
                f'<span class="p-num-fb" style="display:{fallback_disp};">{num}</span>'
                f"{badge_tag}"
                f"</div>"
                f'<div class="p-plate">{short_name}</div>'
                f"</div>"
            )
        pitch_rows_html.append(f'<div class="pitch-row pitch-row-{r_idx}">{"".join(nodes)}</div>')

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8" />
  <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@700;800;900&family=Chakra+Petch:wght@700;800&display=swap" rel="stylesheet" />
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: 1080px; height: 1350px; overflow: hidden;
      font-family: 'Cairo', sans-serif; color: #f8fafc; background: #070812;
    }}
    .poster {{
      position: relative; width: 1080px; height: 1350px; overflow: hidden;
      {bg_img_css} background-size: cover; background-position: center;
      display: flex; flex-direction: column; justify-content: space-between;
      padding: 28px 40px 96px;
    }}
    .wash {{
      position: absolute; inset: 0; z-index: 1;
      background:
        radial-gradient(circle at 18% 14%, {home_accent}cc 0%, transparent 45%),
        radial-gradient(circle at 82% 14%, {away_accent}cc 0%, transparent 45%),
        linear-gradient(180deg, rgba(7,8,18,0.82) 0%, rgba(10,14,32,0.72) 48%, rgba(7,8,18,0.95) 100%);
    }}
    .header {{
      position: relative; z-index: 3;
      display: grid; grid-template-columns: 150px 1fr 150px; align-items: center; gap: 16px;
      text-align: center; direction: rtl;
    }}
    .crest-box {{
      width: 132px; height: 132px; margin: 0 auto; border-radius: 50%;
      background: rgba(255,255,255,0.95); border: 4px solid #F5B700;
      display: flex; align-items: center; justify-content: center; padding: 14px;
      box-shadow: 0 12px 32px rgba(0,0,0,0.6);
    }}
    .crest-box img {{ width: 100%; height: 100%; object-fit: contain; }}
    .comp-pill {{
      display: inline-block; background: rgba(245,183,0,0.18); border: 1px solid #F5B700;
      color: #F5B700; font-size: 20px; font-weight: 900; padding: 4px 18px; border-radius: 999px;
      margin-bottom: 8px;
    }}
    .match-title {{
      font-size: 38px; font-weight: 900; color: #FFFFFF; line-height: 1.2;
      text-shadow: 0 4px 20px rgba(0,0,0,0.85);
    }}
    .team-sub {{
      margin-top: 8px; display: inline-block;
      background: {focus_accent}; color: #FFFFFF; border: 2px solid #F5B700;
      padding: 6px 22px; border-radius: 10px; font-size: 24px; font-weight: 900;
    }}
    .pitch-stage {{
      position: relative; z-index: 2; height: 840px; flex: none; margin: 8px 0;
      display: flex; align-items: center; justify-content: center;
      perspective: 1100px;
    }}
    .pitch-bg {{
      position: absolute; inset: 12px 34px 24px;
      background: repeating-linear-gradient(
        180deg,
        #166534 0px, #166534 54px,
        #15803d 54px, #15803d 108px
      );
      border: 4px solid rgba(255,255,255,0.88);
      border-radius: 18px;
      transform: rotateX(18deg);
      transform-origin: center 55%;
      box-shadow: 0 28px 70px rgba(0,0,0,0.8), inset 0 0 60px rgba(0,0,0,0.35);
      overflow: hidden;
    }}
    .pitch-line-mid {{
      position: absolute; top: 50%; left: 0; right: 0; height: 3px;
      background: rgba(255,255,255,0.75);
    }}
    .pitch-circle {{
      position: absolute; top: 50%; left: 50%; width: 170px; height: 170px;
      transform: translate(-50%, -50%); border: 3px solid rgba(255,255,255,0.75); border-radius: 50%;
    }}
    .pitch-box-top {{
      position: absolute; top: 0; left: 50%; width: 380px; height: 110px;
      transform: translateX(-50%); border: 3px solid rgba(255,255,255,0.75); border-top: none;
    }}
    .pitch-box-bot {{
      position: absolute; bottom: 0; left: 50%; width: 420px; height: 120px;
      transform: translateX(-50%); border: 3px solid rgba(255,255,255,0.75); border-bottom: none;
    }}
    .players-layer {{
      position: relative; z-index: 4; width: 100%; height: 100%;
      padding: 26px 56px 22px;
      display: flex; flex-direction: column; justify-content: space-between;
    }}
    .pitch-row {{
      display: flex; justify-content: space-evenly; align-items: center; gap: 10px;
      direction: ltr;
    }}
    .p-node {{
      display: flex; flex-direction: column; align-items: center; gap: 4px;
      min-width: 118px;
    }}
    .p-avatar {{
      position: relative; border-radius: 50%;
      background: linear-gradient(145deg, #1e293b, #0f172a);
      border: 3px solid #F5B700; overflow: hidden;
      box-shadow: 0 8px 20px rgba(0,0,0,0.65);
    }}
    .p-avatar img {{ width: 100%; height: 100%; object-fit: cover; object-position: top center; }}
    .p-num-fb {{
      width: 100%; height: 100%; align-items: center; justify-content: center;
      font-family: 'Chakra Petch', sans-serif; font-size: 28px; font-weight: 800; color: #F5B700;
    }}
    .p-badge {{
      position: absolute; bottom: -2px; right: -2px;
      background: #070812; color: #F5B700; border: 1.5px solid #F5B700;
      border-radius: 999px; font-family: 'Chakra Petch', sans-serif;
      font-size: 13px; font-weight: 800; padding: 1px 7px;
    }}
    .p-plate {{
      background: linear-gradient(180deg, #ffffff 0%, #e2e8f0 100%);
      color: #070812; border: 2px solid #F5B700; border-radius: 6px;
      padding: 2px 10px; font-size: 15px; font-weight: 900;
      white-space: nowrap; max-width: 165px; overflow: hidden; text-overflow: ellipsis;
      box-shadow: 0 4px 12px rgba(0,0,0,0.6);
    }}
    .footer {{
      position: relative; z-index: 3;
      display: flex; justify-content: space-between; align-items: center;
      background: rgba(18,21,40,0.92); border: 1.5px solid rgba(245,183,0,0.55);
      border-radius: 14px; padding: 12px 22px;
    }}
    .brand-tag {{
      background: #070812; color: #F5B700; border: 2px solid #F5B700;
      padding: 4px 16px; border-radius: 8px; font-family: 'Chakra Petch', sans-serif;
      font-size: 20px; font-weight: 800; letter-spacing: 1px;
    }}
    .cta-txt {{ font-size: 20px; font-weight: 900; color: #F8FAFC; }}
  </style>
</head>
<body>
  <div class="poster">
    <div class="wash"></div>
    <div class="header">
      <div class="crest-box"><img src="{h_logo}" alt="" onerror="this.src='{FALLBACK_LOGO_URL}'"/></div>
      <div>
        <div class="comp-pill">🏆 {comp}</div>
        <div class="match-title">{home} × {away}</div>
        <div class="team-sub">التشكيلة الرسمية: {team_name} <span dir="ltr">({formation})</span></div>
      </div>
      <div class="crest-box"><img src="{a_logo}" alt="" onerror="this.src='{FALLBACK_LOGO_URL}'"/></div>
    </div>
    <div class="pitch-stage">
      <div class="pitch-bg">
        <div class="pitch-box-top"></div>
        <div class="pitch-line-mid"></div>
        <div class="pitch-circle"></div>
        <div class="pitch-box-bot"></div>
      </div>
      <div class="players-layer">
        {"".join(pitch_rows_html)}
      </div>
    </div>
    <div class="footer">
      <span class="cta-txt">🔥 قيّم التشكيلة من 10 في التعليقات 👇</span>
      <span class="brand-tag">MODARAJ 360</span>
    </div>
  </div>
</body>
</html>"""


def build_official_lineup_poster_html(
    match: Mapping[str, Any],
    *,
    focus_side: str | None = None,
) -> str:
    """Build a 4:5 (1080x1350) Official Starting XI poster (3D Pitch when focus_side is set)."""
    if focus_side in ("home", "away"):
        return build_team_3d_pitch_lineup_poster_html(match, side=focus_side)
    home = html.escape(str(match.get("home_team") or "الفريق المضيف"))
    away = html.escape(str(match.get("away_team") or "الفريق الضيف"))
    comp = html.escape(str(match.get("competition") or "مواجهة كبرى"))
    h_form = html.escape(str(match.get("home_formation") or "4-3-3"))
    a_form = html.escape(str(match.get("away_formation") or "4-3-3"))
    h_logo = html.escape(str(match.get("home_logo") or FALLBACK_LOGO_URL), quote=True)
    a_logo = html.escape(str(match.get("away_logo") or FALLBACK_LOGO_URL), quote=True)
    primary_accent, sky_accent = _resolve_club_palette(str(match.get("home_team") or ""))
    backdrop_uri = STADIUM_BACKDROP_PATH.resolve().as_uri() if STADIUM_BACKDROP_PATH.exists() else ""
    bg_img_css = f'background-image: url("{backdrop_uri}");' if backdrop_uri else ""

    def _render_glass_rows(players: Any) -> str:
        rows = []
        for p in (players or [])[:11]:
            if isinstance(p, Mapping):
                name = html.escape(str(p.get("name") or p.get("player_name") or ""))
                num = html.escape(str(p.get("number") or "•"))
            else:
                name, num = html.escape(str(p)), "•"
            if not name:
                continue
            rows.append(
                f"<div class='g-row'><span class='g-num'>{num}</span><span class='g-name'>{name}</span></div>"
            )
        return "\n".join(rows)

    h_rows = _render_glass_rows(match.get("home_lineup"))
    a_rows = _render_glass_rows(match.get("away_lineup"))

    bench_names: list[str] = []
    for p in (match.get("home_bench") or [])[:8]:
        nm = str(p.get("name") if isinstance(p, Mapping) else p).strip()
        if nm:
            bench_names.append(html.escape(nm))
    bench_line = " • ".join(bench_names) if bench_names else f"{home} ({h_form}) 🆚 {away} ({a_form}) — التشكيلة الرسمية الكاملة"

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8" />
  <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@700;800;900&family=Chakra+Petch:wght@700;800&display=swap" rel="stylesheet" />
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: 1080px; height: 1350px; overflow: hidden;
      font-family: 'Cairo', sans-serif; color: #f8fafc;
      background: #07131d;
    }}
    .poster {{
      position: relative; width: 1080px; height: 1350px; overflow: hidden;
      {bg_img_css}
      background-size: cover; background-position: center;
    }}
    .wash {{
      position: absolute; inset: 0;
      background: linear-gradient(128deg, {primary_accent}dd 0%, {primary_accent}88 34%, {sky_accent}99 68%, rgba(6, 28, 24, 0.92) 100%);
      z-index: 1;
    }}
    .spine {{
      position: absolute; left: 18px; top: 50%;
      writing-mode: vertical-rl;
      transform: translateY(-50%) rotate(180deg);
      font-family: 'Chakra Petch', sans-serif;
      font-size: 92px; font-weight: 800; letter-spacing: 5px;
      color: #ffffff; white-space: nowrap; z-index: 3;
      text-shadow: 0 8px 28px rgba(0, 0, 0, 0.7);
      pointer-events: none;
    }}
    .layout {{
      position: relative; z-index: 2; width: 100%; height: 100%;
      padding: 46px 42px 36px 136px;
      display: flex; flex-direction: column; justify-content: space-between;
    }}
    .top-grid {{
      display: grid; grid-template-columns: 270px 1fr; gap: 26px; align-items: start;
      direction: ltr;
    }}
    .hero-rail {{
      display: flex; flex-direction: column; align-items: center; gap: 14px; text-align: center;
    }}
    .league-box {{
      background: {primary_accent}; color: #ffffff;
      padding: 12px 22px; border-radius: 12px; width: 100%;
      box-shadow: 0 10px 26px rgba(0, 0, 0, 0.45);
    }}
    .league-box .ar {{ font-size: 21px; font-weight: 900; display: block; }}
    .league-box .tag {{ font-family: 'Chakra Petch', sans-serif; font-size: 13px; letter-spacing: 2px; opacity: 0.92; }}
    .club-label {{ font-size: 22px; font-weight: 900; color: #050811; text-shadow: 0 1px 10px rgba(255,255,255,0.45); }}
    .crest-wrap {{
      width: 156px; height: 156px; border-radius: 50%;
      background: rgba(255, 255, 255, 0.95);
      border: 6px solid #ffffff;
      display: flex; align-items: center; justify-content: center; padding: 14px;
      box-shadow: 0 14px 36px rgba(0, 0, 0, 0.45);
    }}
    .crest-wrap img {{ width: 100%; height: 100%; object-fit: contain; }}
    .vs-txt {{ font-family: 'Chakra Petch', sans-serif; font-size: 24px; font-weight: 800; color: #050811; letter-spacing: 3px; }}
    .form-chip {{
      display: inline-block; background: rgba(5, 8, 17, 0.85); color: #34d399;
      font-family: 'Chakra Petch', sans-serif; font-size: 16px; font-weight: 800;
      padding: 4px 14px; border-radius: 999px;
    }}
    .xi-dual {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px; direction: rtl; }}
    .glass-col {{
      background: rgba(8, 22, 34, 0.62);
      backdrop-filter: blur(8px);
      border: 1px solid rgba(255, 255, 255, 0.16);
      border-radius: 14px; overflow: hidden;
      box-shadow: 0 16px 40px rgba(0, 0, 0, 0.4);
    }}
    .col-hdr {{
      background: rgba(5, 8, 17, 0.78); padding: 10px 14px;
      display: flex; justify-content: space-between; align-items: center;
      border-bottom: 2px solid {primary_accent};
    }}
    .col-hdr strong {{ font-size: 19px; font-weight: 900; color: #ffffff; }}
    .col-hdr span {{ font-family: 'Chakra Petch', sans-serif; font-size: 15px; font-weight: 800; color: #34d399; direction: ltr; }}
    .g-row {{
      display: flex; align-items: center; justify-content: space-between; gap: 10px;
      padding: 9px 14px; border-bottom: 1px solid rgba(255, 255, 255, 0.12);
    }}
    .g-row:last-child {{ border-bottom: none; }}
    .g-num {{
      font-family: 'Chakra Petch', sans-serif; font-size: 20px; font-weight: 800;
      color: #ffffff; min-width: 30px; text-align: center;
    }}
    .g-name {{ font-size: 17px; font-weight: 800; color: #f8fafc; flex: 1; text-align: right; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
    .ribbon {{
      background: {primary_accent}; color: #ffffff;
      text-align: center; font-size: 26px; font-weight: 900; letter-spacing: 1px;
      padding: 12px 24px; border-radius: 8px;
      box-shadow: 0 10px 26px rgba(0, 0, 0, 0.45);
    }}
    .bench-panel {{
      background: rgba(6, 16, 26, 0.72); backdrop-filter: blur(8px);
      border: 1px solid rgba(255, 255, 255, 0.14); border-radius: 12px;
      padding: 18px 24px; text-align: center;
    }}
    .bench-txt {{ font-size: 20px; font-weight: 800; color: #f8fafc; line-height: 1.6; }}
    .brand-foot {{ margin-top: 10px; font-size: 18px; font-weight: 900; color: #34d399; }}
  </style>
</head>
<body>
  <div class="poster">
    <div class="wash"></div>
    <div class="spine">SQUAD LINEUP</div>
    <div class="layout">
      <div class="top-grid">
        <div class="hero-rail">
          <div class="league-box">
            <span class="ar">🏆 {comp}</span>
            <span class="tag">التشكيلة الرسمية</span>
          </div>
          <div class="club-label">{home}</div>
          <div class="crest-wrap"><img src="{h_logo}" alt="" onerror="this.src='{FALLBACK_LOGO_URL}'"/></div>
          <div class="vs-txt">VERSUS</div>
          <div class="crest-wrap"><img src="{a_logo}" alt="" onerror="this.src='{FALLBACK_LOGO_URL}'"/></div>
          <div class="club-label">{away}</div>
          <div class="form-chip">{h_form} • {a_form}</div>
        </div>
        <div class="xi-dual">
          <div class="glass-col">
            <div class="col-hdr"><strong>{home}</strong><span>{h_form}</span></div>
            {h_rows}
          </div>
          <div class="glass-col">
            <div class="col-hdr"><strong>{away}</strong><span>{a_form}</span></div>
            {a_rows}
          </div>
        </div>
      </div>
      <div class="ribbon">دكة البدلاء  •  SUBSTITUTES</div>
      <div class="bench-panel">
        <div class="bench-txt">{bench_line}</div>
        <div class="brand-foot">⚽ كورة لايف — تابع الصفحة عشان نتيجة وتقييمات المباراة توصلّك فوراً 🔔</div>
      </div>
    </div>
  </div>
</body>
</html>"""


def build_quiet_day_evergreen_poster_html(
    *,
    title: str,
    rows: Sequence[str],
    subtitle: str = "تحليل كورة لايف اليومي",
) -> str:
    """Build a 4:5 (1080x1350) Stadium Editorial Quiet-Day Standings/Comparison poster."""
    backdrop_uri = STADIUM_BACKDROP_PATH.resolve().as_uri() if STADIUM_BACKDROP_PATH.exists() else ""
    bg_img_css = f'background-image: url("{backdrop_uri}");' if backdrop_uri else ""
    items_html = "\n".join(
        f"<div class='q-row'><span class='q-idx'>{i}</span><span class='q-txt'>{html.escape(str(r))}</span></div>"
        for i, r in enumerate(rows[:6], start=1)
    )
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8" />
  <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@700;800;900&family=Chakra+Petch:wght@700;800&display=swap" rel="stylesheet" />
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: 1080px; height: 1350px; overflow: hidden;
      font-family: 'Cairo', sans-serif; color: #f8fafc; background: #07131d;
    }}
    .poster {{
      position: relative; width: 1080px; height: 1350px; overflow: hidden;
      {bg_img_css} background-size: cover; background-position: center;
    }}
    .wash {{
      position: absolute; inset: 0; z-index: 1;
      background: linear-gradient(128deg, rgba(0, 82, 165, 0.88) 0%, rgba(15, 23, 42, 0.82) 45%, rgba(6, 78, 59, 0.92) 100%);
    }}
    .spine {{
      position: absolute; left: 18px; top: 50%;
      writing-mode: vertical-rl; transform: translateY(-50%) rotate(180deg);
      font-family: 'Chakra Petch', sans-serif; font-size: 92px; font-weight: 800; letter-spacing: 5px;
      color: #ffffff; white-space: nowrap; z-index: 3;
      text-shadow: 0 8px 28px rgba(0, 0, 0, 0.7); pointer-events: none;
    }}
    .layout {{
      position: relative; z-index: 2; width: 100%; height: 100%;
      padding: 52px 44px 40px 136px;
      display: flex; flex-direction: column; justify-content: space-between; gap: 22px;
    }}
    .hdr {{ text-align: right; }}
    .sub {{ display: inline-block; background: #c8102e; color: #ffffff; padding: 8px 24px; border-radius: 10px; font-size: 22px; font-weight: 900; }}
    h1 {{ margin-top: 16px; font-size: 46px; font-weight: 900; line-height: 1.28; text-shadow: 0 4px 18px rgba(0,0,0,0.6); }}
    .list {{ display: flex; flex-direction: column; gap: 14px; flex: 1; justify-content: center; }}
    .q-row {{
      display: flex; align-items: center; gap: 18px;
      background: rgba(8, 22, 34, 0.68); backdrop-filter: blur(8px);
      border: 1px solid rgba(255, 255, 255, 0.16); border-radius: 14px; padding: 20px 24px;
    }}
    .q-idx {{
      font-family: 'Chakra Petch', sans-serif; width: 48px; height: 48px; border-radius: 10px;
      background: #10b981; color: #04101d; font-size: 26px; font-weight: 900;
      display: flex; align-items: center; justify-content: center; flex-shrink: 0;
    }}
    .q-txt {{ font-size: 27px; font-weight: 800; }}
    .ribbon {{
      background: #c8102e; color: #ffffff; text-align: center;
      font-size: 25px; font-weight: 900; padding: 13px 24px; border-radius: 10px;
    }}
    .ftr {{
      background: rgba(6, 16, 26, 0.78); border-radius: 12px; padding: 14px 20px;
      text-align: center; font-size: 20px; font-weight: 900; color: #34d399;
    }}
  </style>
</head>
<body>
  <div class="poster">
    <div class="wash"></div>
    <div class="spine">MODARAJ 360</div>
    <div class="layout">
      <div class="hdr">
        <div class="sub">🔥 {html.escape(subtitle)}</div>
        <h1>{html.escape(title)}</h1>
      </div>
      <div class="list">{items_html}</div>
      <div class="ribbon">شاركنا رأيك في التعليقات  •  DEBATE</div>
      <div class="ftr">⚽ مدرج 360 — تابع الصفحة يومياً لآخر الأرقام والترتيب 🔔</div>
    </div>
  </div>
</body>
</html>"""


def build_goal_alert_poster_html(
    match: Mapping[str, Any],
    goal_event: Mapping[str, Any],
) -> str:
    """Build a 1200x1200 60:30:10 instant GOAL! alert poster for marquee live matches."""
    home = html.escape(str(match.get("home_team") or ""))
    away = html.escape(str(match.get("away_team") or ""))
    comp = html.escape(str(match.get("competition") or "مباراة كبرى"))
    home_logo = html.escape(str(match.get("home_logo") or FALLBACK_LOGO_URL), quote=True)
    away_logo = html.escape(str(match.get("away_logo") or FALLBACK_LOGO_URL), quote=True)
    h_score = int(match.get("home_score") or 0)
    a_score = int(match.get("away_score") or 0)
    scorer = html.escape(str(goal_event.get("player_name") or "هدف حاسم"))
    minute = html.escape(str(goal_event.get("minute") or ""))
    assist = str(goal_event.get("assist_player") or "").strip()
    assist_html = (
        f'<div class="assist">🎯 تمريرة حاسمة: {html.escape(assist)}</div>'
        if assist
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8" />
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{ width: 1200px; height: 1200px; overflow: hidden; background: #070812; font-family: 'Cairo', system-ui, sans-serif; color: #f8fafc; }}
    .poster {{
      width: 1200px; height: 1200px; padding: 54px;
      display: flex; flex-direction: column; justify-content: space-between;
      background:
        radial-gradient(circle at 50% 25%, rgba(124, 58, 237, 0.28) 0%, transparent 55%),
        radial-gradient(circle at 15% 85%, rgba(245, 183, 0, 0.20) 0%, transparent 45%),
        #070812;
    }}
    .top-pill {{
      display: inline-flex; align-items: center; gap: 12px; align-self: center;
      background: rgba(225, 29, 72, 0.16); border: 2px solid #E11D48;
      color: #FDA4AF; padding: 12px 34px; border-radius: 999px;
      font-size: 32px; font-weight: 900;
    }}
    .card {{
      background: #121528; border: 2px solid rgba(245, 183, 0, 0.28);
      border-radius: 24px; padding: 44px; text-align: center;
      box-shadow: 0 28px 70px rgba(0, 0, 0, 0.65);
    }}
    .comp {{ font-size: 24px; font-weight: 800; color: #F5B700; margin-bottom: 24px; }}
    .teams-row {{ display: flex; align-items: center; justify-content: space-between; gap: 24px; }}
    .team {{ flex: 1; display: flex; flex-direction: column; align-items: center; gap: 14px; }}
    .team img {{ width: 148px; height: 148px; object-fit: contain; }}
    .team-name {{ font-size: 32px; font-weight: 900; }}
    .score-box {{
      display: flex; align-items: center; gap: 18px; direction: rtl;
      background: #1A1F38; border: 2px solid #F5B700; border-radius: 20px;
      padding: 18px 34px; font-size: 72px; font-weight: 900; color: #ffffff;
    }}
    .dash {{ color: #F5B700; }}
    .goal-banner {{
      margin-top: 32px; background: rgba(245, 183, 0, 0.10);
      border: 1px solid rgba(245, 183, 0, 0.45); border-radius: 18px; padding: 24px;
    }}
    .scorer {{ font-size: 46px; font-weight: 900; color: #ffffff; }}
    .minute {{ color: #F5B700; margin-inline-start: 10px; }}
    .assist {{ margin-top: 8px; font-size: 24px; font-weight: 700; color: #cbd5e1; }}
    .footer {{
      text-align: center; background: #121528; border: 1px solid rgba(245, 183, 0, 0.4);
      border-radius: 14px; padding: 18px; font-size: 24px; font-weight: 900; color: #F5B700;
    }}
  </style>
</head>
<body>
  <div class="poster">
    <div class="top-pill">⚽ جوووول! هدف لحظي مباشر</div>
    <div class="card">
      <div class="comp">🏆 {comp}</div>
      <div class="teams-row">
        <div class="team"><img src="{home_logo}" alt="{home}" /><div class="team-name">{home}</div></div>
        <div class="score-box" dir="rtl"><bdi>{h_score}</bdi><span class="dash">-</span><bdi>{a_score}</bdi></div>
        <div class="team"><img src="{away_logo}" alt="{away}" /><div class="team-name">{away}</div></div>
      </div>
      <div class="goal-banner">
        <div class="scorer">⚽ {scorer} <span class="minute" dir="ltr">({minute}')</span></div>
        {assist_html}
      </div>
    </div>
    <div class="footer">🔥 مدرج 360 — توقّعك للنتيجة النهائية في التعليقات 👇</div>
  </div>
</body>
</html>"""


_NEWS_CATEGORY_LABELS_AR: dict[str, tuple[str, str]] = {
    "injury": ("🚨 إصابة وتحديث طبي", "#E11D48"),
    "lineup": ("👕 التشكيل الرسمي والقائمة", "#0EA5E9"),
    "press_conference": ("🎙️ مؤتمر صحفي وتصريحات", "#7C3AED"),
    "transfer": ("🔁 أخبار الانتقالات", "#10B981"),
    "match_preview": ("⚽ تغطية ما قبل القمة", "#F5B700"),
    "general": ("📰 خبر عاجل — مدرج 360", "#F5B700"),
}


def build_breaking_news_poster_html(
    *,
    title: str,
    category: str = "general",
    source_name: str = "مدرج 360",
    entities: Sequence[str] = (),
    date_label: str = "",
) -> str:
    """Build a 1080x1350 (4:5) Stadium Editorial Breaking News poster for Facebook."""
    badge_text, accent = _NEWS_CATEGORY_LABELS_AR.get(category, _NEWS_CATEGORY_LABELS_AR["general"])
    title_esc = _esc(title)
    source_esc = _esc(source_name)
    date_esc = _esc(date_label or "تغطية اليوم")
    chips = "".join(
        f'<span style="background:rgba(245,183,0,0.16);border:1px solid rgba(245,183,0,0.45);'
        f'color:#F5B700;padding:8px 18px;border-radius:999px;font-size:22px;font-weight:800;">{_esc(e)}</span>'
        for e in list(entities)[:4] if str(e).strip()
    )
    backdrop = _stadium_backdrop_css()
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8" />
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      width: 1080px; height: 1350px; overflow: hidden;
      font-family: 'Cairo', 'Segoe UI', Tahoma, sans-serif;
      color: #F8FAFC;
      {backdrop}
    }}
    .poster {{
      width: 100%; height: 100%; padding: 56px;
      display: flex; flex-direction: column; justify-content: space-between;
    }}
    .top-bar {{ display: flex; justify-content: space-between; align-items: center; }}
    .brand {{ font-size: 32px; font-weight: 900; color: #F5B700; }}
    .badge {{
      background: {accent}; color: #FFFFFF; padding: 12px 26px;
      border-radius: 999px; font-size: 26px; font-weight: 900;
    }}
    .hero-card {{
      background: rgba(18, 21, 40, 0.94);
      border: 2px solid {accent};
      border-radius: 28px;
      padding: 54px 48px;
      box-shadow: 0 28px 70px rgba(0,0,0,0.65);
    }}
    .headline {{
      font-size: 52px; font-weight: 900; line-height: 1.4; color: #FFFFFF;
      margin-bottom: 36px;
    }}
    .chips {{ display: flex; flex-wrap: wrap; gap: 14px; margin-bottom: 30px; }}
    .meta {{
      border-top: 1px solid rgba(148,163,184,0.22);
      padding-top: 22px; display: flex; justify-content: space-between;
      font-size: 24px; color: #CBD5E1; font-weight: 700;
    }}
    .footer {{
      text-align: center; background: #121528;
      border: 1px solid rgba(245, 183, 0, 0.45);
      border-radius: 16px; padding: 20px; font-size: 26px; font-weight: 900; color: #F5B700;
    }}
  </style>
</head>
<body>
  <div class="poster">
    <div class="top-bar">
      <div class="brand">⚽ مدرج 360</div>
      <div class="badge">{_esc(badge_text)}</div>
    </div>
    <div class="hero-card">
      <div class="headline">{title_esc}</div>
      <div class="chips">{chips}</div>
      <div class="meta">
        <span>📰 المصدر: {source_esc}</span>
        <span>📅 {date_esc}</span>
      </div>
    </div>
    <div class="footer">📌 التفاصيل الكاملة في أول تعليق — شاركنا رأيك 👇</div>
  </div>
</body>
</html>"""


def build_standings_poster_html(
    *,
    league_ar: str,
    rows: Sequence[Mapping[str, Any]],
    date_label: str = "",
    max_rows: int = 10,
) -> str:
    """Build a 1080x1350 (4:5) Stadium Editorial League Standings Table poster for Facebook."""
    league_esc = _esc(league_ar)
    date_esc = _esc(date_label or "تحديث مباشر")
    backdrop = _stadium_backdrop_css()

    tr_html: list[str] = []
    for idx, row in enumerate(list(rows)[:max_rows], start=1):
        pos = int(row.get("position") or idx)
        team = _esc(row.get("team_name_ar") or row.get("team_name") or "")
        played = int(row.get("played") or 0)
        won = int(row.get("won") or 0)
        drawn = int(row.get("drawn") or 0)
        lost = int(row.get("lost") or 0)
        gf = int(row.get("goals_for") or 0)
        ga = int(row.get("goals_against") or 0)
        gd = gf - ga
        gd_str = f"+{gd}" if gd > 0 else str(gd)
        pts = int(row.get("points") or 0)
        pos_bg = "#F5B700" if pos == 1 else ("#10B981" if pos <= 4 else "#334155")
        pos_fg = "#070812" if pos <= 4 else "#F8FAFC"
        tr_html.append(
            f'<tr style="border-bottom:1px solid rgba(148,163,184,0.16);">'
            f'<td style="padding:14px 10px;"><span style="display:inline-block;width:36px;height:36px;line-height:36px;text-align:center;border-radius:10px;background:{pos_bg};color:{pos_fg};font-weight:900;font-size:20px;">{pos}</span></td>'
            f'<td style="padding:14px 10px;font-weight:900;font-size:24px;color:#FFFFFF;">{team}</td>'
            f'<td style="padding:14px 8px;text-align:center;font-size:22px;color:#CBD5E1;">{played}</td>'
            f'<td style="padding:14px 8px;text-align:center;font-size:22px;color:#CBD5E1;">{won}</td>'
            f'<td style="padding:14px 8px;text-align:center;font-size:22px;color:#CBD5E1;">{drawn}</td>'
            f'<td style="padding:14px 8px;text-align:center;font-size:22px;color:#CBD5E1;">{lost}</td>'
            f'<td style="padding:14px 8px;text-align:center;font-size:22px;color:#94A3B8;" dir="ltr">{gd_str}</td>'
            f'<td style="padding:14px 12px;text-align:center;font-size:26px;font-weight:900;color:#F5B700;">{pts}</td>'
            f"</tr>"
        )

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8" />
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      width: 1080px; height: 1350px; overflow: hidden;
      font-family: 'Cairo', 'Segoe UI', Tahoma, sans-serif;
      color: #F8FAFC;
      {backdrop}
    }}
    .poster {{
      width: 100%; height: 100%; padding: 48px;
      display: flex; flex-direction: column; justify-content: space-between;
    }}
    .header {{ display: flex; justify-content: space-between; align-items: center; }}
    .title-box h1 {{ font-size: 42px; font-weight: 900; color: #F5B700; }}
    .title-box p {{ font-size: 22px; color: #CBD5E1; margin-top: 4px; }}
    .brand-pill {{
      background: #E11D48; color: #FFFFFF; padding: 10px 24px;
      border-radius: 999px; font-size: 24px; font-weight: 900;
    }}
    .table-card {{
      background: rgba(18, 21, 40, 0.94);
      border: 2px solid rgba(245, 183, 0, 0.4);
      border-radius: 24px;
      padding: 20px 24px;
      box-shadow: 0 24px 60px rgba(0,0,0,0.65);
    }}
    table {{ width: 100%; border-collapse: collapse; }}
    th {{
      color: #F5B700; font-size: 20px; font-weight: 900;
      padding: 12px 8px; text-align: center;
      border-bottom: 2px solid rgba(245, 183, 0, 0.35);
    }}
    th.team-col {{ text-align: right; }}
    .footer {{
      text-align: center; background: #121528;
      border: 1px solid rgba(245, 183, 0, 0.45);
      border-radius: 16px; padding: 18px; font-size: 24px; font-weight: 900; color: #F5B700;
    }}
  </style>
</head>
<body>
  <div class="poster">
    <div class="header">
      <div class="title-box">
        <h1>🏆 جدول ترتيب {league_esc}</h1>
        <p>الترتيب المحدث للأندية • {date_esc}</p>
      </div>
      <div class="brand-pill">مدرج 360</div>
    </div>
    <div class="table-card">
      <table>
        <thead>
          <tr>
            <th>#</th><th class="team-col">الفريق</th><th>لعب</th><th>ف</th><th>ت</th><th>خ</th><th>+/-</th><th>نقاط</th>
          </tr>
        </thead>
        <tbody>{"".join(tr_html)}</tbody>
      </table>
    </div>
    <div class="footer">📊 الجدول الكامل وتفاصيل المراكز في أول تعليق 👇 — #مدرج_360</div>
  </div>
</body>
</html>"""
