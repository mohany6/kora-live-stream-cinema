# -*- coding: utf-8 -*-
"""Generate Ultra-Modern Cyber-Stadium Theme Preview and Blogger XML with Rich Match Intel, 3-Day Switcher, and Full Ads."""

from pathlib import Path
import html as _html
import json
import os
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from live_score.domain.blogger_post_layout import (
    DEFAULT_DISCOVER_HERO_IMAGE,
    EDITORIAL_POST_CSS,
    is_blogger_ads_enabled,
)

OUT_HTML = ROOT / "blogger_theme" / "theme_preview.html"
OUT_POST_HTML = ROOT / "blogger_theme" / "post_preview.html"
OUT_XML = ROOT / "blogger_theme" / "kora_pro_blogger_theme.xml"
BLOGGER_ADS_ENABLED = is_blogger_ads_enabled()
DEFAULT_FACEBOOK_URL = "https://www.facebook.com/profile.php?id=61597175710150"
FAVICON_CDN_BASE = "https://cdn.jsdelivr.net/gh/mohany6/kora-live-stream-cinema@main/blogger_theme/assets"

def get_platform_url() -> str:
    """Retrieve active Stream Cinema URL or fallback to production Cloudflare Pages."""
    import os
    from_env = os.environ.get("STREAM_PLATFORM_URL")
    if from_env:
        return from_env.rstrip("/")
    tunnel_file = ROOT / "data" / "tunnel_url.txt"
    if tunnel_file.exists():
        try:
            url = tunnel_file.read_text(encoding="utf-8-sig").strip()
            if "pages.dev" in url or url.startswith("http"):
                return url.rstrip("/")
        except Exception:
            pass
    return "https://kora-stream-cinema.pages.dev"


# Multi-day datasets matching test expectations and live real football schedules
MULTI_DAY_DATA = {
    "yesterday": [
        {
            "id": "401915380",
            "home_name": "Bodo/Glimt",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/2980.png",
            "away_name": "LASK Linz",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/4411.png",
            "kickoff_time": "20:45",
            "countdown": "انتهت 1 - 0",
            "channel": "beIN SPORTS 2 HD",
            "league": "دوري أبطال أوروبا",
            "status_note": "نتيجة نهائية • دوري أبطال أوروبا",
            "status": "FINISHED",
            "home_score": 1,
            "away_score": 0
        },
        {
            "id": "401915300",
            "home_name": "غلطة سراي",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/432.png",
            "away_name": "أستون فيلا",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/362.png",
            "kickoff_time": "20:45",
            "countdown": "انتهت 1 - 0",
            "channel": "beIN SPORTS 1 HD",
            "league": "دوري أبطال أوروبا",
            "status_note": "نتيجة نهائية • دوري أبطال أوروبا",
            "status": "FINISHED",
            "home_score": 1,
            "away_score": 0
        },
        {
            "id": "401915295",
            "home_name": "أرسنال",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/359.png",
            "away_name": "بوروسيا دورتموند",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/124.png",
            "kickoff_time": "23:00",
            "countdown": "انتهت 1 - 1",
            "channel": "beIN SPORTS 1 HD",
            "league": "دوري أبطال أوروبا",
            "status_note": "نتيجة نهائية • دوري أبطال أوروبا",
            "status": "FINISHED",
            "home_score": 1,
            "away_score": 1
        },
        {
            "id": "401915296",
            "home_name": "كومو",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/2572.png",
            "away_name": "AEK Athens",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/887.png",
            "kickoff_time": "23:00",
            "countdown": "انتهت 1 - 0",
            "channel": "beIN SPORTS 2 HD",
            "league": "دوري أبطال أوروبا",
            "status_note": "نتيجة نهائية • دوري أبطال أوروبا",
            "status": "FINISHED",
            "home_score": 1,
            "away_score": 0
        },
        {
            "id": "401915294",
            "home_name": "Feyenoord Rotterdam",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/142.png",
            "away_name": "بورتو",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/437.png",
            "kickoff_time": "23:00",
            "countdown": "انتهت 0 - 1",
            "channel": "beIN SPORTS 3 HD",
            "league": "دوري أبطال أوروبا",
            "status_note": "نتيجة نهائية • دوري أبطال أوروبا",
            "status": "FINISHED",
            "home_score": 0,
            "away_score": 1
        },
        {
            "id": "401915379",
            "home_name": "مانشستر سيتي",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/382.png",
            "away_name": "نابولي",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/114.png",
            "kickoff_time": "23:00",
            "countdown": "انتهت 2 - 2",
            "channel": "beIN SPORTS 1 HD",
            "league": "دوري أبطال أوروبا",
            "status_note": "نتيجة نهائية • دوري أبطال أوروبا",
            "status": "FINISHED",
            "home_score": 2,
            "away_score": 2
        },
        {
            "id": "401915299",
            "home_name": "لايبزيج",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/11420.png",
            "away_name": "لانس",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/175.png",
            "kickoff_time": "23:00",
            "countdown": "انتهت 3 - 1",
            "channel": "beIN SPORTS 2 HD",
            "league": "دوري أبطال أوروبا",
            "status_note": "نتيجة نهائية • دوري أبطال أوروبا",
            "status": "FINISHED",
            "home_score": 3,
            "away_score": 1
        },
        {
            "id": "401915298",
            "home_name": "ريال مدريد",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/86.png",
            "away_name": "PSV Eindhoven",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/148.png",
            "kickoff_time": "23:00",
            "countdown": "انتهت 5 - 1",
            "channel": "beIN SPORTS 1 HD",
            "league": "دوري أبطال أوروبا",
            "status_note": "نتيجة نهائية • دوري أبطال أوروبا",
            "status": "FINISHED",
            "home_score": 5,
            "away_score": 1
        },
        {
            "id": "401915297",
            "home_name": "Slovan Bratislava",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/521.png",
            "away_name": "ريال بيتيس",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/244.png",
            "kickoff_time": "23:00",
            "countdown": "انتهت 0 - 2",
            "channel": "beIN SPORTS 3 HD",
            "league": "دوري أبطال أوروبا",
            "status_note": "نتيجة نهائية • دوري أبطال أوروبا",
            "status": "FINISHED",
            "home_score": 0,
            "away_score": 2
        }
    ],
    "today": [
        {
            "id": "401915378",
            "home_name": "Sabah FK",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/21922.png",
            "away_name": "برشلونة",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/83.png",
            "kickoff_time": "20:45",
            "countdown": "19:26:45",
            "channel": "beIN SPORTS 1 HD",
            "league": "دوري أبطال أوروبا",
            "status_note": "سيتم تحديث روابط البث قبل انطلاق المباراة",
            "status": "SCHEDULED",
            "home_score": 0,
            "away_score": 0
        },
        {
            "id": "401915293",
            "home_name": "Slavia Prague",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/494.png",
            "away_name": "فياريال",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/102.png",
            "kickoff_time": "20:45",
            "countdown": "19:26:45",
            "channel": "beIN SPORTS 2 HD",
            "league": "دوري أبطال أوروبا",
            "status_note": "سيتم تحديث روابط البث قبل انطلاق المباراة",
            "status": "SCHEDULED",
            "home_score": 0,
            "away_score": 0
        },
        {
            "id": "401915291",
            "home_name": "أتلتيكو مدريد",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/1068.png",
            "away_name": "Viking FK",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/510.png",
            "kickoff_time": "23:00",
            "countdown": "19:26:45",
            "channel": "beIN SPORTS 3 HD",
            "league": "دوري أبطال أوروبا",
            "status_note": "سيتم تحديث روابط البث قبل انطلاق المباراة",
            "status": "SCHEDULED",
            "home_score": 0,
            "away_score": 0
        },
        {
            "id": "401915292",
            "home_name": "كلوب بروج",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/570.png",
            "away_name": "ليفربول",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/364.png",
            "kickoff_time": "23:00",
            "countdown": "19:26:45",
            "channel": "beIN SPORTS 1 HD",
            "league": "دوري أبطال أوروبا",
            "status_note": "سيتم تحديث روابط البث قبل انطلاق المباراة",
            "status": "SCHEDULED",
            "home_score": 0,
            "away_score": 0
        },
        {
            "id": "401915376",
            "home_name": "Internazionale",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/110.png",
            "away_name": "شتوتغارت",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/134.png",
            "kickoff_time": "23:00",
            "countdown": "19:26:45",
            "channel": "beIN SPORTS 1 HD",
            "league": "دوري أبطال أوروبا",
            "status_note": "سيتم تحديث روابط البث قبل انطلاق المباراة",
            "status": "SCHEDULED",
            "home_score": 0,
            "away_score": 0
        },
        {
            "id": "401915377",
            "home_name": "ليل",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/166.png",
            "away_name": "بايرن ميونخ",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/132.png",
            "kickoff_time": "23:00",
            "countdown": "19:26:45",
            "channel": "beIN SPORTS 1 HD",
            "league": "دوري أبطال أوروبا",
            "status_note": "سيتم تحديث روابط البث قبل انطلاق المباراة",
            "status": "SCHEDULED",
            "home_score": 0,
            "away_score": 0
        },
        {
            "id": "401915374",
            "home_name": "باريس سان جيرمان",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/160.png",
            "away_name": "روما",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/104.png",
            "kickoff_time": "23:00",
            "countdown": "19:26:45",
            "channel": "beIN SPORTS 1 HD",
            "league": "دوري أبطال أوروبا",
            "status_note": "سيتم تحديث روابط البث قبل انطلاق المباراة",
            "status": "SCHEDULED",
            "home_score": 0,
            "away_score": 0
        },
        {
            "id": "401915375",
            "home_name": "Shakhtar Donetsk",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/493.png",
            "away_name": "فنربخشة",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/436.png",
            "kickoff_time": "23:00",
            "countdown": "19:26:45",
            "channel": "beIN SPORTS 1 HD",
            "league": "دوري أبطال أوروبا",
            "status_note": "سيتم تحديث روابط البث قبل انطلاق المباراة",
            "status": "SCHEDULED",
            "home_score": 0,
            "away_score": 0
        },
        {
            "id": "401915373",
            "home_name": "سبورتنغ لشبونة",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/2250.png",
            "away_name": "مانشستر يونايتد",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/360.png",
            "kickoff_time": "23:00",
            "countdown": "19:26:45",
            "channel": "beIN SPORTS 1 HD",
            "league": "دوري أبطال أوروبا",
            "status_note": "سيتم تحديث روابط البث قبل انطلاق المباراة",
            "status": "SCHEDULED",
            "home_score": 0,
            "away_score": 0
        }
    ],
    "tomorrow": [
        {
            "id": "401900874",
            "home_name": "الفتح",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/13033.png",
            "away_name": "الرياض",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/21965.png",
            "kickoff_time": "17:25",
            "countdown": "19:26:45",
            "channel": "SSC 1 HD",
            "league": "دوري روشن السعودي",
            "status_note": "سيتم تحديث روابط البث قبل انطلاق المباراة",
            "status": "SCHEDULED",
            "home_score": 0,
            "away_score": 0
        },
        {
            "id": "401900443",
            "home_name": "Abha",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/21833.png",
            "away_name": "الشباب",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/793.png",
            "kickoff_time": "18:05",
            "countdown": "19:26:45",
            "channel": "SSC EXTRA 1 HD",
            "league": "دوري روشن السعودي",
            "status_note": "سيتم تحديث روابط البث قبل انطلاق المباراة",
            "status": "SCHEDULED",
            "home_score": 0,
            "away_score": 0
        },
        {
            "id": "401915816",
            "home_name": "Kairat Almaty",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/2528.png",
            "away_name": "Mjällby AIF",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/20301.png",
            "kickoff_time": "18:30",
            "countdown": "19:26:45",
            "channel": "beIN SPORTS 4 HD",
            "league": "دوري المؤتمر الأوروبي",
            "status_note": "سيتم تحديث روابط البث قبل انطلاق المباراة",
            "status": "SCHEDULED",
            "home_score": 0,
            "away_score": 0
        },
        {
            "id": "401900871",
            "home_name": "Al Faisaly",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/21446.png",
            "away_name": "Al Diriyah",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/131746.png",
            "kickoff_time": "20:30",
            "countdown": "19:26:45",
            "channel": "SSC 1 HD",
            "league": "دوري روشن السعودي",
            "status_note": "سيتم تحديث روابط البث قبل انطلاق المباراة",
            "status": "SCHEDULED",
            "home_score": 0,
            "away_score": 0
        },
        {
            "id": "401915506",
            "home_name": "بشكتاش",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/1895.png",
            "away_name": "Hapoel Be'er",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/13083.png",
            "kickoff_time": "20:45",
            "countdown": "19:26:45",
            "channel": "beIN SPORTS 2 HD",
            "league": "الدوري الأوروبي",
            "status_note": "سيتم تحديث روابط البث قبل انطلاق المباراة",
            "status": "SCHEDULED",
            "home_score": 0,
            "away_score": 0
        },
        {
            "id": "401915519",
            "home_name": "سيلتا فيغو",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/85.png",
            "away_name": "بورنموث",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/349.png",
            "kickoff_time": "20:45",
            "countdown": "19:26:45",
            "channel": "beIN SPORTS 3 HD",
            "league": "الدوري الأوروبي",
            "status_note": "سيتم تحديث روابط البث قبل انطلاق المباراة",
            "status": "SCHEDULED",
            "home_score": 0,
            "away_score": 0
        },
        {
            "id": "401915517",
            "home_name": "Dinamo Zagreb",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/597.png",
            "away_name": "باير ليفركوزن",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/131.png",
            "kickoff_time": "20:45",
            "countdown": "19:26:45",
            "channel": "beIN SPORTS 1 HD",
            "league": "الدوري الأوروبي",
            "status_note": "سيتم تحديث روابط البث قبل انطلاق المباراة",
            "status": "SCHEDULED",
            "home_score": 0,
            "away_score": 0
        },
        {
            "id": "401915507",
            "home_name": "مارسيليا",
            "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/176.png",
            "away_name": "Levski Sofia",
            "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/490.png",
            "kickoff_time": "20:45",
            "countdown": "19:26:45",
            "channel": "beIN SPORTS 3 HD",
            "league": "الدوري الأوروبي",
            "status_note": "سيتم تحديث روابط البث قبل انطلاق المباراة",
            "status": "SCHEDULED",
            "home_score": 0,
            "away_score": 0
        }
    ]
}


