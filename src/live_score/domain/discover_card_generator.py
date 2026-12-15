# -*- coding: utf-8 -*-
"""1200x675 (16:9) Google Discover Match Hero Card Generator for Modaraj 360."""

from __future__ import annotations

import html
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Mapping

DEFAULT_TEAM_LOGO = "https://cdn-icons-png.flaticon.com/512/53/53283.png"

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


def build_discover_card_cdn_url(
    filename: str,
    *,
    repo: str = "mohany6/kora-live-stream-cinema",
    branch: str = "main",
) -> str:
    """Return stable jsDelivr CDN URL for a generated Discover hero card."""
    clean_name = Path(str(filename or "")).name
    return f"https://cdn.jsdelivr.net/gh/{repo}@{branch}/assets/discover/{clean_name}"


def build_discover_match_card_html(
    match: Mapping[str, Any],
    *,
    stage: str = "pre_match",
) -> str:
    """Build a 1200x675 (16:9) high-contrast Arabic RTL Discover hero card for a match."""
    home = html.escape(str(match.get("home_team") or match.get("home_name") or "المضيف"))
    away = html.escape(str(match.get("away_team") or match.get("away_name") or "الضيف"))
    comp = html.escape(str(match.get("competition") or match.get("league") or "كرة القدم"))
    channel = html.escape(str(match.get("channel") or "beIN SPORTS HD"))
    venue = html.escape(str(match.get("venue") or "ملعب اللقاء"))
    kickoff = html.escape(str(match.get("display_time") or match.get("kickoff_time") or "اليوم"))

    home_logo = html.escape(str(match.get("home_logo") or DEFAULT_TEAM_LOGO), quote=True)
    away_logo = html.escape(str(match.get("away_logo") or DEFAULT_TEAM_LOGO), quote=True)

    normalized_stage = (stage or "pre_match").strip().lower()
    if normalized_stage == "post_match":
        home_score = int(match.get("home_score") or 0)
        away_score = int(match.get("away_score") or 0)
        center_text = f"{home_score} - {away_score}"
        stage_badge = "النتيجة النهائية"
        badge_bg = "#10b981"
        badge_ink = "#070812"
    elif match.get("lineups_confirmed"):
        center_text = "VS"
        stage_badge = "التشكيل الرسمي"
        badge_bg = "#f5b700"
        badge_ink = "#070812"
    else:
        center_text = "VS"
        stage_badge = "مباشر اليوم"
        badge_bg = "#e11d48"
        badge_ink = "#ffffff"

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8"/>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1200px;
    height: 675px;
    overflow: hidden;
    background: #070812;
    font-family: 'Cairo', 'Segoe UI', Tahoma, sans-serif;
    color: #f8fafc;
  }}
  .card {{
    width: 1200px;
    height: 675px;
    padding: 36px 52px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    background:
      radial-gradient(circle at 20% 20%, rgba(16, 185, 129, 0.22) 0%, transparent 45%),
      radial-gradient(circle at 80% 18%, rgba(245, 183, 0, 0.20) 0%, transparent 45%),
      linear-gradient(155deg, #0b1020 0%, #121a31 55%, #070812 100%);
    border: 2px solid rgba(245, 183, 0, 0.25);
  }}
  .top-bar {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding-bottom: 18px;
    border-bottom: 1px solid rgba(148, 163, 184, 0.22);
  }}
  .brand {{
    display: flex;
    align-items: center;
    gap: 14px;
    font-size: 28px;
    font-weight: 900;
    color: #f5b700;
  }}
  .league {{
    font-size: 22px;
    font-weight: 800;
    color: #e2e8f0;
  }}
  .pill {{
    background: {badge_bg};
    color: {badge_ink};
    padding: 8px 20px;
    border-radius: 999px;
    font-size: 18px;
    font-weight: 900;
  }}
  .arena {{
    display: grid;
    grid-template-columns: 1fr auto 1fr;
    align-items: center;
    gap: 32px;
    padding: 18px 0;
  }}
  .team {{
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 16px;
    text-align: center;
  }}
  .team img {{
    width: 156px;
    height: 156px;
    object-fit: contain;
    filter: drop-shadow(0 12px 24px rgba(0,0,0,0.55));
  }}
  .team-name {{
    font-size: 36px;
    font-weight: 900;
    color: #ffffff;
    line-height: 1.2;
  }}
  .score-box {{
    background: rgba(15, 23, 42, 0.88);
    border: 2px solid rgba(245, 183, 0, 0.55);
    border-radius: 24px;
    padding: 20px 38px;
    font-size: 56px;
    font-weight: 900;
    color: #f5b700;
    min-width: 170px;
    text-align: center;
  }}
  .bottom-bar {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding-top: 16px;
    border-top: 1px solid rgba(148, 163, 184, 0.22);
    font-size: 19px;
    font-weight: 700;
    color: #cbd5e1;
  }}
</style>
</head>
<body>
  <div class="card">
    <div class="top-bar">
      <div class="brand">مدرج 360</div>
      <div class="league">{comp}</div>
      <div class="pill">{stage_badge}</div>
    </div>
    <div class="arena">
      <div class="team">
        <img src="{home_logo}" alt="{home}" width="156" height="156"/>
        <div class="team-name">{home}</div>
      </div>
      <div class="score-box" dir="ltr">{center_text}</div>
      <div class="team">
        <img src="{away_logo}" alt="{away}" width="156" height="156"/>
        <div class="team-name">{away}</div>
      </div>
    </div>
    <div class="bottom-bar">
      <span>📺 {channel}</span>
      <span>🏟️ {venue}</span>
      <span>🕒 {kickoff}</span>
    </div>
  </div>
</body>
</html>"""


def _find_browser() -> str:
    for cand in _BROWSER_CANDIDATES:
        if Path(cand).exists():
            return cand
        resolved = shutil.which(cand)
        if resolved:
            return resolved
    raise RuntimeError("No headless Chrome/Edge browser found to render Discover card.")


def render_discover_card_png(html_content: str, output_path: Path) -> Path:
    """Render a 1200x675 Discover hero card PNG using headless Chrome/Edge."""
    browser = _find_browser()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        html_file = Path(tmp) / "discover_card.html"
        html_file.write_text(html_content, encoding="utf-8")
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--hide-scrollbars",
            "--force-device-scale-factor=1",
            "--window-size=1200,675",
            f"--screenshot={output_path}",
            html_file.resolve().as_uri(),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if proc.returncode != 0 or not output_path.exists():
            raise RuntimeError(f"Failed rendering Discover card {output_path.name}: {proc.stderr}")
    return output_path