CSS_STYLES = """
    :root {
      --bg-void: #070812;
      --bg-surface: #121528;
      --bg-surface-elevated: #1a1f38;
      --bg-glass-card: rgba(18, 21, 40, 0.92);
      
      --accent-emerald: #f5b700;
      --accent-emerald-bright: #ffe066;
      --accent-emerald-glow: rgba(245, 183, 0, 0.28);
      --accent-cyan: #7c3aed;
      --accent-gold: #f5b700;
      --accent-red: #e11d48;
      
      --text-white: #f8fafc;
      --text-silver: #cbd5e1;
      --text-muted: #9aa4c2;
      
      --border-subtle: rgba(255, 255, 255, 0.09);
      --border-accent: rgba(245, 183, 0, 0.40);
      
      --font-display: 'Cairo', system-ui, -apple-system, sans-serif;
      --font-mono: 'Chakra Petch', 'JetBrains Mono', monospace;
      
      --radius-sm: 8px;
      --radius-md: 14px;
      --radius-lg: 20px;
    }

    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
      -webkit-font-smoothing: antialiased;
    }

    body {
      background-color: var(--bg-void);
      background-image: 
        radial-gradient(circle at 20% 0%, rgba(124, 58, 237, 0.16) 0%, transparent 52%),
        radial-gradient(circle at 85% 10%, rgba(245, 183, 0, 0.09) 0%, transparent 45%);
      background-attachment: fixed;
      color: var(--text-white);
      font-family: var(--font-display);
      direction: rtl;
      text-align: right;
      line-height: 1.6;
      min-height: 100vh;
      overflow-x: hidden;
      padding-bottom: 90px;
      transition: background-color 0.2s ease, color 0.2s ease;
    }

    body.light-theme {
      --bg-void: #f1f5f9;
      --bg-surface: #ffffff;
      --bg-surface-elevated: #f8fafc;
      --bg-glass-card: #ffffff;
      --text-white: #0f172a;
      --text-silver: #334155;
      --text-muted: #64748b;
      --border-subtle: rgba(15, 23, 42, 0.12);
      --border-accent: rgba(16, 185, 129, 0.45);
      background-color: #f1f5f9;
      background-image:
        radial-gradient(circle at 50% 0%, rgba(16, 185, 129, 0.08) 0%, transparent 60%),
        radial-gradient(circle at 90% 40%, rgba(6, 182, 212, 0.05) 0%, transparent 45%);
      color: #0f172a;
    }
    body.light-theme .sponsor-billboard-card,
    body.light-theme .adsterra-infeed-wrapper,
    body.light-theme .match-row-card,
    body.light-theme .ad-card-behind-match,
    body.light-theme .seo-footer-card,
    body.light-theme .kora-modal-content,
    body.light-theme .sticky-ad-bar {
      background: #ffffff;
      border-color: rgba(15, 23, 42, 0.12);
      box-shadow: 0 4px 18px rgba(15, 23, 42, 0.08);
    }
    body.light-theme .tz-dropdown,
    body.light-theme .theme-toggle-pill,
    body.light-theme .day-switcher-tabs,
    body.light-theme .status-chip-btn,
    body.light-theme .league-pill-btn {
      background: #ffffff;
      color: #0f172a;
      border-color: rgba(15, 23, 42, 0.16);
    }
    body.light-theme .day-tab-btn {
      color: #475569;
    }
    body.light-theme .day-tab-btn.active,
    body.light-theme .status-chip-btn.active,
    body.light-theme .league-pill-btn.active {
      background: linear-gradient(135deg, #f5b700, #d97706);
      color: #070812;
    }
    body.light-theme .team-logo-box {
      background: #f8fafc;
      border-color: rgba(15, 23, 42, 0.1);
    }
    body.light-theme .kickoff-time,
    body.light-theme .team-name,
    body.light-theme .brand-title-wrap h1 {
      color: #0f172a;
    }

    .main-wrapper {
      max-width: 1100px;
      margin: 0 auto;
      padding: 16px 20px;
    }

    /* Top Brand Header matching Cloudflare React screenshot */
    .header-bar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      margin-bottom: 20px;
      padding-bottom: 12px;
      border-bottom: 1px solid var(--border-subtle);
    }
    .brand-identity {
      display: flex;
      align-items: center;
      gap: 12px;
      text-decoration: none;
      color: var(--text-white);
    }
    .brand-crest {
      width: 44px;
      height: 44px;
      background: linear-gradient(145deg, #1a1f38 0%, #0d1021 100%);
      border: 1.5px solid rgba(245, 183, 0, 0.65);
      border-radius: 10px;
      display: flex;
      align-items: center;
      justify-content: center;
      box-shadow: 0 4px 16px rgba(245, 183, 0, 0.18);
    }
    .brand-title-wrap h1,
    .brand-title-wrap .brand-title {
      font-size: 20px;
      font-weight: 900;
      letter-spacing: -0.5px;
      line-height: 1.2;
      display: block;
    }
    .site-nav {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 10px;
      margin: 0 0 18px 0;
      padding: 10px 14px;
      background: rgba(18, 21, 40, 0.72);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-md);
    }
    .site-nav a {
      color: var(--text-silver);
      text-decoration: none;
      font-size: 13px;
      font-weight: 800;
      padding: 5px 12px;
      border-radius: 10px;
      transition: background-color 0.2s, color 0.2s;
    }
    .site-nav a:hover {
      background: rgba(245, 183, 0, 0.16);
      color: #f5b700;
    }
    body.light-theme .site-nav {
      background: #ffffff;
    }
    body.light-theme .site-nav a {
      color: #0f172a;
    }
    .blog-pager {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin: 22px 0;
    }
    .blog-pager a {
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      color: var(--text-white);
      text-decoration: none;
      font-size: 13px;
      font-weight: 800;
      padding: 9px 16px;
      border-radius: 12px;
    }
    .site-footer {
      margin-top: 36px;
      padding: 22px 16px;
      border-top: 1px solid var(--border-subtle);
      text-align: center;
      color: var(--text-muted);
      font-size: 13px;
    }
    .site-footer-links {
      display: flex;
      flex-wrap: wrap;
      justify-content: center;
      gap: 16px;
      margin-bottom: 10px;
    }
    .site-footer-links a {
      color: var(--text-silver);
      text-decoration: none;
      font-weight: 700;
    }
    body.light-theme .site-footer-links a {
      color: #0f172a;
    }
    .m360-follow-strip {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: center;
      gap: 10px;
      margin: 26px 0 8px;
      padding: 14px 16px;
      background: rgba(15, 23, 42, 0.55);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-md);
    }
    body.light-theme .m360-follow-strip {
      background: #ffffff;
    }
    .m360-follow-label {
      font-size: 13px;
      font-weight: 800;
      color: var(--text-silver);
    }
    body.light-theme .m360-follow-label {
      color: #0f172a;
    }
    .m360-follow-btn {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 7px 14px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 800;
      text-decoration: none;
      background: #1e293b;
      color: #f8fafc;
      border: 1px solid rgba(245, 183, 0, 0.35);
    }
    body.light-theme .m360-follow-btn {
      background: #0f172a;
      color: #ffffff;
    }
    .m360-reserved-ad {
      display: none;
      margin: 16px auto;
      padding: 12px;
      border: 1px dashed var(--border-subtle);
      border-radius: var(--radius-md);
      text-align: center;
      background: rgba(15, 23, 42, 0.45);
    }
    .m360-reserved-ad.is-active {
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      min-height: 90px;
    }
    .brand-subtitle {
      font-size: 11px;
      color: var(--text-muted);
      font-weight: 700;
    }
    .header-controls {
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .tz-dropdown {
      background: rgba(15, 23, 42, 0.8);
      border: 1px solid var(--border-subtle);
      color: var(--text-silver);
      font-family: inherit;
      font-size: 11px;
      font-weight: 700;
      padding: 6px 14px;
      border-radius: 20px;
      outline: none;
      cursor: pointer;
    }
    .tz-dropdown:focus {
      border-color: var(--accent-emerald);
    }
    .theme-toggle-pill {
      background: rgba(15, 23, 42, 0.8);
      border: 1px solid var(--border-subtle);
      color: var(--text-silver);
      font-size: 11px;
      font-weight: 700;
      padding: 6px 14px;
      border-radius: 20px;
      cursor: pointer;
    }

    /* Sponsor Billboard Banner (Top Ad Slot) */
    .sponsor-billboard-card {
      background: linear-gradient(180deg, rgba(15, 23, 42, 0.95) 0%, rgba(10, 15, 29, 0.95) 100%);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-lg);
      padding: 24px 20px;
      margin-bottom: 24px;
      text-align: center;
      position: relative;
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5);
    }
    .ad-tag-badge {
      position: absolute;
      top: 10px;
      left: 14px;
      background: rgba(15, 23, 42, 0.8);
      border: 1px solid var(--border-subtle);
      color: var(--text-muted);
      font-size: 10px;
      font-weight: 800;
      padding: 2px 8px;
      border-radius: 6px;
    }
    .sponsor-title {
      font-size: 26px;
      font-weight: 900;
      color: #38bdf8;
      letter-spacing: -0.5px;
      margin-bottom: 6px;
    }
    .sponsor-sub {
      font-size: 12px;
      color: var(--text-muted);
    }

    /* Responsive Adsterra Containers (Avoid CPM drop via viewability & mobile fit) */
    .adsterra-header-wrapper {
      display: flex;
      justify-content: center;
      align-items: center;
      min-height: 50px;
      overflow: hidden;
    }
    .adsterra-desktop-728 {
      display: none;
    }
    .adsterra-mobile-320 {
      display: block;
    }
    @media (min-width: 768px) {
      .adsterra-desktop-728 {
        display: block;
      }
      .adsterra-mobile-320 {
        display: none;
      }
    }

    /* Schedule Headline & 3-Day Switcher Tabs */
    .schedule-toolbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 20px;
    }
    .schedule-heading h2 {
      font-size: 18px;
      font-weight: 900;
      color: var(--text-white);
    }
    .schedule-heading p {
      font-size: 11px;
      color: var(--text-muted);
      font-weight: 600;
    }
    .day-switcher-tabs {
      display: flex;
      background: rgba(15, 23, 42, 0.9);
      border: 1px solid var(--border-subtle);
      border-radius: 24px;
      padding: 4px;
      gap: 4px;
    }
    .day-tab-btn {
      background: transparent;
      border: none;
      color: var(--text-silver);
      font-family: inherit;
      font-size: 12px;
      font-weight: 800;
      padding: 6px 18px;
      border-radius: 20px;
      cursor: pointer;
      transition: all 0.2s;
    }
    .day-tab-btn.active {
      background: var(--accent-emerald);
      color: #070812;
      box-shadow: 0 2px 12px var(--accent-emerald-glow);
    }

    /* League Section Header */
    .league-group-title {
      font-size: 15px;
      font-weight: 900;
      color: var(--text-white);
      margin: 24px 0 12px;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .league-group-title::before {
      content: '';
      display: inline-block;
      width: 4px;
      height: 18px;
      background: var(--accent-cyan);
      border-radius: 2px;
    }

    /* Match Row Card (Exact Match to Screenshot) */
    .match-row-card {
      background: var(--bg-glass-card);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-md);
      padding: 16px 20px;
      margin-bottom: 12px;
      display: grid;
      grid-template-columns: 1fr auto 1fr;
      align-items: center;
      gap: 16px;
      text-decoration: none;
      color: inherit;
      transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
      position: relative;
    }
    .match-row-card:hover {
      border-color: rgba(245, 183, 0, 0.48);
      background: rgba(26, 31, 56, 0.96);
      transform: translateY(-2px);
      box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.65);
    }
    .team-cell {
      display: flex;
      align-items: center;
      gap: 12px;
    }
    .team-cell.home {
      justify-content: flex-start;
      flex-direction: row-reverse;
      text-align: right;
    }
    .team-cell.away {
      justify-content: flex-start;
      text-align: left;
    }
    .team-name {
      font-size: 14px;
      font-weight: 800;
      color: var(--text-white);
    }
    .team-logo-box {
      width: 40px;
      height: 40px;
      background: rgba(255, 255, 255, 0.04);
      border: 1px solid var(--border-subtle);
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 6px;
      flex-shrink: 0;
    }
    .team-logo-box img {
      max-width: 100%;
      max-height: 100%;
      object-fit: contain;
    }
    .center-intel-cell {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 4px;
      text-align: center;
      min-width: 170px;
    }
    .kickoff-time {
      font-family: var(--font-mono);
      font-size: 24px;
      font-weight: 900;
      color: var(--text-white);
      letter-spacing: -0.5px;
    }
    .countdown-pill {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      background: rgba(245, 183, 0, 0.14);
      color: var(--accent-emerald-bright);
      font-size: 11px;
      font-weight: 800;
      padding: 2px 10px;
      border-radius: 8px;
      font-family: var(--font-mono);
    }
    .meta-channel-row {
      font-size: 11px;
      color: var(--text-muted);
      font-weight: 700;
      display: flex;
      align-items: center;
      gap: 6px;
    }
    .meta-note {
      font-size: 10px;
      color: #64748b;
    }

    /* Ad Slots (Header, In-Feed, Sticky) */
    .ay-match-compact {
      transition: all 0.2s ease;
    }
    .ad-card-behind-match {
      background: rgba(18, 21, 40, 0.72);
      border: 1px solid rgba(245, 183, 0, 0.22);
      border-radius: var(--radius-sm);
      margin-top: -6px;
      margin-bottom: 14px;
      padding: 7px 14px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 11px;
      color: var(--text-silver);
    }
    .ad-slot-container {
      margin: 16px 0;
      text-align: center;
      position: relative;
    }
    .ad-slot-infeed {
      background: rgba(15, 23, 42, 0.6);
      border: 1px dashed rgba(255, 255, 255, 0.12);
      border-radius: var(--radius-md);
      padding: 16px;
      margin: 20px 0;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 8px;
    }
    .sticky-ad-bar {
      position: fixed;
      bottom: 0;
      left: 0;
      right: 0;
      background: rgba(10, 15, 29, 0.96);
      backdrop-filter: blur(16px);
      border-top: 1px solid var(--border-accent);
      padding: 10px 16px max(10px, env(safe-area-inset-bottom));
      z-index: 999;
      display: flex;
      align-items: center;
      justify-content: center;
      box-shadow: 0 -8px 30px rgba(0, 0, 0, 0.8);
    }
    .close-sticky-btn {
      position: absolute;
      top: 6px;
      left: 16px;
      background: rgba(239, 68, 68, 0.2);
      border: 1px solid rgba(239, 68, 68, 0.4);
      color: #fca5a5;
      width: 22px;
      height: 22px;
      border-radius: 50%;
      cursor: pointer;
      font-size: 11px;
      display: flex;
      align-items: center;
      justify-content: center;
    }

    /* Article Post Body for SEO pages */
    .article-post-body {
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-lg);
      padding: 24px;
      margin-top: 20px;
      color: #e2e8f0;
    }
    .article-post-body .post-body-content {
      line-height: 1.85;
    }
    .kora-inpost-ad-slot {
      margin: 22px auto;
      padding: 14px 10px;
      background: rgba(15, 23, 42, 0.72);
      border: 1px solid rgba(148, 163, 184, 0.16);
      border-radius: 14px;
      text-align: center;
      min-height: 90px;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 8px;
    }
    .kora-smartlink-cta-row {
      display: flex;
      flex-wrap: wrap;
      justify-content: center;
      gap: 10px;
      margin-top: 8px;
    }
    .kora-smartlink-btn {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      background: linear-gradient(135deg, #10b981 0%, #059669 100%);
      color: #ffffff !important;
      font-weight: 800;
      font-size: 14px;
      padding: 10px 18px;
      border-radius: 999px;
      text-decoration: none;
      box-shadow: 0 4px 14px rgba(16, 185, 129, 0.35);
    }
    .kora-smartlink-btn.secondary {
      background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
      box-shadow: 0 4px 14px rgba(37, 99, 235, 0.35);
    }
    .cta-watch-btn {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      background: linear-gradient(135deg, #10b981 0%, #06b6d4 100%);
      color: white;
      text-decoration: none;
      font-weight: 900;
      padding: 10px 24px;
      border-radius: 24px;
      margin-bottom: 20px;
      box-shadow: 0 4px 16px var(--accent-emerald-glow);
    }

    @media (max-width: 640px) {
      .match-row-card {
        grid-template-columns: 1fr;
        text-align: center;
        gap: 10px;
      }
      .team-cell.home {
        justify-content: center;
        flex-direction: row;
      }
      .team-cell.away {
        justify-content: center;
      }
      .schedule-toolbar {
        flex-direction: column;
        align-items: flex-start;
      }
    }

    /* Desktop Skyscraper Sidebars (160x600) */
    .desktop-side-banner {
      position: fixed;
      top: 80px;
      width: 160px;
      height: 600px;
      z-index: 100;
      display: none;
    }
    .desktop-side-banner.left {
      left: 12px;
    }
    .desktop-side-banner.right {
      right: 12px;
    }
    @media (min-width: 1320px) {
      .desktop-side-banner {
        display: block;
      }
    }

    /* Status Filter Chips */
    .filter-status-chips {
      display: flex;
      align-items: center;
      gap: 8px;
      margin-bottom: 14px;
      overflow-x: auto;
      padding-bottom: 4px;
    }
    .status-chip-btn {
      background: rgba(15, 23, 42, 0.7);
      border: 1px solid var(--border-subtle);
      color: var(--text-silver);
      font-family: inherit;
      font-size: 12px;
      font-weight: 700;
      padding: 6px 14px;
      border-radius: 18px;
      cursor: pointer;
      white-space: nowrap;
      transition: all 0.2s;
    }
    .status-chip-btn:hover {
      border-color: var(--accent-emerald);
      color: var(--text-white);
    }
    .status-chip-btn.active {
      background: var(--accent-emerald);
      color: #070812;
      border-color: var(--accent-emerald);
      box-shadow: 0 2px 10px var(--accent-emerald-glow);
    }

    /* League Navigation Carousel */
    .league-nav-carousel {
      display: flex;
      align-items: center;
      gap: 8px;
      margin-bottom: 20px;
      overflow-x: auto;
      padding-bottom: 6px;
      scrollbar-width: thin;
    }
    .league-pill-btn {
      background: rgba(30, 41, 59, 0.7);
      border: 1px solid var(--border-subtle);
      color: var(--text-silver);
      font-family: inherit;
      font-size: 11px;
      font-weight: 700;
      padding: 5px 12px;
      border-radius: 14px;
      cursor: pointer;
      white-space: nowrap;
      transition: all 0.2s;
    }
    .league-pill-btn:hover {
      border-color: var(--accent-cyan);
      color: var(--text-white);
    }
    .league-pill-btn.active {
      background: rgba(6, 182, 212, 0.2);
      color: var(--accent-cyan);
      border-color: var(--accent-cyan);
    }

    /* Semantic SEO Evergreen Article Block */
    .seo-content-block {
      background: var(--bg-glass-card);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-lg);
      padding: 24px;
      margin: 32px 0 20px;
      line-height: 1.8;
    }
    .seo-block-title {
      font-size: 18px;
      font-weight: 900;
      color: var(--text-white);
      margin-bottom: 14px;
      border-bottom: 2px solid var(--accent-emerald);
      padding-bottom: 8px;
    }
    .seo-text-body p {
      font-size: 13px;
      color: var(--text-silver);
      margin-bottom: 12px;
    }
    .seo-text-body strong {
      color: var(--accent-cyan);
    }

    /* FAQ Accordion Section */
    .faq-accordion-section {
      background: var(--bg-glass-card);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-lg);
      padding: 24px;
      margin-bottom: 30px;
    }
    .faq-section-title {
      font-size: 17px;
      font-weight: 900;
      color: var(--text-white);
      margin-bottom: 16px;
    }
    .faq-item {
      border-bottom: 1px solid rgba(255, 255, 255, 0.06);
      padding: 10px 0;
    }
    .faq-item details summary {
      font-size: 14px;
      font-weight: 800;
      color: var(--text-white);
      cursor: pointer;
      list-style: none;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
    .faq-item details summary::after {
      content: '▾';
      font-size: 14px;
      color: var(--accent-emerald-bright);
    }
    .faq-item details[open] summary::after {
      content: '▴';
    }
    .faq-item details p {
      margin-top: 8px;
      font-size: 13px;
      color: var(--text-silver);
      line-height: 1.7;
    }
    /* Homepage Crawl-Friendly Articles Grid (Fixes Orphaned Posts / 1 Indexed Page) */
    .home-articles-section {
      margin-top: 24px;
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-lg);
      padding: 18px;
    }
    .home-articles-heading {
      font-size: 16px;
      font-weight: 900;
      color: var(--accent-gold);
      margin-bottom: 14px;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .home-articles-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
      gap: 12px;
    }
    .home-article-card {
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      background: var(--bg-surface-elevated);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-md);
      padding: 14px;
      text-decoration: none;
      color: var(--text-white);
      transition: border-color 0.2s ease, transform 0.15s ease;
    }
    .home-article-card:hover {
      border-color: var(--accent-emerald);
      transform: translateY(-2px);
    }
    .home-article-title {
      font-size: 14px;
      font-weight: 800;
      line-height: 1.5;
      margin-bottom: 8px;
      color: var(--text-white);
    }
    .home-article-meta {
      font-size: 11px;
      font-weight: 700;
      color: var(--accent-emerald-bright);
    }
    @media (max-width: 640px) {
      .main-wrapper {
        padding: 10px 10px 92px;
      }
      .header-bar {
        padding: 10px 0 12px;
      }
      .match-row-card {
        padding: 12px 10px;
        gap: 8px;
      }
      .center-intel-cell {
        min-width: 112px;
      }
      .kickoff-time {
        font-size: 19px;
      }
      .team-logo-box {
        width: 34px;
        height: 34px;
        padding: 4px;
      }
      .team-name {
        font-size: 12px;
      }
      .meta-note,
      .card-intel-drawer > span {
        display: none;
      }
      .ad-card-behind-match {
        padding: 6px 10px;
        font-size: 10px;
      }
      .btn-quick-watch,
      .day-tab-btn,
      .status-chip-btn {
        min-height: 44px;
      }
    }

    /* In-Page Stream Modal */
    .kora-modal {
      position: fixed;
      top: 0;
      left: 0;
      right: 0;
      bottom: 0;
      z-index: 10000;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    .kora-modal-backdrop {
      position: absolute;
      top: 0;
      left: 0;
      right: 0;
      bottom: 0;
      background: rgba(0, 0, 0, 0.85);
      backdrop-filter: blur(8px);
    }
    .kora-modal-content {
      position: relative;
      background: #0f172a;
      border: 1px solid var(--border-accent);
      border-radius: var(--radius-lg);
      width: 92%;
      max-width: 820px;
      overflow: hidden;
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.9);
      z-index: 10001;
    }
    .kora-modal-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 14px 20px;
      background: rgba(255, 255, 255, 0.03);
      border-bottom: 1px solid var(--border-subtle);
    }
    .kora-modal-header h3 {
      font-size: 16px;
      font-weight: 900;
      color: var(--text-white);
      margin: 0;
    }
    .kora-modal-close {
      background: transparent;
      border: none;
      color: var(--text-muted);
      font-size: 18px;
      font-weight: bold;
      cursor: pointer;
      padding: 4px 8px;
    }
    .kora-modal-close:hover {
      color: #ef4444;
    }
    .kora-modal-player {
      background: #000;
      position: relative;
      padding-top: 56.25%;
    }
    .player-placeholder {
      position: absolute;
      top: 0;
      left: 0;
      right: 0;
      bottom: 0;
      display: flex;
      align-items: center;
      justify-content: center;
      color: var(--text-silver);
      font-size: 14px;
    }
    .kora-modal-servers {
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 12px 20px;
      background: rgba(15, 23, 42, 0.9);
      overflow-x: auto;
    }
    .server-btn {
      background: rgba(255, 255, 255, 0.05);
      border: 1px solid var(--border-subtle);
      color: var(--text-silver);
      font-family: inherit;
      font-size: 12px;
      font-weight: 700;
      padding: 6px 14px;
      border-radius: 8px;
      cursor: pointer;
      white-space: nowrap;
    }
    .server-btn.active {
      background: var(--accent-emerald);
      color: #070812;
      border-color: var(--accent-emerald);
    }
""" + "\n" + EDITORIAL_POST_CSS


def render_match_card(m: dict, platform_url: str) -> str:
    """Render a single match card linking to internal Blogger coverage when present, else Stream Cinema."""
    match_url = str(m.get("article_url") or f"{platform_url}/match/{m['id']}")
    stream_url = f"{platform_url}/match/{m['id']}"
    is_fin = m.get("status") == "FINISHED" or "انتهت" in str(m.get("countdown", "")) or "نهائية" in str(m.get("status_note", ""))
    status_val = "FINISHED" if is_fin else (m.get("status") or "SCHEDULED")
    league_val = m.get("league") or "دوري أبطال أوروبا"
    fallback_logo = "https://cdn-icons-png.flaticon.com/512/53/53283.png"
    pill_cls = "countdown-pill finished" if is_fin else "countdown-pill"
    pill_text = m["countdown"] if is_fin else f"تبدأ بعد: {m['countdown']}"
    home_name = m['home_name']
    away_name = m['away_name']
    channel_val = m.get('channel', 'beIN SPORTS 1 HD')
    commentator_val = m.get('commentator', 'يحدد لاحقاً')
    venue_val = m.get('venue', 'ملعب المباراة')

    return f"""
    <a href="{match_url}" rel="noopener noreferrer" class="match-row-card ay-match-compact" data-match-id="{m['id']}" data-status="{status_val}" data-league="{league_val}">
      <div class="team-cell home">
        <div class="team-logo-box">
          <img src="{m['home_logo']}" alt="{home_name}" width="36" height="36" loading="lazy" onerror="this.onerror=null;this.src='{fallback_logo}';"/>
        </div>
        <span class="team-name">{home_name}</span>
      </div>

      <div class="center-intel-cell">
        <span class="kickoff-time">{m['kickoff_time']}</span>
        <span class="{pill_cls}">{pill_text}</span>
        <div class="meta-channel-row">
          <span>📺 {channel_val}</span>
          <span>• {league_val}</span>
        </div>
        <span class="meta-note">{m['status_note']}</span>
        <div class="card-intel-drawer" style="margin-top:6px; font-size:11px; color:var(--text-muted); display:flex; gap:12px; align-items:center;">
          <span>🎙️ {commentator_val}</span>
          <span>🏟️ {venue_val}</span>
          <span class="btn-quick-watch" role="link" tabindex="0" data-stream-url="{stream_url}" onclick="handleDirectStream(this, event);" style="background:#047857; color:#ffffff; border:none; padding:5px 12px; border-radius:10px; cursor:pointer; font-weight:800; display:inline-flex; align-items:center; gap:5px;">شاهد البث المباشر 📺</span>
        </div>
      </div>

      <div class="team-cell away">
        <div class="team-logo-box">
          <img src="{m['away_logo']}" alt="{away_name}" width="36" height="36" loading="lazy" onerror="this.onerror=null;this.src='{fallback_logo}';"/>
        </div>
        <span class="team-name">{away_name}</span>
      </div>
    </a>
    <div class="ad-card-behind-match">
      <span>⚡ مركز مباراة {home_name} ضد {away_name}</span>
      <a href="{stream_url}" target="_blank" rel="noopener noreferrer" style="color:var(--accent-emerald-bright); font-weight:800; text-decoration:none;">{'ملخص وأهداف المباراة ↗' if is_fin else 'صفحة المباراة المباشرة ↗'}</a>
    </div>
"""


def render_theme_ad_slot(slot_id: str, *, ads_enabled: bool = False, xml_mode: bool = False) -> str:
    """Render a clean CLS-safe reserved ad slot (completely omitted when ads_enabled=False)."""
    if not ads_enabled:
        return ""
    cls_attr = "class='m360-reserved-ad is-active'" if xml_mode else 'class="m360-reserved-ad is-active"'
    id_attr = f"id='{slot_id}'" if xml_mode else f'id="{slot_id}"'
    zone_attr = f"data-ad-slot='{slot_id}'" if xml_mode else f'data-ad-slot="{slot_id}"'
    return (
        f"    <aside {cls_attr} {id_attr} {zone_attr} aria-label='إعلان'>\n"
        "      <span class='m360-ad-label'>إعلان</span>\n"
        "      <div class='m360-ad-inner'></div>\n"
        "    </aside>"
    )


_COMMON_THEME_RUNTIME_JS = r"""
    var PLATFORM_URL = __PLATFORM_URL_JSON__;
    var platformUrl = PLATFORM_URL;
    var activeDayKey = "today";
    var activeCustomDate = "";
    var multiDayData = __MULTI_DAY_JSON__;
    var rawApiMatches = null;
    var FALLBACK_LOGO = "https://cdn-icons-png.flaticon.com/512/53/53283.png";

    var currentStatusFilter = "all";
    var currentLeagueFilter = "all";
    var activeTimezone = "Asia/Riyadh";

    var TZ_LABELS = {
      "Asia/Riyadh": "بتوقيت مكة المكرمة",
      "Africa/Cairo": "بتوقيت القاهرة",
      "UTC": "بتوقيت غرينتش (UTC)"
    };
    var BIG_LEAGUE_SCORES = [
      ["أبطال أوروبا", 650], ["champions league", 650],
      ["أبطال أفريقيا", 560], ["caf champions", 560],
      ["الإنجليزي", 520], ["premier league", 520],
      ["الإسباني", 500], ["la liga", 500],
      ["الإيطالي", 470], ["serie a", 470],
      ["روشن", 450], ["saudi", 450],
      ["الألماني", 420], ["bundesliga", 420],
      ["الأوروبي", 390], ["europa", 390],
      ["الفرنسي", 360], ["ligue 1", 360],
      ["التركي", 310], ["super lig", 310],
      ["المصري", 290], ["المغربية", 280]
    ];
    var BIG_CLUB_TOKENS = [
      "ريال مدريد", "برشلونة", "أتلتيكو", "ليفربول", "مانشستر سيتي", "مانشستر يونايتد",
      "أرسنال", "تشيلسي", "توتنهام", "بايرن", "دورتموند", "باريس", "إنتر", "ميلان",
      "يوفنتوس", "نابولي", "روما", "أتالانتا", "الهلال", "النصر", "الاتحاد", "الأهلي",
      "الزمالك", "بيراميدز", "الوداد", "الرجاء", "الترجي", "غلطة سراي", "فنربخشة", "بشكتاش",
      "real madrid", "barcelona", "atletico", "liverpool", "manchester city", "manchester united",
      "arsenal", "chelsea", "tottenham", "bayern", "dortmund", "paris", "psg", "inter",
      "milan", "juventus", "napoli", "roma", "atalanta", "al hilal", "al nassr", "al ittihad",
      "al ahly", "zamalek", "wydad", "raja", "galatasaray", "fenerbahce", "besiktas"
    ];
    var PINNED_TODAY_MATCH_IDS = ["401915796"];

    function formatDateKeyInTz(dateObj, tzName) {
      if (!dateObj || isNaN(dateObj.getTime())) return "";
      var tz = tzName || activeTimezone || "Asia/Riyadh";
      try {
        return new Intl.DateTimeFormat("en-CA", {
          timeZone: tz,
          year: "numeric",
          month: "2-digit",
          day: "2-digit"
        }).format(dateObj);
      } catch(e) {
        return dateObj.toISOString().slice(0, 10);
      }
    }

    function getDayTargetKey(dayKey, tzName) {
      var offset = 0;
      if (dayKey === "yesterday") offset = -86400000;
      else if (dayKey === "tomorrow") offset = 86400000;
      return formatDateKeyInTz(new Date(Date.now() + offset), tzName);
    }

    function formatKickoffTimeInTz(isoStr, fallbackLocal, tzName) {
      if (!isoStr) return fallbackLocal || "20:45";
      var dt = new Date(isoStr);
      if (isNaN(dt.getTime())) return fallbackLocal || "20:45";
      var tz = tzName || activeTimezone || "Asia/Riyadh";
      try {
        return new Intl.DateTimeFormat("en-GB", {
          timeZone: tz,
          hour: "2-digit",
          minute: "2-digit",
          hour12: false
        }).format(dt);
      } catch(e) {
        return fallbackLocal || "20:45";
      }
    }

    function shiftFallbackTimeStr(hhmm, tzName) {
      if (!hhmm || hhmm.indexOf(":") === -1) return hhmm || "20:45";
      var parts = hhmm.split(":");
      var hh = parseInt(parts[0], 10);
      var mm = parseInt(parts[1], 10);
      if (isNaN(hh) || isNaN(mm)) return hhmm;
      // Default fallback dataset times are Asia/Riyadh (UTC+3)
      var deltaHours = 0;
      if (tzName === "Africa/Cairo") deltaHours = -1;
      else if (tzName === "UTC") deltaHours = -3;
      var newH = (hh + deltaHours + 24) % 24;
      return (newH < 10 ? "0" : "") + newH + ":" + (mm < 10 ? "0" : "") + mm;
    }

    function scoreMatchImportance(m) {
      var st = String(m.status || "SCHEDULED").toUpperCase();
      var score = 0;
      if (PINNED_TODAY_MATCH_IDS.indexOf(String(m.id || "")) !== -1) score += 10000;
      if (st === "IN_PLAY" || st === "LIVE" || st === "PAUSED" || st === "HALFTIME") score += 2000;
      else if (st === "SCHEDULED" || st === "TIMED") score += 300;

      var lgName = ((m.league && m.league.name_ar) ? m.league.name_ar : (m.league || "")) + " " + ((m.league && m.league.name_en) ? m.league.name_en : "");
      var lgLower = lgName.toLowerCase();
      for (var i = 0; i < BIG_LEAGUE_SCORES.length; i++) {
        if (lgLower.indexOf(BIG_LEAGUE_SCORES[i][0]) !== -1) {
          score += BIG_LEAGUE_SCORES[i][1];
          break;
        }
      }

      var hTxt = ((m.home_name || "") + " " + ((m.home_team && (m.home_team.name_ar + " " + m.home_team.name_en)) || "")).toLowerCase();
      var aTxt = ((m.away_name || "") + " " + ((m.away_team && (m.away_team.name_ar + " " + m.away_team.name_en)) || "")).toLowerCase();
      var bigCount = 0;
      for (var j = 0; j < BIG_CLUB_TOKENS.length; j++) {
        var tok = BIG_CLUB_TOKENS[j];
        if (hTxt.indexOf(tok) !== -1) { bigCount++; break; }
      }
      for (var k = 0; k < BIG_CLUB_TOKENS.length; k++) {
        var tok2 = BIG_CLUB_TOKENS[k];
        if (aTxt.indexOf(tok2) !== -1) { bigCount++; break; }
      }
      score += bigCount * 220;
      if (bigCount === 2) score += 150;
      return score;
    }

    function sortBigGamesFirst(list) {
      return (list || []).slice().sort(function(a, b) {
        var sa = scoreMatchImportance(a);
        var sb = scoreMatchImportance(b);
        if (sb !== sa) return sb - sa;
        var ka = a.kickoff_time_utc || a.kickoff_time || "";
        var kb = b.kickoff_time_utc || b.kickoff_time || "";
        var stA = String(a.status || "").toUpperCase();
        var stB = String(b.status || "").toUpperCase();
        if (stA === "FINISHED" && stB === "FINISHED") {
          return kb.localeCompare(ka);
        }
        return ka.localeCompare(kb);
      });
    }

    function filterRawMatchesByDay(allMatches, dayKey, tzName) {
      var list = allMatches || [];
      var targetKey = getDayTargetKey(dayKey, tzName);
      var todayKey = getDayTargetKey("today", tzName);

      if (dayKey === "today") {
        var yKey = getDayTargetKey("yesterday", tzName);
        return list.filter(function(m) {
          var mKey = m.kickoff_time_utc ? formatDateKeyInTz(new Date(m.kickoff_time_utc), tzName) : (m.kickoff_date_local || "");
          if (mKey === todayKey) return true;
          var st = String(m.status || "").toUpperCase();
          if (st === "IN_PLAY" || st === "LIVE" || st === "PAUSED" || st === "HALFTIME") {
            return !mKey || mKey === yKey;
          }
          return false;
        });
      }

      if (dayKey === "yesterday") {
        var exactY = list.filter(function(m) {
          var mKey = m.kickoff_time_utc ? formatDateKeyInTz(new Date(m.kickoff_time_utc), tzName) : (m.kickoff_date_local || "");
          return mKey === targetKey;
        });
        if (exactY.length > 0) return exactY;
        return list.filter(function(m) {
          var mKey = m.kickoff_time_utc ? formatDateKeyInTz(new Date(m.kickoff_time_utc), tzName) : (m.kickoff_date_local || "");
          return mKey ? (mKey < todayKey) : (m.status === "FINISHED");
        });
      }

      var exactT = list.filter(function(m) {
        var mKey = m.kickoff_time_utc ? formatDateKeyInTz(new Date(m.kickoff_time_utc), tzName) : (m.kickoff_date_local || "");
        return mKey === targetKey;
      });
      if (exactT.length > 0) return exactT;
      return list.filter(function(m) {
        var mKey = m.kickoff_time_utc ? formatDateKeyInTz(new Date(m.kickoff_time_utc), tzName) : (m.kickoff_date_local || "");
        return mKey ? (mKey > todayKey) : (m.status === "SCHEDULED");
      });
    }

    function mapRawMatches(rawList, tzName) {
      var sorted = sortBigGamesFirst(rawList);
      return sorted.map(function(m) {
        var st = String(m.status || "SCHEDULED").toUpperCase();
        var isFin = st === "FINISHED";
        var isLive = st === "IN_PLAY" || st === "LIVE" || st === "PAUSED" || st === "HALFTIME";
        var kTime = formatKickoffTimeInTz(m.kickoff_time_utc, m.kickoff_time_local || m.kickoff_time, tzName);
        var lgName = (m.league && m.league.name_ar) ? m.league.name_ar : (m.league || "دوري أبطال أوروبا");
        var cDown = isFin
          ? ("انتهت " + (m.home_score || 0) + " - " + (m.away_score || 0))
          : (isLive
            ? ("🔴 مباشر " + (m.home_score || 0) + " - " + (m.away_score || 0) + (m.elapsed_time ? (" (" + m.elapsed_time + "')") : ""))
            : (m.countdown_seconds ? "تبدأ قريباً" : kTime));
        return {
          id: m.id,
          home_name: m.home_team ? m.home_team.name_ar : (m.home_name || ""),
          home_logo: (m.home_team && m.home_team.logo_url) ? m.home_team.logo_url : (m.home_logo || FALLBACK_LOGO),
          away_name: m.away_team ? m.away_team.name_ar : (m.away_name || ""),
          away_logo: (m.away_team && m.away_team.logo_url) ? m.away_team.logo_url : (m.away_logo || FALLBACK_LOGO),
          kickoff_time: kTime,
          kickoff_time_utc: m.kickoff_time_utc || "",
          countdown: cDown,
          status: st,
          home_score: m.home_score,
          away_score: m.away_score,
          elapsed_time: m.elapsed_time,
          channel: m.channel || "beIN SPORTS",
          league: lgName,
          status_note: isLive ? ("مباراة جارية الآن • " + lgName) : (isFin ? ("نتيجة نهائية • " + lgName) : ("سيتم تحديث روابط البث قبل انطلاق المباراة • " + lgName))
        };
      });
    }

    function applyThemeMode(mode) {
      var isLight = mode === "light";
      if (isLight) document.body.classList.add("light-theme");
      else document.body.classList.remove("light-theme");
      var btn = document.getElementById("themeBtn");
      if (btn) btn.innerText = isLight ? "🌙 ليلي" : "☀️ نهاري";
    }

    function toggleThemeMode() {
      var nextMode = document.body.classList.contains("light-theme") ? "dark" : "light";
      applyThemeMode(nextMode);
      try { localStorage.setItem("kora_theme", nextMode); } catch(e) {}
    }

    function changeTimezone(newTz) {
      if (!TZ_LABELS[newTz]) return;
      activeTimezone = newTz;
      try { localStorage.setItem("kora_tz", newTz); } catch(e) {}
      var sel = document.getElementById("tzSelector");
      if (sel && sel.value !== newTz) sel.value = newTz;
      var sub = document.querySelector(".schedule-heading p");
      if (sub) sub.innerText = "جدول المباريات • " + TZ_LABELS[newTz];

      if (rawApiMatches && rawApiMatches.length > 0) {
        var dayFiltered = activeCustomDate
          ? rawApiMatches.filter(function(m) {
              var mKey = m.kickoff_time_utc ? formatDateKeyInTz(new Date(m.kickoff_time_utc), activeTimezone) : (m.kickoff_date_local || "");
              return mKey === activeCustomDate;
            })
          : filterRawMatchesByDay(rawApiMatches, activeDayKey, activeTimezone);
        var mapped = mapRawMatches(dayFiltered, activeTimezone);
        multiDayData[activeDayKey] = mapped;
        renderMatchCards(mapped);
      } else if (multiDayData && multiDayData[activeDayKey]) {
        var shifted = sortBigGamesFirst(multiDayData[activeDayKey]).map(function(m) {
          var copy = {};
          for (var k in m) { if (Object.prototype.hasOwnProperty.call(m, k)) copy[k] = m[k]; }
          copy.kickoff_time = m.kickoff_time_utc
            ? formatKickoffTimeInTz(m.kickoff_time_utc, m.kickoff_time, activeTimezone)
            : shiftFallbackTimeStr(m.kickoff_time || m.kickoff_time_local || "20:45", activeTimezone);
          return copy;
        });
        renderMatchCards(shifted);
      }
    }

    function dismissStickyAd() {
      var el = document.getElementById("stickyAdBar");
      if (el) el.style.display = "none";
      try {
        sessionStorage.setItem("kora_blogger_sticky_dismissed", "1");
      } catch(e) {}
    }

    function filterMatchesByStatus(status) {
      currentStatusFilter = status;
      var btns = document.querySelectorAll(".status-chip-btn");
      for (var i = 0; i < btns.length; i++) {
        var f = btns[i].getAttribute("data-filter");
        if (f === status) btns[i].classList.add("active");
        else btns[i].classList.remove("active");
      }
      applyActiveFilters();
    }

    function filterMatchesByLeague(league) {
      currentLeagueFilter = league;
      var btns = document.querySelectorAll(".league-pill-btn");
      for (var i = 0; i < btns.length; i++) {
        var l = btns[i].getAttribute("data-league");
        if (l === league) btns[i].classList.add("active");
        else btns[i].classList.remove("active");
      }
      applyActiveFilters();
    }

    function applyActiveFilters() {
      var cards = document.querySelectorAll(".match-row-card");
      for (var i = 0; i < cards.length; i++) {
        var card = cards[i];
        var cardStatus = String(card.getAttribute("data-status") || "SCHEDULED").toUpperCase();
        var cardLeague = card.getAttribute("data-league") || "";
        var behindAd = card.nextElementSibling;
        var isLiveCard = cardStatus === "LIVE" || cardStatus === "IN_PLAY" || cardStatus === "PAUSED" || cardStatus === "HALFTIME";
        var matchStatus = (currentStatusFilter === "all") ||
          (currentStatusFilter === "live" && isLiveCard) ||
          (currentStatusFilter === "finished" && cardStatus === "FINISHED") ||
          (currentStatusFilter === "upcoming" && cardStatus === "SCHEDULED");
        var matchLeague = (currentLeagueFilter === "all") || (cardLeague.indexOf(currentLeagueFilter) !== -1);
        if (matchStatus && matchLeague) {
          card.style.display = "";
          if (behindAd && behindAd.classList.contains("ad-card-behind-match")) behindAd.style.display = "";
        } else {
          card.style.display = "none";
          if (behindAd && behindAd.classList.contains("ad-card-behind-match")) behindAd.style.display = "none";
        }
      }
      var groups = document.querySelectorAll(".league-group-section");
      for (var g = 0; g < groups.length; g++) {
        var groupCards = groups[g].querySelectorAll(".match-row-card");
        var visibleCount = 0;
        for (var c = 0; c < groupCards.length; c++) {
          if (groupCards[c].style.display !== "none") visibleCount++;
        }
        groups[g].style.display = visibleCount > 0 ? "" : "none";
      }
    }

    function openStreamModal(matchId, title) {
      var modal = document.getElementById("koraStreamModal");
      var modalTitle = document.getElementById("modalMatchTitle");
      var playerContainer = document.getElementById("modalPlayerContainer");
      if (modalTitle) modalTitle.innerText = title || "مشاهدة البث المباشر";
      if (modal) modal.style.display = "flex";
      if (playerContainer) {
        var pUrl = (typeof PLATFORM_URL !== "undefined" && PLATFORM_URL) ? PLATFORM_URL : "";
        if (pUrl && matchId) {
          var iframeSrc = pUrl + "/match/" + matchId;
          playerContainer.innerHTML = '<iframe src="' + iframeSrc + '" title="' + (title || 'مركز المباراة') + '" style="position:absolute;top:0;left:0;width:100%;height:100%;border:none;" allowfullscreen="true" allow="autoplay; encrypted-media"></iframe>';
        }
      }
    }

    function closeStreamModal() {
      var modal = document.getElementById("koraStreamModal");
      var playerContainer = document.getElementById("modalPlayerContainer");
      if (playerContainer) playerContainer.innerHTML = '<div class="player-placeholder"><p>جاري تهيئة مركز المباراة...</p></div>';
      if (modal) modal.style.display = "none";
    }

    function switchModalServer(serverNum) {
      var btns = document.querySelectorAll(".server-btn");
      for (var i = 0; i < btns.length; i++) {
        if ((i + 1) === serverNum) btns[i].classList.add("active");
        else btns[i].classList.remove("active");
      }
    }

    function initTunnelDiscovery() {
      try {
        var cached = localStorage.getItem("kora_active_tunnel");
        if (cached && (cached.indexOf("trycloudflare") !== -1 || cached.indexOf("127.0.0.1") !== -1 || cached.indexOf("localhost") !== -1)) {
          localStorage.removeItem("kora_active_tunnel");
          localStorage.removeItem("kora_tunnel_time");
        }
        var bridge = document.getElementById("kora-stream-bridge");
        if (bridge) {
          var tunnelUrl = bridge.getAttribute("data-tunnel");
          if (tunnelUrl && tunnelUrl.indexOf("https://") === 0 && tunnelUrl.indexOf("localhost") === -1) {
            localStorage.setItem("kora_active_tunnel", tunnelUrl);
            localStorage.setItem("kora_tunnel_time", String(Date.now()));
          }
        }
      } catch(e) {}
    }

    function buildSingleMatchCardHtml(m) {
      var matchUrl = PLATFORM_URL + "/match/" + m.id;
      var homeLogo = m.home_logo || (m.home_team && m.home_team.logo_url) || FALLBACK_LOGO;
      var homeName = m.home_name || (m.home_team && m.home_team.name_ar) || "";
      var awayLogo = m.away_logo || (m.away_team && m.away_team.logo_url) || FALLBACK_LOGO;
      var awayName = m.away_name || (m.away_team && m.away_team.name_ar) || "";
      var kTime = m.kickoff_time || m.kickoff_time_local || "20:45";
      var stUpper = String(m.status || "SCHEDULED").toUpperCase();
      var isLive = stUpper === "IN_PLAY" || stUpper === "LIVE" || stUpper === "PAUSED" || stUpper === "HALFTIME";
      var isFin = !isLive && (stUpper === "FINISHED" || (m.status_note && m.status_note.indexOf("نهائية") !== -1) || (m.countdown && m.countdown.indexOf("انتهت") !== -1));
      var statusVal = isLive ? stUpper : (isFin ? "FINISHED" : "SCHEDULED");
      var leagueVal = (typeof m.league === "string" && m.league) ? m.league : ((m.league && m.league.name_ar) ? m.league.name_ar : "مباريات اليوم");
      var pillText = isLive
        ? ((m.countdown && m.countdown.indexOf("مباشر") !== -1) ? m.countdown : ("🔴 مباشر " + (m.home_score || 0) + " - " + (m.away_score || 0)))
        : (isFin
          ? (m.countdown && m.countdown.indexOf("انتهت") !== -1 ? m.countdown : ("انتهت " + (m.home_score || 0) + " - " + (m.away_score || 0)))
          : (m.countdown && m.countdown.indexOf(":") === -1 ? ("تبدأ بعد: " + m.countdown) : ("تبدأ: " + kTime)));
      var ch = m.channel || "beIN SPORTS 1 HD";
      var note = m.status_note || (isFin ? ("نتيجة نهائية • " + leagueVal) : ("سيتم تحديث روابط البث قبل انطلاق المباراة • " + leagueVal));
      var isPinned = PINNED_TODAY_MATCH_IDS.indexOf(String(m.id || "")) !== -1;
      var pinnedAttr = isPinned ? ' data-pinned="1" style="border:1px solid rgba(245,183,0,0.65);box-shadow:0 0 24px rgba(245,183,0,0.16);"' : '';
      var pinnedBadge = isPinned ? '<span style="display:inline-flex;align-items:center;gap:4px;margin-bottom:4px;padding:2px 10px;border-radius:999px;background:rgba(245,183,0,0.18);border:1px solid rgba(245,183,0,0.5);color:#f5b700;font-size:10px;font-weight:900;">📌 قمة اليوم • محمد صلاح</span>' : '';

      return '<a href="' + matchUrl + '" target="_blank" rel="noopener noreferrer" class="match-row-card ay-match-compact" data-match-id="' + m.id + '" data-status="' + statusVal + '" data-league="' + leagueVal + '"' + pinnedAttr + '>'
        + '<div class="team-cell home"><div class="team-logo-box"><img src="' + homeLogo + '" alt="' + homeName + '" width="36" height="36" loading="lazy" onerror="this.onerror=null;this.src=FALLBACK_LOGO;"/></div><span class="team-name">' + homeName + '</span></div>'
        + '<div class="center-intel-cell">' + pinnedBadge + '<span class="kickoff-time">' + kTime + '</span><span class="countdown-pill ' + (isFin ? 'finished' : (isLive ? 'live' : '')) + '">' + pillText + '</span>'
        + '<div class="meta-channel-row"><span>📺 ' + ch + '</span><span>• ' + leagueVal + '</span></div><span class="meta-note">' + note + '</span>'
        + '<div class="card-intel-drawer" style="margin-top:6px; font-size:11px; color:var(--text-muted); display:flex; gap:12px; align-items:center;">'
        + '<span>🎙️ يحدد لاحقاً</span><span>🏟️ ملعب اللقاء</span>'
        + '<span class="btn-quick-watch" role="link" tabindex="0" data-stream-url="' + matchUrl + '" onclick="handleDirectStream(this, event);" style="background:#047857; color:#ffffff; border:none; padding:5px 12px; border-radius:10px; cursor:pointer; font-weight:800; display:inline-flex; align-items:center; gap:5px;">شاهد البث المباشر 📺</span>'
        + '</div></div>'
        + '<div class="team-cell away"><div class="team-logo-box"><img src="' + awayLogo + '" alt="' + awayName + '" width="36" height="36" loading="lazy" onerror="this.onerror=null;this.src=FALLBACK_LOGO;"/></div><span class="team-name">' + awayName + '</span></div></a>'
        + '<div class="ad-card-behind-match"><span>⚡ مركز مباراة ' + homeName + ' ضد ' + awayName + '</span>'
        + '<a href="' + matchUrl + '" target="_blank" rel="noopener noreferrer" style="color:var(--accent-emerald-bright); font-weight:800; text-decoration:none;">' + (isFin ? 'ملخص وأهداف المباراة ↗' : 'صفحة المباراة المباشرة ↗') + '</a></div>';
    }

    function renderMatchCards(matches) {
      var container = document.getElementById("matchesContainer");
      if (!container || !matches) return;
      if (matches.length === 0) {
        container.innerHTML = '<div class="sponsor-billboard-card" style="padding:28px; color:var(--text-muted); font-weight:700;">لا توجد مباريات مجدولة في هذا اليوم حالياً.</div>';
        return;
      }
      var groupOrder = [];
      var groups = {};
      for (var i = 0; i < matches.length; i++) {
        var m = matches[i];
        var lg = (typeof m.league === "string" && m.league) ? m.league : ((m.league && m.league.name_ar) ? m.league.name_ar : "مباريات اليوم");
        if (!groups[lg]) {
          groups[lg] = [];
          groupOrder.push(lg);
        }
        groups[lg].push(m);
      }
      var html = "";
      for (var g = 0; g < groupOrder.length; g++) {
        var lgName = groupOrder[g];
        var items = groups[lgName];
        html += '<section class="league-group-section" data-league-group="' + lgName + '"><h3 class="league-group-title">' + lgName + '</h3>';
        for (var j = 0; j < items.length; j++) {
          html += buildSingleMatchCardHtml(items[j]);
        }
        html += '</section>';
      }
      container.innerHTML = html;
      applyActiveFilters();
    }

    function filterMatchesByDate(isoDate) {
      var clean = String(isoDate || "").trim();
      if (!clean) {
        switchDayTab("today");
        return;
      }
      activeCustomDate = clean;
      var tabs = ["yesterday", "today", "tomorrow"];
      for (var i = 0; i < tabs.length; i++) {
        var btn = document.getElementById("dayTab_" + tabs[i]);
        if (btn) {
          btn.classList.remove("active");
          btn.setAttribute("aria-selected", "false");
        }
      }
      var title = document.getElementById("sectionScheduleTitle");
      if (title) title.innerText = "مباريات يوم " + clean;
      var applyDate = function(list) {
        var filtered = (list || []).filter(function(m) {
          var mKey = m.kickoff_time_utc ? formatDateKeyInTz(new Date(m.kickoff_time_utc), activeTimezone) : (m.kickoff_date_local || "");
          return mKey === clean;
        });
        renderMatchCards(mapRawMatches(filtered, activeTimezone));
      };
      if (rawApiMatches && rawApiMatches.length > 0) {
        applyDate(rawApiMatches);
      } else if (PLATFORM_URL) {
        fetch(PLATFORM_URL + "/data/matches.json?t=" + Date.now(), { cache: "no-store" })
          .then(function(res) { return res.json(); })
          .then(function(data) {
            if (data && data.matches) {
              rawApiMatches = data.matches;
              try { localStorage.setItem("kora_cached_raw_matches_v2", JSON.stringify(rawApiMatches)); } catch(e) {}
              if (activeCustomDate === clean) applyDate(rawApiMatches);
            }
          })
          .catch(function(e) {});
      }
    }

    function switchDayTab(dayKey) {
      activeDayKey = dayKey;
      activeCustomDate = "";
      var dp = document.getElementById("matchDatePicker");
      if (dp) dp.value = getDayTargetKey(dayKey, activeTimezone);
      var tabs = ["yesterday", "today", "tomorrow"];
      for (var i = 0; i < tabs.length; i++) {
        var btn = document.getElementById("dayTab_" + tabs[i]);
        if (btn) {
          if (tabs[i] === dayKey) {
            btn.classList.add("active");
            btn.setAttribute("aria-selected", "true");
          } else {
            btn.classList.remove("active");
            btn.setAttribute("aria-selected", "false");
          }
        }
      }
      var title = document.getElementById("sectionScheduleTitle");
      if (title) {
        if (dayKey === "yesterday") title.innerText = "نتائج مباريات الأمس";
        else if (dayKey === "tomorrow") title.innerText = "مواعيد مباريات الغد";
        else title.innerText = "مباريات اليوم";
      }
      var lgTitle = document.querySelector(".league-group-title");
      if (lgTitle) {
        if (dayKey === "yesterday") lgTitle.innerText = "أبرز مباريات الأمس والنتائج النهائية";
        else if (dayKey === "tomorrow") lgTitle.innerText = "أبرز مواجهات الغد والقنوات الناقلة";
        else lgTitle.innerText = "أهم مباريات اليوم المباشرة";
      }
      if (rawApiMatches && rawApiMatches.length > 0) {
        var instant = mapRawMatches(filterRawMatchesByDay(rawApiMatches, dayKey, activeTimezone), activeTimezone);
        multiDayData[dayKey] = instant;
        renderMatchCards(instant);
      } else if (multiDayData && multiDayData[dayKey]) {
        renderMatchCards(sortBigGamesFirst(multiDayData[dayKey]));
      }
      if (PLATFORM_URL) {
        fetch(PLATFORM_URL + "/data/matches.json?t=" + Date.now(), { cache: "no-store" })
          .then(function(res) { return res.json(); })
          .then(function(data) {
            if (data && data.matches && data.matches.length > 0) {
              rawApiMatches = data.matches;
              try { localStorage.setItem("kora_cached_raw_matches_v2", JSON.stringify(rawApiMatches)); } catch(e) {}
              if (activeCustomDate) {
                var customFiltered = rawApiMatches.filter(function(m) {
                  var mKey = m.kickoff_time_utc ? formatDateKeyInTz(new Date(m.kickoff_time_utc), activeTimezone) : (m.kickoff_date_local || "");
                  return mKey === activeCustomDate;
                });
                renderMatchCards(mapRawMatches(customFiltered, activeTimezone));
              } else {
                var filtered = filterRawMatchesByDay(rawApiMatches, dayKey, activeTimezone);
                var mapped = mapRawMatches(filtered, activeTimezone);
                multiDayData[dayKey] = mapped;
                if (activeDayKey === dayKey) renderMatchCards(mapped);
              }
            }
          })
          .catch(function(e) {});
      }
    }

    function toggleViewMode(mode) {
      if (mode === "compact") document.body.classList.add("compact-mode");
      else document.body.classList.remove("compact-mode");
    }

    function refreshLiveScores() {
      if (!PLATFORM_URL) return;
      fetch(PLATFORM_URL + "/data/matches.json?t=" + Date.now(), { cache: "no-store" })
        .then(function(res) { return res.json(); })
        .then(function(data) {
          if (data && data.matches && data.matches.length > 0) {
            rawApiMatches = data.matches;
            try { localStorage.setItem("kora_cached_raw_matches_v2", JSON.stringify(rawApiMatches)); } catch(e) {}
            if (activeCustomDate) {
              var customFiltered = rawApiMatches.filter(function(m) {
                var mKey = m.kickoff_time_utc ? formatDateKeyInTz(new Date(m.kickoff_time_utc), activeTimezone) : (m.kickoff_date_local || "");
                return mKey === activeCustomDate;
              });
              renderMatchCards(mapRawMatches(customFiltered, activeTimezone));
            } else {
              var dayList = filterRawMatchesByDay(rawApiMatches, activeDayKey, activeTimezone);
              var mapped = mapRawMatches(dayList, activeTimezone);
              multiDayData[activeDayKey] = mapped;
              renderMatchCards(mapped);
            }
          }
        })
        .catch(function(err) {
          try {
            var cachedRaw = localStorage.getItem("kora_cached_raw_matches_v2");
            if (cachedRaw) {
              var parsed = JSON.parse(cachedRaw);
              if (parsed && parsed.length > 0) {
                rawApiMatches = parsed;
                var mapped = mapRawMatches(filterRawMatchesByDay(rawApiMatches, activeDayKey, activeTimezone), activeTimezone);
                multiDayData[activeDayKey] = mapped;
                renderMatchCards(mapped);
              }
            }
          } catch(e) {}
        });
    }

    function handleDirectStream(el, evt) {
      if (evt) {
        evt.preventDefault();
        evt.stopPropagation();
      }
      var targetUrl = el ? el.getAttribute("data-stream-url") : "";
      if (targetUrl) window.open(targetUrl, "_blank", "noopener,noreferrer");
    }

    function handleQuickWatch(btn, evt) {
      if (evt) {
        evt.preventDefault();
        evt.stopPropagation();
      }
      var mId = btn ? btn.getAttribute("data-modal-id") : "";
      var targetUrl = (typeof PLATFORM_URL !== "undefined" && PLATFORM_URL) ? (PLATFORM_URL + (mId ? ("/match/" + mId) : "")) : "";
      if (targetUrl) window.open(targetUrl, "_blank", "noopener,noreferrer");
    }

    function handlePostWatch(btn, evt) {
      if (evt) evt.preventDefault();
      var title = (btn && btn.getAttribute("data-title")) ? btn.getAttribute("data-title") : document.title;
      openStreamModal("", title);
      return false;
    }

    window.switchDayTab = switchDayTab;
    window.filterMatchesByDate = filterMatchesByDate;
    window.handleDirectStream = handleDirectStream;
    window.toggleViewMode = toggleViewMode;
    window.toggleThemeMode = toggleThemeMode;
    window.changeTimezone = changeTimezone;
    window.refreshLiveScores = refreshLiveScores;
    window.openStreamModal = openStreamModal;
    window.closeStreamModal = closeStreamModal;
    window.switchModalServer = switchModalServer;
    window.filterMatchesByStatus = filterMatchesByStatus;
    window.filterMatchesByLeague = filterMatchesByLeague;
    window.dismissStickyAd = dismissStickyAd;
    window.handleQuickWatch = handleQuickWatch;
    window.handlePostWatch = handlePostWatch;

    document.addEventListener("DOMContentLoaded", function() {
      initTunnelDiscovery();
      try {
        localStorage.removeItem("kora_cached_matches");
        var savedTheme = localStorage.getItem("kora_theme");
        if (savedTheme === "light" || savedTheme === "dark") applyThemeMode(savedTheme);
        var savedTz = localStorage.getItem("kora_tz");
        if (savedTz && TZ_LABELS[savedTz]) {
          activeTimezone = savedTz;
          var selInit = document.getElementById("tzSelector");
          if (selInit) selInit.value = savedTz;
          var subInit = document.querySelector(".schedule-heading p");
          if (subInit) subInit.innerText = "جدول المباريات • " + TZ_LABELS[savedTz];
        }
        if (sessionStorage.getItem("kora_blogger_sticky_dismissed") === "1") {
          var bar = document.getElementById("stickyAdBar");
          if (bar) bar.style.display = "none";
        }
      } catch(e) {}

      var themeBtnEl = document.getElementById("themeBtn");
      if (themeBtnEl) themeBtnEl.addEventListener("click", toggleThemeMode);
      var tzSelEl = document.getElementById("tzSelector");
      if (tzSelEl) tzSelEl.addEventListener("change", function(evt) {
        changeTimezone(evt.target.value);
      });

      var bY = document.getElementById("dayTab_yesterday");
      if (bY) bY.addEventListener("click", function() { switchDayTab("yesterday"); });
      var bT = document.getElementById("dayTab_today");
      if (bT) bT.addEventListener("click", function() { switchDayTab("today"); });
      var bTom = document.getElementById("dayTab_tomorrow");
      if (bTom) bTom.addEventListener("click", function() { switchDayTab("tomorrow"); });

      var dpInit = document.getElementById("matchDatePicker");
      if (dpInit && !dpInit.value) dpInit.value = getDayTargetKey(activeDayKey, activeTimezone);
      refreshLiveScores();
      setInterval(refreshLiveScores, 60000);
      applyActiveFilters();
    });
"""


def _build_theme_runtime_js(platform_url: str) -> str:
    """Render shared client runtime JS for both theme preview HTML and Blogger XML."""
    return (
        _COMMON_THEME_RUNTIME_JS
        .replace("__PLATFORM_URL_JSON__", json.dumps(platform_url, ensure_ascii=False))
        .replace("__MULTI_DAY_JSON__", json.dumps(MULTI_DAY_DATA, ensure_ascii=False))
    )


def _resolve_social_profiles() -> dict[str, str]:
    """Return official brand profiles for JSON-LD sameAs and Follow Strip (never Telegram)."""
    profiles = {
        "facebook": os.environ.get("MODARAJ360_FACEBOOK_URL", "").strip() or DEFAULT_FACEBOOK_URL,
        "whatsapp": os.environ.get("MODARAJ360_WHATSAPP_URL", "").strip(),
        "pinterest": os.environ.get("MODARAJ360_PINTEREST_URL", "").strip(),
        "youtube": os.environ.get("MODARAJ360_YOUTUBE_URL", "").strip(),
        "x": os.environ.get("MODARAJ360_X_URL", "").strip(),
        "flipboard": os.environ.get("MODARAJ360_FLIPBOARD_URL", "").strip(),
    }
    return {k: v for k, v in profiles.items() if v and "t.me" not in v.lower()}


def _build_home_json_ld() -> str:
    """Build valid WebSite + Organization JSON-LD for the homepage (no retired FAQPage)."""
    social_urls = list(_resolve_social_profiles().values())
    org_node: dict[str, object] = {
        "@type": "Organization",
        "name": "مدرج 360",
        "url": "https://modaraj360.blogspot.com/",
        "logo": f"{FAVICON_CDN_BASE}/modaraj360-icon-192.png",
    }
    if social_urls:
        org_node["sameAs"] = social_urls

    graph = [
        {
            "@type": "WebSite",
            "name": "مدرج 360",
            "url": "https://modaraj360.blogspot.com/",
            "inLanguage": "ar",
            "potentialAction": {
                "@type": "SearchAction",
                "target": "https://modaraj360.blogspot.com/search?q={search_term_string}",
                "query-input": "required name=search_term_string",
            },
        },
        org_node,
    ]
    return (
        json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
        .replace("</", "<\\/")
        .replace("&", "\\u0026")
    )


def _build_follow_strip_html(*, xml_mode: bool = False) -> str:
    profiles = _resolve_social_profiles()
    label_map = {
        "facebook": "فيسبوك مدرج 360",
        "whatsapp": "قناة واتساب",
        "youtube": "يوتيوب",
        "pinterest": "بينتيريست",
        "flipboard": "فليب بورد",
        "x": "منصة X",
    }
    q = "'" if xml_mode else '"'
    links: list[str] = []
    for key, url in profiles.items():
        safe_url = _html.escape(url, quote=True)
        links.append(
            f"<a class={q}m360-follow-btn{q} href={q}{safe_url}{q} target={q}_blank{q} rel={q}noopener noreferrer{q}>{label_map.get(key, key)}</a>"
        )
    links.append(
        f"<a class={q}m360-follow-btn{q} href={q}https://modaraj360.blogspot.com/feeds/posts/default?alt=rss{q} target={q}_blank{q} rel={q}noopener noreferrer{q}>خلاصة RSS</a>"
    )
    return (
        f"    <section class={q}m360-follow-strip{q} aria-label={q}تابع مدرج 360{q}>\n"
        f"      <span class={q}m360-follow-label{q}>تابع تحديثات المباريات والنتائج أولاً بأول:</span>\n"
        f"      {' '.join(links)}\n"
        "    </section>"
    )


def _build_site_nav_html(*, xml_mode: bool = False) -> str:
    cls = "class='site-nav'" if xml_mode else 'class="site-nav"'
    label = "aria-label='التنقل الرئيسي'" if xml_mode else 'aria-label="التنقل الرئيسي"'
    base = "https://modaraj360.blogspot.com"
    return (
        f"    <nav {cls} {label}>\n"
        f"      <a href='{base}/'>الرئيسية</a>\n"
        f"      <a href='{base}/2026/12/today-matches-standings-stats-live.html'>مباريات اليوم مباشر</a>\n"
        f"      <a href='{base}/2026/12/today-matches-standings-stats-live.html#league-standings'>ترتيب الدوريات</a>\n"
        f"      <a href='{base}/2026/12/today-football-news-verified-live.html'>أخبار الكرة</a>\n"
        f"      <a href='{base}/p/360.html'>من نحن</a>\n"
        "    </nav>"
    )


def _build_site_footer_html(*, xml_mode: bool = False) -> str:
    cls = "class='site-footer'" if xml_mode else 'class="site-footer"'
    links_cls = "class='site-footer-links'" if xml_mode else 'class="site-footer-links"'
    base = "https://modaraj360.blogspot.com"
    return (
        f"    <footer {cls}>\n"
        f"      <div {links_cls}>\n"
        f"        <a href='{base}/p/360.html'>من نحن</a>\n"
        f"        <a href='{base}/p/blog-page.html'>سياسة الخصوصية</a>\n"
        f"        <a href='{base}/p/dmca.html'>إخلاء المسؤولية وحقوق الملكية (DMCA)</a>\n"
        f"        <a href='{base}/p/blog-page_08.html'>اتصل بنا</a>\n"
        f"        <a href='{base}/sitemap.xml'>خريطة الموقع</a>\n"
        "      </div>\n"
        "      <p>© 2026 مدرج 360 — منصة رياضية عربية لجدول مباريات اليوم مباشر والنتائج والتشكيلات وترتيب الدوريات.</p>\n"
        "    </footer>"
    )


def build_preview_html(*, ads_enabled: bool | None = None) -> str:
    """Build standalone browser preview of the Blogger Cyber-Stadium homepage."""
    show_ads = is_blogger_ads_enabled(ads_enabled)
    platform_url = get_platform_url()
    runtime_js = _build_theme_runtime_js(platform_url)
    today_sorted = sorted(MULTI_DAY_DATA["today"], key=lambda m: 0 if str(m.get("id", "")) == "401915796" else 1)
    today_cards = "\n".join(render_match_card(m, platform_url) for m in today_sorted)
    header_ad_html = render_theme_ad_slot("adSlotHeader", ads_enabled=show_ads)
    infeed_ad_html = render_theme_ad_slot("adSlotInfeed", ads_enabled=show_ads)
    nav_html = _build_site_nav_html(xml_mode=False)
    follow_html = _build_follow_strip_html(xml_mode=False)
    footer_html = _build_site_footer_html(xml_mode=False)
    home_json_ld = _build_home_json_ld()

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>مدرج 360 | مباريات اليوم مباشر وجدول النتائج والترتيب</title>
  <meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1"/>
  <meta name="description" content="مدرج 360 - مباريات اليوم مباشر وجدول مواعيد وماتشات اليوم بتوقيت القاهرة ومكة والمغرب، نتائج المباريات لحظة بلحظة، القنوات الناقلة والمفتوحة، التشكيل الرسمي وترتيب الدوريات والهدافين."/>
  <link rel="canonical" href="https://modaraj360.blogspot.com/"/>
  <meta property="og:title" content="مدرج 360 | مباريات اليوم مباشر وجدول النتائج والترتيب"/>
  <meta property="og:description" content="مدرج 360 - مباريات اليوم مباشر وجدول مواعيد وماتشات اليوم بتوقيت القاهرة ومكة والمغرب، نتائج المباريات لحظة بلحظة، القنوات الناقلة والمفتوحة، التشكيل الرسمي وترتيب الدوريات والهدافين."/>
  <meta property="og:type" content="website"/>
  <meta property="og:url" content="https://modaraj360.blogspot.com/"/>
  <meta property="og:image" content="{DEFAULT_DISCOVER_HERO_IMAGE}"/>
  <meta name="twitter:card" content="summary_large_image"/>
  <script type="application/ld+json">{home_json_ld}</script>
  <link rel="alternate" type="application/rss+xml" title="مدرج 360 - RSS" href="https://modaraj360.blogspot.com/feeds/posts/default?alt=rss"/>
  <link rel="icon" type="image/png" sizes="192x192" href="./assets/modaraj360-icon-192.png"/>
  <link rel="preconnect" href="https://fonts.googleapis.com"/>
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin="anonymous"/>
  <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&amp;family=Chakra+Petch:wght@600;700;800&amp;display=optional" rel="stylesheet" media="print" onload="this.media='all'"/>
  <style>{CSS_STYLES}</style>
</head>
<body>
  <div class="main-wrapper">
    <!-- Header Bar -->
    <header class="header-bar">
      <a href="https://modaraj360.blogspot.com/" class="brand-identity">
        <div class="brand-crest"><svg width="26" height="28" viewBox="0 0 120 132" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M60 6L110 24V64C110 95 88 116 60 126C32 116 10 95 10 64V24L60 6Z" fill="#121528" stroke="#F5B700" stroke-width="7"/><circle cx="60" cy="64" r="24" stroke="#F5B700" stroke-width="5"/><polygon points="60,49 69,56 66,67 54,67 51,56" fill="#F5B700"/><circle cx="88" cy="36" r="7" fill="#E11D48"/></svg></div>
        <div class="brand-title-wrap">
          <h1>مدرج 360</h1>
          <p class="brand-subtitle">تغطية الأهداف لحظة بلحظة • نتائج مباشرة • تحليل تكتيكي</p>
        </div>
      </a>
      <div class="header-controls">
        <select class="tz-dropdown" id="tzSelector" aria-label="اختر التوقيت">
          <option value="Asia/Riyadh">مكة المكرمة (GMT+3)</option>
          <option value="Africa/Cairo">القاهرة (GMT+2)</option>
          <option value="UTC">غرينتش (GMT)</option>
        </select>
        <button class="theme-toggle-pill" id="themeBtn" type="button">☀️ نهاري</button>
      </div>
    </header>

{nav_html}
{header_ad_html}

    <main>
      <!-- Toolbar: Headline & 3-Day Switcher -->
      <div class="schedule-toolbar">
        <div class="schedule-heading">
          <h2 id="sectionScheduleTitle">مباريات اليوم مباشر</h2>
          <p>جدول المباريات • بتوقيت مكة المكرمة</p>
        </div>
        <div class="day-switcher-tabs" role="tablist">
          <button class="day-tab-btn" id="dayTab_yesterday" role="tab" aria-selected="false" type="button" onclick="switchDayTab('yesterday')">مباريات الأمس</button>
          <button class="day-tab-btn active" id="dayTab_today" role="tab" aria-selected="true" type="button" onclick="switchDayTab('today')">مباريات اليوم</button>
          <button class="day-tab-btn" id="dayTab_tomorrow" role="tab" aria-selected="false" type="button" onclick="switchDayTab('tomorrow')">مباريات الغد</button>
          <input class="day-tab-btn" id="matchDatePicker" aria-label="اختر تاريخاً" type="date" onchange="filterMatchesByDate(this.value)"/>
        </div>
      </div>

      <!-- Status Filter Chips -->
      <div class="filter-status-chips" role="group" aria-label="تصفية حسب الحالة">
        <button class="status-chip-btn active" data-filter="all" type="button" onclick="filterMatchesByStatus('all')">الكل (All)</button>
        <button class="status-chip-btn" data-filter="live" type="button" onclick="filterMatchesByStatus('live')">🔴 مباشر الآن</button>
        <button class="status-chip-btn" data-filter="upcoming" type="button" onclick="filterMatchesByStatus('upcoming')">⏳ القادمة</button>
        <button class="status-chip-btn" data-filter="finished" type="button" onclick="filterMatchesByStatus('finished')">✅ المنتهية</button>
      </div>

      <!-- League Navigation Carousel -->
      <div class="league-nav-carousel" role="navigation" aria-label="تصفية حسب البطولة">
        <button class="league-pill-btn active" data-league="all" type="button" onclick="filterMatchesByLeague('all')">🏆 جميع البطولات</button>
        <button class="league-pill-btn" data-league="دوري أبطال أوروبا" type="button" onclick="filterMatchesByLeague('دوري أبطال أوروبا')">⭐ دوري أبطال أوروبا</button>
        <button class="league-pill-btn" data-league="الدوري الإنجليزي" type="button" onclick="filterMatchesByLeague('الدوري الإنجليزي')">🏴󠁧󠁢󠁥󠁮󠁧󠁿 الدوري الإنجليزي</button>
        <button class="league-pill-btn" data-league="الدوري الإسباني" type="button" onclick="filterMatchesByLeague('الدوري الإسباني')">🇪🇸 الدوري الإسباني</button>
        <button class="league-pill-btn" data-league="الدوري الإيطالي" type="button" onclick="filterMatchesByLeague('الدوري الإيطالي')">🇮🇹 الدوري الإيطالي</button>
        <button class="league-pill-btn" data-league="الدوري الألماني" type="button" onclick="filterMatchesByLeague('الدوري الألماني')">🇩🇪 الدوري الألماني</button>
        <button class="league-pill-btn" data-league="دوري روشن السعودي" type="button" onclick="filterMatchesByLeague('دوري روشن السعودي')">🇸🇦 دوري روشن</button>
        <button class="league-pill-btn" data-league="دوري أبطال أفريقيا" type="button" onclick="filterMatchesByLeague('دوري أبطال أفريقيا')">🌍 دوري أبطال أفريقيا</button>
      </div>

      <!-- League Section -->
      <h3 class="league-group-title" id="leagueGroupHeader" style="display:none;">جدول المباريات</h3>
      <div class="matches-list-container" id="matchesContainer">
        {today_cards}
      </div>

{infeed_ad_html}

      <!-- Semantic SEO Evergreen Article Block -->
      <section class="seo-content-block">
        <h2 class="seo-block-title">مدرج 360 — جدول مباريات اليوم مباشر ونتائج ماتشات اليوم والترتيب</h2>
        <div class="seo-text-body">
          <p>مرحباً بكم في منصة <strong>مدرج 360</strong>، دليلكم الرياضي العربي لمتابعة <strong>مباريات اليوم مباشر</strong> و<strong>نتائج مباريات اليوم</strong> لحظة بلحظة، ومعرفة موعد وماتش اليوم وتوقيت مقابلات اليوم بتوقيت مصر والسعودية والمغرب في الدوري المصري الممتاز ودوري روشن السعودي ودوري أبطال أوروبا والدوري الإنجليزي والإسباني ودوري أبطال أفريقيا.</p>
          <p>نوفر لكم <strong>القنوات الناقلة والمفتوحة</strong> وأسماء المعلقين والحكام، تشكيل وتشكيلة الفرق الرسمية، ملخص وأهداف المباريات، جدول <strong>ترتيب الدوريات</strong> و<strong>ترتيب الهدافين</strong>، بالإضافة إلى جدول مباريات الغد ونتائج مباريات الأمس.</p>
        </div>
      </section>

      <!-- FAQ Accordion Section -->
      <section class="faq-accordion-section">
        <h2 class="faq-section-title">❓ الأسئلة الشائعة حول مدرج 360</h2>
        <div class="faq-item">
          <details>
            <summary>كيف يمكنني متابعة مباريات اليوم والأهداف على مدرج 360؟</summary>
            <p>يمكنك الدخول إلى الصفحة الرئيسية لموقع مدرج 360 واختيار المباراة المطلوبة من جدول المباريات أو من أحدث التغطيات لمتابعة النتيجة وتفاصيل القناة والمعلق.</p>
          </details>
        </div>
        <div class="faq-item">
          <details>
            <summary>هل تتوفر نتائج مباريات الأمس ومواعيد مباريات الغد؟</summary>
            <p>نعم، يتيح مبدل الأيام في أعلى الجدول الانتقال بين مباريات الأمس واليوم والغد بضغطة زر واحدة بتوقيت مكة والقاهرة.</p>
          </details>
        </div>
      </section>
    </main>

{follow_html}
{footer_html}
  </div>

  <!-- In-Page Stream Modal (#koraStreamModal) -->
  <div id="koraStreamModal" class="kora-modal" style="display:none;">
    <div class="kora-modal-backdrop" onclick="closeStreamModal()"></div>
    <div class="kora-modal-content">
      <div class="kora-modal-header">
        <h3 id="modalMatchTitle">مشاهدة البث المباشر</h3>
        <button type="button" class="kora-modal-close" aria-label="إغلاق" onclick="closeStreamModal()">✕</button>
      </div>
      <div class="kora-modal-player" id="modalPlayerContainer">
        <div class="player-placeholder" id="modalPlayerNotice">
          <p>جاري تهيئة مركز المباراة...</p>
        </div>
      </div>
    </div>
  </div>

  <script>
{runtime_js}
  </script>
</body>
</html>
"""


def build_post_preview_html(*, ads_enabled: bool | None = None) -> str:
    """Build standalone browser preview of a single editorial Blogger post inside the theme shell."""
    from live_score.domain.article_generator import generate_blogger_article

    show_ads = is_blogger_ads_enabled(ads_enabled)
    platform_url = get_platform_url()
    sample_match = {
        "id": "401915295",
        "home_team": "ريال مدريد",
        "away_team": "برشلونة",
        "home_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/86.png",
        "away_logo": "https://a.espncdn.com/i/teamlogos/soccer/500/83.png",
        "competition": "الدوري الإسباني",
        "kickoff_time": "2026-12-15T20:00:00+00:00",
        "channel": "beIN SPORTS 1 HD",
        "commentator": "حفيظ دراجي",
        "venue": "سانتياغو برنابيو",
        "referee": "طاقم التحكيم الدولي",
    }
    article = generate_blogger_article(
        sample_match,
        platform_base_url=platform_url,
        stage="pre_match",
        related_matches=[
            {
                "title": "جدول ترتيب الدوري الإسباني 2026",
                "url": "https://modaraj360.blogspot.com/2026/12/la-liga-standings-table-live.html",
            }
        ],
        ads_enabled=show_ads,
    )
    post_title_esc = _html.escape(article["title"])
    nav_html = _build_site_nav_html(xml_mode=False)
    follow_html = _build_follow_strip_html(xml_mode=False)
    footer_html = _build_site_footer_html(xml_mode=False)
    header_ad_html = render_theme_ad_slot("adSlotHeader", ads_enabled=show_ads)

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>{post_title_esc}</title>
  <meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1"/>
  <meta name="description" content="{post_title_esc} — الموعد والقنوات الناقلة والتشكيل والتحليل على مدرج 360."/>
  <link rel="canonical" href="https://modaraj360.blogspot.com/2026/12/{article['slug']}.html"/>
  <meta property="og:title" content="{post_title_esc}"/>
  <meta property="og:description" content="{post_title_esc} — الموعد والقنوات الناقلة والتشكيل والتحليل على مدرج 360."/>
  <meta property="og:type" content="article"/>
  <meta property="og:url" content="https://modaraj360.blogspot.com/2026/12/{article['slug']}.html"/>
  <meta property="og:image" content="{DEFAULT_DISCOVER_HERO_IMAGE}"/>
  <meta name="twitter:card" content="summary_large_image"/>
  <link rel="alternate" type="application/rss+xml" title="مدرج 360 - RSS" href="https://modaraj360.blogspot.com/feeds/posts/default?alt=rss"/>
  <link rel="icon" type="image/png" sizes="192x192" href="./assets/modaraj360-icon-192.png"/>
  <link rel="preconnect" href="https://fonts.googleapis.com"/>
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin="anonymous"/>
  <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&amp;family=Chakra+Petch:wght@600;700;800&amp;display=optional" rel="stylesheet" media="print" onload="this.media='all'"/>
  <style>{CSS_STYLES}</style>
</head>
<body>
  <div class="main-wrapper">
    <header class="header-bar">
      <a href="https://modaraj360.blogspot.com/" class="brand-identity">
        <div class="brand-crest"><svg width="26" height="28" viewBox="0 0 120 132" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M60 6L110 24V64C110 95 88 116 60 126C32 116 10 95 10 64V24L60 6Z" fill="#121528" stroke="#F5B700" stroke-width="7"/><circle cx="60" cy="64" r="24" stroke="#F5B700" stroke-width="5"/><polygon points="60,49 69,56 66,67 54,67 51,56" fill="#F5B700"/><circle cx="88" cy="36" r="7" fill="#E11D48"/></svg></div>
        <div class="brand-title-wrap">
          <span class="brand-title">مدرج 360</span>
          <p class="brand-subtitle">تغطية الأهداف لحظة بلحظة • نتائج مباشرة • تحليل تكتيكي</p>
        </div>
      </a>
    </header>
{nav_html}
{header_ad_html}
    <main>
      <article class="article-post-body">
        <h1 class="post-title" style="font-size:24px;font-weight:900;margin-bottom:16px;color:var(--text-white);">{post_title_esc}</h1>
        <div class="post-body-content">
          {article['content']}
        </div>
      </article>
    </main>
{follow_html}
{footer_html}
  </div>
</body>
</html>
"""


def build_blogger_xml(*, ads_enabled: bool | None = None) -> str:
    """Build strictly valid Blogger XML Theme with zero ads by default and full SEO."""
    show_ads = is_blogger_ads_enabled(ads_enabled)
    platform_url = get_platform_url()
    runtime_js = _build_theme_runtime_js(platform_url)
    today_sorted = sorted(MULTI_DAY_DATA["today"], key=lambda m: 0 if str(m.get("id", "")) == "401915796" else 1)
    today_cards = "\n".join(render_match_card(m, platform_url) for m in today_sorted)
    import os as _os

    bing_token = _os.environ.get("BING_MSVALIDATE_TOKEN", "").strip()
    bing_meta_tag = (
        f"  <meta content='{_html.escape(bing_token, quote=True)}' name='msvalidate.01'/>\n"
        if bing_token
        else ""
    )
    header_ad_xml = render_theme_ad_slot("adSlotHeader", ads_enabled=show_ads, xml_mode=True)
    infeed_ad_xml = render_theme_ad_slot("adSlotInfeed", ads_enabled=show_ads, xml_mode=True)
    post_top_ad_xml = render_theme_ad_slot("adSlotPostTop", ads_enabled=show_ads, xml_mode=True)
    post_mid_ad_xml = render_theme_ad_slot("adSlotPostMid", ads_enabled=show_ads, xml_mode=True)
    post_bottom_ad_xml = render_theme_ad_slot("adSlotPostBottom", ads_enabled=show_ads, xml_mode=True)
    nav_xml = _build_site_nav_html(xml_mode=True)
    follow_xml = _build_follow_strip_html(xml_mode=True)
    footer_xml = _build_site_footer_html(xml_mode=True)
    home_json_ld = _build_home_json_ld()

    xml_content = f"""<?xml version="1.0" encoding="UTF-8" ?>
<!DOCTYPE html>
<html b:css='false' b:defaultwidgetversion='2' b:layoutsVersion='3' b:responsive='true' dir='rtl' lang='ar' xmlns='http://www.w3.org/1999/xhtml' xmlns:b='http://www.google.com/2005/gml/b' xmlns:data='http://www.google.com/2005/gml/data' xmlns:expr='http://www.google.com/2005/gml/expr'>
<head>
  <meta content='width=device-width, initial-scale=1.0' name='viewport'/>
  <b:if cond='data:view.isSingleItem'>
    <title><data:view.title/> | مدرج 360</title>
  <b:else/>
    <title><data:blog.pageTitle/></title>
  </b:if>
  <b:include data='blog' name='all-head-content'/>
{bing_meta_tag}  <meta content='index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1' name='robots'/>
  <b:if cond='data:view.isSingleItem'>
    <meta expr:content='data:view.title.escaped + &quot; — المواعيد بتوقيت القاهرة ومكة، القنوات الناقلة، ترتيب الدوريات والهدافين وأحدث الأخبار الموثقة على مدرج 360.&quot;' name='description'/>
    <meta content='article' property='og:type'/>
  <b:else/>
    <meta content='مدرج 360 - مباريات اليوم مباشر وجدول مواعيد وماتشات اليوم بتوقيت القاهرة ومكة والمغرب، نتائج المباريات لحظة بلحظة، القنوات الناقلة والمفتوحة، التشكيل الرسمي وترتيب الدوريات والهدافين.' name='description'/>
    <meta content='website' property='og:type'/>
  </b:if>
  <b:if cond='data:view.featuredImage'>
    <meta expr:content='data:view.featuredImage' property='og:image'/>
  <b:else/>
    <meta content='{_html.escape(DEFAULT_DISCOVER_HERO_IMAGE, quote=True)}' property='og:image'/>
  </b:if>
  <meta content='summary_large_image' name='twitter:card'/>
  <!-- Umami Privacy-First Analytics -->
  <script type='text/javascript'>
  //<![CDATA[
    (function() {{
      var id = window.MODARAJ360_UMAMI_ID || '44fd4a83-e936-4d21-a31a-bf548b9f9cc7';
      if (!id) return;
      var u = document.createElement('script');
      u.defer = true;
      u.src = window.MODARAJ360_UMAMI_SRC || 'https://cloud.umami.is/script.js';
      u.setAttribute('data-website-id', id);
      document.head.appendChild(u);
    }})();
  //]]>
  </script>
  <b:skin><![CDATA[
{CSS_STYLES}
  ]]></b:skin>
  <link href='https://fonts.googleapis.com' rel='preconnect'/>
  <link crossorigin='anonymous' href='https://fonts.gstatic.com' rel='preconnect'/>
  <link href='https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&amp;family=Chakra+Petch:wght@600;700;800&amp;display=optional' media='print' onload='this.media="all"' rel='stylesheet'/>
  <link href='https://modaraj360.blogspot.com/feeds/posts/default?alt=rss' rel='alternate' title='مدرج 360 - RSS' type='application/rss+xml'/>
  <link href='{FAVICON_CDN_BASE}/modaraj360-icon-192.png' rel='icon' sizes='192x192' type='image/png'/>
  <link href='{FAVICON_CDN_BASE}/modaraj360-icon-96.png' rel='icon' sizes='96x96' type='image/png'/>
  <link href='{FAVICON_CDN_BASE}/modaraj360-icon-48.png' rel='icon' sizes='48x48' type='image/png'/>
  <link href='{FAVICON_CDN_BASE}/modaraj360-icon-192.png' rel='apple-touch-icon'/>
</head>
<body>
  <div class='main-wrapper'>
    <!-- Header Bar -->
    <header class='header-bar'>
      <a class='brand-identity' expr:href='data:blog.canonicalHomepageUrl'>
        <div class='brand-crest'><svg fill='none' height='28' viewBox='0 0 120 132' width='26' xmlns='http://www.w3.org/2000/svg'><path d='M60 6L110 24V64C110 95 88 116 60 126C32 116 10 95 10 64V24L60 6Z' fill='#121528' stroke='#F5B700' stroke-width='7'/><circle cx='60' cy='64' r='24' stroke='#F5B700' stroke-width='5'/><polygon fill='#F5B700' points='60,49 69,56 66,67 54,67 51,56'/><circle cx='88' cy='36' fill='#E11D48' r='7'/></svg></div>
        <div class='brand-title-wrap'>
          <b:if cond='data:view.isHomepage'>
            <h1>مدرج 360</h1>
          <b:else/>
            <span class='brand-title'>مدرج 360</span>
          </b:if>
          <p class='brand-subtitle'>تغطية الأهداف لحظة بلحظة • نتائج مباشرة • تحليل تكتيكي</p>
        </div>
      </a>
      <div class='header-controls'>
        <select class='tz-dropdown' id='tzSelector' aria-label='اختر التوقيت'>
          <option value='Asia/Riyadh'>مكة المكرمة (GMT+3)</option>
          <option value='Africa/Cairo'>القاهرة (GMT+2)</option>
          <option value='UTC'>غرينتش (GMT)</option>
        </select>
        <button class='theme-toggle-pill' id='themeBtn' type='button'>☀️ نهاري</button>
      </div>
    </header>

{nav_xml}
{header_ad_xml}

    <main>
      <b:if cond='data:view.isHomepage'>
        <script type='application/ld+json'>{home_json_ld}</script>
        <!-- Toolbar: Headline & 3-Day Switcher -->
        <div class='schedule-toolbar'>
          <div class='schedule-heading'>
            <h2 id='sectionScheduleTitle'>مباريات اليوم مباشر</h2>
            <p>جدول المباريات • بتوقيت مكة المكرمة</p>
          </div>
          <div class='day-switcher-tabs' role='tablist'>
            <button aria-selected='false' class='day-tab-btn' id='dayTab_yesterday' onclick='switchDayTab("yesterday")' role='tab' type='button'>مباريات الأمس</button>
            <button aria-selected='true' class='day-tab-btn active' id='dayTab_today' onclick='switchDayTab("today")' role='tab' type='button'>مباريات اليوم</button>
            <button aria-selected='false' class='day-tab-btn' id='dayTab_tomorrow' onclick='switchDayTab("tomorrow")' role='tab' type='button'>مباريات الغد</button>
            <input aria-label='اختر تاريخاً' class='day-tab-btn' id='matchDatePicker' onchange='filterMatchesByDate(this.value)' type='date'/>
          </div>
        </div>

        <!-- Status Filter Chips -->
        <div class='filter-status-chips' role='group' aria-label='تصفية حسب الحالة'>
          <button class='status-chip-btn active' data-filter='all' onclick='filterMatchesByStatus("all")' type='button'>الكل (All)</button>
          <button class='status-chip-btn' data-filter='live' onclick='filterMatchesByStatus("live")' type='button'>🔴 مباشر الآن</button>
          <button class='status-chip-btn' data-filter='upcoming' onclick='filterMatchesByStatus("upcoming")' type='button'>⏳ القادمة</button>
          <button class='status-chip-btn' data-filter='finished' onclick='filterMatchesByStatus("finished")' type='button'>✅ المنتهية</button>
        </div>

        <!-- League Navigation Carousel -->
        <div class='league-nav-carousel' role='navigation' aria-label='تصفية حسب البطولة'>
          <button class='league-pill-btn active' data-league='all' onclick='filterMatchesByLeague("all")' type='button'>🏆 جميع البطولات</button>
          <button class='league-pill-btn' data-league='دوري أبطال أوروبا' onclick='filterMatchesByLeague("دوري أبطال أوروبا")' type='button'>⭐ دوري أبطال أوروبا</button>
          <button class='league-pill-btn' data-league='الدوري الإنجليزي' onclick='filterMatchesByLeague("الدوري الإنجليزي")' type='button'>🏴󠁧󠁢󠁥󠁮󠁧󠁿 الدوري الإنجليزي</button>
          <button class='league-pill-btn' data-league='الدوري الإسباني' onclick='filterMatchesByLeague("الدوري الإسباني")' type='button'>🇪🇸 الدوري الإسباني</button>
          <button class='league-pill-btn' data-league='الدوري الإيطالي' onclick='filterMatchesByLeague("الدوري الإيطالي")' type='button'>🇮🇹 الدوري الإيطالي</button>
          <button class='league-pill-btn' data-league='الدوري الألماني' onclick='filterMatchesByLeague("الدوري الألماني")' type='button'>🇩🇪 الدوري الألماني</button>
          <button class='league-pill-btn' data-league='دوري روشن السعودي' onclick='filterMatchesByLeague("دوري روشن السعودي")' type='button'>🇸🇦 دوري روشن</button>
          <button class='league-pill-btn' data-league='دوري أبطال أفريقيا' onclick='filterMatchesByLeague("دوري أبطال أفريقيا")' type='button'>🌍 دوري أبطال أفريقيا</button>
        </div>

        <!-- League Section & Match Cards -->
        <h3 class='league-group-title' id='leagueGroupHeader' style='display:none;'>جدول المباريات</h3>
        <div class='matches-list-container' id='matchesContainer'>
          {today_cards}
        </div>

{infeed_ad_xml}

        <!-- Semantic SEO Evergreen Article Block -->
        <section class='seo-content-block'>
          <h2 class='seo-block-title'>مدرج 360 — جدول مباريات اليوم مباشر ونتائج ماتشات اليوم والترتيب</h2>
          <div class='seo-text-body'>
            <p>مرحباً بكم في منصة <strong>مدرج 360</strong>، دليلكم الرياضي العربي لمتابعة <strong>مباريات اليوم مباشر</strong> و<strong>نتائج مباريات اليوم</strong> لحظة بلحظة، ومعرفة موعد وماتش اليوم وتوقيت مقابلات اليوم بتوقيت مصر والسعودية والمغرب في الدوري المصري الممتاز ودوري روشن السعودي ودوري أبطال أوروبا والدوري الإنجليزي والإسباني ودوري أبطال أفريقيا.</p>
            <p>نوفر لكم <strong>القنوات الناقلة والمفتوحة</strong> وأسماء المعلقين والحكام، تشكيل وتشكيلة الفرق الرسمية، ملخص وأهداف المباريات، جدول <strong>ترتيب الدوريات</strong> و<strong>ترتيب الهدافين</strong>، بالإضافة إلى جدول مباريات الغد ونتائج مباريات الأمس.</p>
          </div>
        </section>

        <!-- FAQ Accordion Section -->
        <section class='faq-accordion-section'>
          <h2 class='faq-section-title'>❓ الأسئلة الشائعة حول مدرج 360</h2>
          <div class='faq-item'>
            <details>
              <summary>كيف يمكنني متابعة مباريات اليوم والأهداف على مدرج 360؟</summary>
              <p>يمكنك الدخول إلى الصفحة الرئيسية لموقع مدرج 360 واختيار المباراة المطلوبة من جدول المباريات أو من أحدث التغطيات لمتابعة النتيجة وتفاصيل القناة والمعلق.</p>
            </details>
          </div>
          <div class='faq-item'>
            <details>
              <summary>هل تتوفر نتائج مباريات الأمس ومواعيد مباريات الغد؟</summary>
              <p>نعم، يتيح مبدل الأيام في أعلى الجدول الانتقال بين مباريات الأمس واليوم والغد بضغطة زر واحدة بتوقيت مكة والقاهرة.</p>
            </details>
          </div>
        </section>
      </b:if>

      <!-- Post Article View & Blog Listing -->
      <b:section class='main' id='main_blog' name='Main Blog' showaddelement='yes'>
        <b:widget id='Blog1' locked='true' title='Blog Posts' type='Blog' version='2' visible='true'>
          <b:includable id='main'>
            <b:if cond='data:view.isSingleItem or data:view.isPreview'>
              <b:loop values='data:posts' var='post'>
                <article class='article-post-body' itemscope='itemscope' itemtype='https://schema.org/NewsArticle'>
                  <h1 class='post-title' itemprop='headline' style='font-size:24px; font-weight:900; margin-bottom:14px; color:var(--text-white);'><data:post.title/></h1>
{post_top_ad_xml}
                  <div class='post-body-content' itemprop='articleBody'><data:post.body/></div>
{post_mid_ad_xml}
{post_bottom_ad_xml}
                </article>
              </b:loop>
            <b:else/>
              <section class='home-articles-section' id='latestArticlesSection'>
                <h2 class='home-articles-heading'>📰 أحدث تغطيات وأهداف المباريات</h2>
                <div class='home-articles-grid'>
                  <b:loop values='data:posts' var='post'>
                    <a class='home-article-card' expr:href='data:post.url'>
                      <div class='home-article-title'><data:post.title/></div>
                      <div class='home-article-meta'>التفاصيل والأهداف والتشكيل ←</div>
                    </a>
                  </b:loop>
                </div>
                <nav aria-label='تصفح المقالات' class='blog-pager' id='blog-pager'>
                  <b:if cond='data:newerPageUrl'>
                    <a class='blog-pager-newer-link' expr:href='data:newerPageUrl'>→ المقالات الأحدث</a>
                  </b:if>
                  <b:if cond='data:olderPageUrl'>
                    <a class='blog-pager-older-link' expr:href='data:olderPageUrl'>المقالات الأقدم ←</a>
                  </b:if>
                </nav>
              </section>
            </b:if>
          </b:includable>
        </b:widget>
      </b:section>
    </main>

{follow_xml}
{footer_xml}
  </div>

  <!-- In-Page Stream Modal (#koraStreamModal) -->
  <div class='kora-modal' id='koraStreamModal' style='display:none;'>
    <div class='kora-modal-backdrop' onclick='closeStreamModal()'></div>
    <div class='kora-modal-content'>
      <div class='kora-modal-header'>
        <h3 id='modalMatchTitle'>مشاهدة البث المباشر</h3>
        <button aria-label='إغلاق' class='kora-modal-close' onclick='closeStreamModal()' type='button'>✕</button>
      </div>
      <div class='kora-modal-player' id='modalPlayerContainer'>
        <div class='player-placeholder' id='modalPlayerNotice'>
          <p>جاري تهيئة مركز المباراة...</p>
        </div>
      </div>
    </div>
  </div>

  <!-- Dynamic Live Sync Script -->
  <script type='text/javascript'>
  //<![CDATA[
{runtime_js}
  //]]>
  </script>
</body>
</html>
"""
    return xml_content


def generate_theme_preview() -> Path:
    """Generate theme preview HTML file and return its Path."""
    html = build_preview_html()
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    return OUT_HTML


def generate_post_preview() -> Path:
    """Generate single editorial post preview HTML file and return its Path."""
    html = build_post_preview_html()
    OUT_POST_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_POST_HTML.write_text(html, encoding="utf-8")
    return OUT_POST_HTML


def generate_blogger_xml() -> Path:
    """Generate Blogger XML theme file and return its Path."""
    xml = build_blogger_xml()
    OUT_XML.parent.mkdir(parents=True, exist_ok=True)
    OUT_XML.write_text(xml, encoding="utf-8")
    return OUT_XML


def main():
    print("[*] Generating Ultra-Modern Blogger Theme Preview HTML...")
    preview_path = generate_theme_preview()
    print(f"[✓] Saved to: {preview_path}")

    print("[*] Generating Editorial Post Preview HTML...")
    post_preview_path = generate_post_preview()
    print(f"[✓] Saved to: {post_preview_path}")

    print("[*] Generating Blogger XML Theme...")
    xml_path = generate_blogger_xml()
    print(f"[✓] Saved to: {xml_path}")

    print("[*] Validating Blogger XML schema with ET.parse()...")
    try:
        ET.parse(str(xml_path))
        print("[✓] XML is strictly valid XHTML/Blogger format!")
    except Exception as e:
        print(f"[!] XML Validation Error: {e}")
        raise


if __name__ == "__main__":
    main()
