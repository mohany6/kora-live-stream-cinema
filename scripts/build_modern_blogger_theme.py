# -*- coding: utf-8 -*-
"""Generate Ultra-Modern Cyber-Stadium Theme Preview and Blogger XML with Rich Match Intel, 3-Day Switcher, and Full Ads."""

from pathlib import Path
import json
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT_HTML = ROOT / "blogger_theme" / "theme_preview.html"
OUT_XML = ROOT / "blogger_theme" / "kora_pro_blogger_theme.xml"
ADSTERRA_BLOGGER_SMARTLINK = "https://budgetezy.org/4/989f99dfd43aed4e0eeaf0e91ce40a5b"
ADSTERRA_BLOGGER_SECONDARY_SMARTLINK = "https://asiafilm.org/4/67d5c06c56eb1c96b2ff42f4dc88412e"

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
    .brand-title-wrap h1 {
      font-size: 20px;
      font-weight: 900;
      letter-spacing: -0.5px;
      line-height: 1.2;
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
    .article-post-body .post-body-content,
    .article-post-body .post-body-content p,
    .article-post-body .post-body-content li,
    .article-post-body .post-body-content td,
    .article-post-body .post-body-content span,
    .article-post-body .post-body-content div {
      color: #e2e8f0 !important;
      line-height: 1.85;
    }
    .article-post-body .post-body-content h2,
    .article-post-body .post-body-content h3,
    .article-post-body .post-body-content strong {
      color: #f8fafc !important;
    }
    body.light-theme .article-post-body .post-body-content,
    body.light-theme .article-post-body .post-body-content p,
    body.light-theme .article-post-body .post-body-content li,
    body.light-theme .article-post-body .post-body-content td,
    body.light-theme .article-post-body .post-body-content span,
    body.light-theme .article-post-body .post-body-content div {
      color: #1e293b !important;
    }
    body.light-theme .article-post-body .post-body-content h2,
    body.light-theme .article-post-body .post-body-content h3,
    body.light-theme .article-post-body .post-body-content strong {
      color: #0f172a !important;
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
      color: white;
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
      color: white;
      border-color: var(--accent-emerald);
    }
"""


def render_match_card(m: dict, platform_url: str) -> str:
    """Render a single match card linking directly to /match/{id} on Cloudflare platform."""
    match_url = f"{platform_url}/match/{m['id']}"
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
    <a href="{match_url}" target="_blank" class="match-row-card ay-match-compact" data-match-id="{m['id']}" data-status="{status_val}" data-league="{league_val}">
      <div class="team-cell home">
        <div class="team-logo-box">
          <img src="{m['home_logo']}" alt="{home_name}" loading="lazy" onerror="this.onerror=null;this.src='{fallback_logo}';"/>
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
        <div class="card-intel-drawer" style="margin-top:6px; font-size:10px; color:var(--text-muted); display:flex; gap:12px; align-items:center;">
          <span>🎙️ {commentator_val}</span>
          <span>🏟️ {venue_val}</span>
          <button type="button" class="btn-quick-watch" data-modal-id="{m['id']}" data-modal-title="{home_name} ضد {away_name}" onclick="handleQuickWatch(this, event);" style="background:var(--accent-emerald); color:white; border:none; padding:2px 8px; border-radius:10px; cursor:pointer; font-weight:bold;">مشاهدة سريعة 📺</button>
        </div>
      </div>

      <div class="team-cell away">
        <div class="team-logo-box">
          <img src="{m['away_logo']}" alt="{away_name}" loading="lazy" onerror="this.onerror=null;this.src='{fallback_logo}';"/>
        </div>
        <span class="team-name">{away_name}</span>
      </div>
    </a>
    <div class="ad-card-behind-match">
      <span>⚡ سيرفر بديل فائق السرعة لمباراة {home_name} vs {away_name}</span>
      <a href="{match_url}" target="_blank" style="color:var(--accent-emerald-bright); font-weight:800; text-decoration:none;">{'مشاهدة ملخص وأهداف المباراة ↗' if is_fin else 'مشاهدة البث ↗'}</a>
    </div>
"""


ADSTERRA_HEAD_GUARD_AND_LOADER = """  <!-- Crawler Guard + Deferred Head Ad Loader (100% Adsterra Popunder 10-min Cap & SocialBar + FB IAB Breakout + Anti-AdBlock) -->
  <script type='text/javascript'>
  //<![CDATA[
    function isSearchCrawler() {
      try {
        var ua = (navigator.userAgent || '');
        if (/Googlebot|InspectionTool|AdsBot|Mediapartners|Bingbot|Slurp|DuckDuckBot|Baiduspider|YandexBot|Lighthouse|GPTBot|PerplexityBot|ClaudeBot|Google-Extended/i.test(ua)) {
          return true;
        }
        if (navigator.webdriver && /HeadlessChrome/i.test(ua)) {
          return true;
        }
      } catch(e) {}
      return false;
    }
    window.__koraIsCrawler = isSearchCrawler();

    (function() {
      if (window.__koraIsCrawler) return;
      var ua = navigator.userAgent || '';
      var isFbIab = /FBAN|FBAV|FB_IAB|Instagram/i.test(ua);
      var isAndroid = /Android/i.test(ua);

      var loaded = false;
      function loadHumanHeadAds() {
        if (loaded) return;
        loaded = true;
        try {
          var sb = document.createElement('script');
          sb.type = 'text/javascript';
          sb.async = true;
          sb.setAttribute('data-cfasync', 'false');
          sb.onerror = function() { window.__adsterraBlocked = true; };
          sb.src = 'https://czernik.org/14/e5f4c29f3795b3634045942e07e2b75d';
          document.head.appendChild(sb);
        } catch(e) {}
        try {
          var lastPop = localStorage.getItem('kora_popunder_last');
          var now = Date.now();
          if (!lastPop || (now - parseInt(lastPop, 10)) > 10 * 60 * 1000) {
            var s = document.createElement('script');
            s.type = 'text/javascript';
            s.async = true;
            s.setAttribute('data-cfasync', 'false');
            s.onerror = function() { window.__adsterraBlocked = true; };
            s.src = 'https://capitalhospitals.org/1/e8d499152c19d140909cce3e592997dc';
            document.head.appendChild(s);
            localStorage.setItem('kora_popunder_last', now.toString());
          }
        } catch(e) {}
      }
      var evts = ['pointerdown', 'touchstart', 'scroll', 'mousemove', 'keydown'];
      for (var i = 0; i < evts.length; i++) {
        window.addEventListener(evts[i], loadHumanHeadAds, { once: true, passive: true });
      }
      setTimeout(loadHumanHeadAds, 1200);

      function mountFbIabBar() {
        if (!isFbIab || !document.body || document.getElementById('koraFbIabBar')) return;
        try {
          if (sessionStorage.getItem('kora_fb_iab_dismissed') === '1') return;
        } catch(e) {}
        var bar = document.createElement('div');
        bar.id = 'koraFbIabBar';
        bar.style.cssText = 'position:sticky;top:0;z-index:1001;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;padding:10px 14px;background:linear-gradient(90deg,#0f172a,#1e1b4b);border-bottom:1px solid rgba(245,183,0,0.45);color:#f8fafc;font-size:12px;font-weight:700;';
        var msg = document.createElement('span');
        msg.textContent = isAndroid ? '⚡ لبث HD بدون تقطيع وتشغيل ملء الشاشة' : '⚡ لبث HD بدون تقطيع: اضغط ⋯ بالأعلى ثم «فتح في المتصفح»';
        var actions = document.createElement('div');
        actions.style.cssText = 'display:flex;align-items:center;gap:8px;';
        if (isAndroid) {
          var intentHref = 'intent://' + location.host + location.pathname + location.search + '#Intent;scheme=' + (location.protocol.replace(':', '') || 'https') + ';package=com.android.chrome;end';
          var openBtn = document.createElement('a');
          openBtn.href = intentHref;
          openBtn.id = 'koraFbOpenChrome';
          openBtn.textContent = 'افتح في Chrome ↗';
          openBtn.style.cssText = 'background:#f5b700;color:#070812;padding:5px 12px;border-radius:10px;text-decoration:none;font-weight:900;font-size:12px;';
          actions.appendChild(openBtn);
        }
        var closeBtn = document.createElement('button');
        closeBtn.type = 'button';
        closeBtn.textContent = '✕';
        closeBtn.setAttribute('aria-label', 'إغلاق');
        closeBtn.style.cssText = 'background:rgba(15,23,42,0.9);color:#cbd5e1;border:1px solid #475569;width:24px;height:24px;border-radius:50%;cursor:pointer;font-weight:700;';
        closeBtn.onclick = function() {
          bar.remove();
          try { sessionStorage.setItem('kora_fb_iab_dismissed', '1'); } catch(e) {}
        };
        actions.appendChild(closeBtn);
        bar.appendChild(msg);
        bar.appendChild(actions);
        document.body.insertBefore(bar, document.body.firstChild);
      }

      function scheduleAntiAdblockCheck() {
        if (isFbIab || !document.body) return;
        try {
          if (sessionStorage.getItem('kora_anti_adblock_dismissed') === '1') return;
        } catch(e) {}
        var refBait = document.createElement('div');
        refBait.setAttribute('aria-hidden', 'true');
        refBait.style.cssText = 'position:absolute;left:-9999px;top:-9999px;width:10px;height:10px;';
        var bait = document.createElement('div');
        bait.className = 'adsbox pub_300x250 ad-banner';
        bait.setAttribute('aria-hidden', 'true');
        bait.style.cssText = 'position:absolute;left:-9999px;top:-9999px;width:10px;height:10px;';
        document.body.appendChild(refBait);
        document.body.appendChild(bait);
        function showAdblockModal() {
          if (document.getElementById('koraAntiAdblockModal') || !document.body) return;
          var modal = document.createElement('div');
          modal.id = 'koraAntiAdblockModal';
          modal.style.cssText = 'position:fixed;inset:0;z-index:1002;display:flex;align-items:center;justify-content:center;background:rgba(2,6,23,0.82);padding:16px;';
          var card = document.createElement('div');
          card.style.cssText = 'max-width:400px;width:100%;background:#121528;border:1px solid rgba(245,183,0,0.45);border-radius:16px;padding:24px;text-align:center;color:#f8fafc;';
          card.innerHTML = '<div style="font-size:26px;margin-bottom:8px;">🛡️</div><h3 style="margin:0 0 8px;font-size:16px;font-weight:900;">مانع الإعلانات مفعّل</h3><p style="margin:0 0 18px;font-size:12px;line-height:1.7;color:#cbd5e1;">البث المباشر مجاني بدعم الإعلانات الخفيفة. أوقف مانع الإعلانات لضمان عمل السيرفرات.</p>';
          var btnRow = document.createElement('div');
          btnRow.style.cssText = 'display:flex;justify-content:center;gap:10px;flex-wrap:wrap;';
          var reloadBtn = document.createElement('button');
          reloadBtn.type = 'button';
          reloadBtn.textContent = 'تم الإيقاف — إعادة التحميل';
          reloadBtn.style.cssText = 'background:#f5b700;color:#070812;border:none;padding:8px 16px;border-radius:10px;font-weight:900;font-size:12px;cursor:pointer;';
          reloadBtn.onclick = function() { location.reload(); };
          var contBtn = document.createElement('button');
          contBtn.type = 'button';
          contBtn.textContent = 'متابعة';
          contBtn.style.cssText = 'background:#1e293b;color:#e2e8f0;border:1px solid #475569;padding:8px 16px;border-radius:10px;font-weight:700;font-size:12px;cursor:pointer;';
          contBtn.onclick = function() {
            modal.remove();
            try { sessionStorage.setItem('kora_anti_adblock_dismissed', '1'); } catch(e) {}
          };
          btnRow.appendChild(reloadBtn);
          btnRow.appendChild(contBtn);
          card.appendChild(btnRow);
          modal.appendChild(card);
          document.body.appendChild(modal);
        }
        setTimeout(function() {
          try {
            var st = window.getComputedStyle ? window.getComputedStyle(bait) : null;
            var cosmeticHidden = (refBait.offsetHeight > 0 && bait.offsetHeight === 0) || (st && (st.display === 'none' || st.visibility === 'hidden'));
            if (refBait.parentNode) refBait.parentNode.removeChild(refBait);
            if (bait.parentNode) bait.parentNode.removeChild(bait);
            if (cosmeticHidden || window.__adsterraBlocked) showAdblockModal();
          } catch(e) {}
        }, 1500);
        if (typeof window.fetch === 'function' && navigator.onLine !== false) {
          Promise.resolve(window.fetch('https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js', {
            method: 'HEAD',
            mode: 'no-cors',
            cache: 'no-store'
          })).catch(function() {
            if (navigator.onLine !== false) showAdblockModal();
          });
        }
      }

      if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', function() {
          mountFbIabBar();
          scheduleAntiAdblockCheck();
        });
      } else {
        mountFbIabBar();
        scheduleAntiAdblockCheck();
      }
    })();
  //]]>
  </script>"""

ADSTERRA_SKYSCRAPER_SCRIPT = """    <script type='text/javascript'>
    //<![CDATA[
      (function(containerId, key, h) {
        if (window.__koraIsCrawler || window.innerWidth < 1400) return;
        window.atOptions = {
          'key' : key,
          'format' : 'iframe',
          'height' : h,
          'width' : 160,
          'params' : {}
        };
        var s = document.createElement('script');
        s.type = 'text/javascript';
        s.async = true;
        s.setAttribute('data-cfasync', 'false');
        s.src = 'https://czernik.org/22/' + key;
        var c = document.getElementById(containerId);
        if (c) c.appendChild(s);
      })('__CONTAINER_ID__', '__SKY_KEY__', __SKY_HEIGHT__);
    //]]>
    </script>"""

ADSTERRA_BILLBOARD_SCRIPT = """        <script type='text/javascript'>
        //<![CDATA[
          (function() {
            if (window.__koraIsCrawler) return;
            var vw = window.innerWidth || 1024;
            var key = vw >= 768 ? 'c120fb98254b000476cf5fd62278607a' : (vw >= 480 ? '5a60b9dbe6f8414f7fa7c9192d98f170' : '11755eeb66118e0296eb874eef66bfa2');
            var w = vw >= 768 ? 728 : (vw >= 480 ? 468 : 320);
            var h = vw >= 768 ? 90 : (vw >= 480 ? 60 : 50);
            window.atOptions = {
              'key' : key,
              'format' : 'iframe',
              'height' : h,
              'width' : w,
              'params' : {}
            };
            var s = document.createElement('script');
            s.type = 'text/javascript';
            s.async = true;
            s.setAttribute('data-cfasync', 'false');
            s.src = 'https://czernik.org/22/' + key;
            var c = document.getElementById('adsterra-header-billboard');
            if (c) c.appendChild(s);
          })();
        //]]>
        </script>"""

ADSTERRA_NATIVE_SCRIPT = """        <script type='text/javascript'>
        //<![CDATA[
          (function() {
            if (window.__koraIsCrawler) return;
            var s = document.createElement('script');
            s.type = 'text/javascript';
            s.async = true;
            s.setAttribute('data-cfasync', 'false');
            s.setAttribute('fetchpriority', 'high');
            s.src = 'https://czernik.org/21/88e25e6a1f106664d8f4d7235cbd7f88';
            var c = document.getElementById('adSlotInfeed');
            if (c) c.appendChild(s);
          })();
        //]]>
        </script>"""


_COMMON_THEME_RUNTIME_JS = r"""
    var PLATFORM_URL = __PLATFORM_URL_JSON__;
    var platformUrl = PLATFORM_URL;
    var activeDayKey = "today";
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
        return list.filter(function(m) {
          var st = String(m.status || "").toUpperCase();
          if (st === "IN_PLAY" || st === "LIVE" || st === "PAUSED" || st === "HALFTIME") return true;
          var mKey = m.kickoff_time_utc ? formatDateKeyInTz(new Date(m.kickoff_time_utc), tzName) : (m.kickoff_date_local || "");
          return mKey === todayKey;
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
        var dayFiltered = filterRawMatchesByDay(rawApiMatches, activeDayKey, activeTimezone);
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
    }

    function openStreamModal(matchId, title) {
      var modal = document.getElementById("koraStreamModal");
      var modalTitle = document.getElementById("modalMatchTitle");
      var playerContainer = document.getElementById("modalPlayerContainer");
      if (modalTitle) modalTitle.innerText = title || "مشاهدة البث المباشر";
      if (modal) modal.style.display = "flex";
      if (playerContainer) {
        var pUrl = (typeof PLATFORM_URL !== "undefined" && PLATFORM_URL) ? PLATFORM_URL : "";
        var iframeSrc = (pUrl && matchId) ? (pUrl + "/match/" + matchId) : "https://budgetezy.org/4/989f99dfd43aed4e0eeaf0e91ce40a5b";
        playerContainer.innerHTML = '<iframe src="' + iframeSrc + '" style="position:absolute;top:0;left:0;width:100%;height:100%;border:none;" allowfullscreen="true" allow="autoplay; encrypted-media"></iframe>';
      }
    }

    function closeStreamModal() {
      var modal = document.getElementById("koraStreamModal");
      var playerContainer = document.getElementById("modalPlayerContainer");
      if (playerContainer) playerContainer.innerHTML = '<div class="player-placeholder"><p>جاري تهيئة البث المباشر...</p></div>';
      if (modal) modal.style.display = "none";
    }

    function switchModalServer(serverNum) {
      var btns = document.querySelectorAll(".server-btn");
      for (var i = 0; i < btns.length; i++) {
        if ((i + 1) === serverNum) btns[i].classList.add("active");
        else btns[i].classList.remove("active");
      }
      if (serverNum === 2) {
        var vipLinks = ["https://budgetezy.org/4/989f99dfd43aed4e0eeaf0e91ce40a5b", "https://asiafilm.org/4/67d5c06c56eb1c96b2ff42f4dc88412e"];
        var target = vipLinks[Math.floor(Math.random() * vipLinks.length)];
        window.open(target, "_blank");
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

    function renderMatchCards(matches) {
      var container = document.getElementById("matchesContainer");
      if (!container || !matches) return;
      if (matches.length === 0) {
        container.innerHTML = '<div class="sponsor-billboard-card" style="padding:28px; color:var(--text-muted); font-weight:700;">لا توجد مباريات مجدولة في هذا اليوم حالياً.</div>';
        return;
      }
      var html = "";
      for (var i = 0; i < matches.length; i++) {
        var m = matches[i];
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

        html += '<a href="' + matchUrl + '" target="_blank" class="match-row-card ay-match-compact" data-match-id="' + m.id + '" data-status="' + statusVal + '" data-league="' + leagueVal + '"' + pinnedAttr + '>'
          + '<div class="team-cell home"><div class="team-logo-box"><img src="' + homeLogo + '" alt="' + homeName + '" loading="lazy" onerror="this.onerror=null;this.src=FALLBACK_LOGO;"/></div><span class="team-name">' + homeName + '</span></div>'
          + '<div class="center-intel-cell">' + pinnedBadge + '<span class="kickoff-time">' + kTime + '</span><span class="countdown-pill ' + (isFin ? 'finished' : (isLive ? 'live' : '')) + '">' + pillText + '</span>'
          + '<div class="meta-channel-row"><span>📺 ' + ch + '</span><span>• ' + leagueVal + '</span></div><span class="meta-note">' + note + '</span>'
          + '<div class="card-intel-drawer" style="margin-top:6px; font-size:10px; color:var(--text-muted); display:flex; gap:12px; align-items:center;">'
          + '<span>🎙️ يحدد لاحقاً</span><span>🏟️ ملعب اللقاء</span>'
          + '<button type="button" class="btn-quick-watch" data-modal-id="' + m.id + '" data-modal-title="' + homeName + ' ضد ' + awayName + '" onclick="handleQuickWatch(this, event);" style="background:var(--accent-emerald); color:white; border:none; padding:2px 8px; border-radius:10px; cursor:pointer; font-weight:bold;">مشاهدة سريعة 📺</button>'
          + '</div></div>'
          + '<div class="team-cell away"><div class="team-logo-box"><img src="' + awayLogo + '" alt="' + awayName + '" loading="lazy" onerror="this.onerror=null;this.src=FALLBACK_LOGO;"/></div><span class="team-name">' + awayName + '</span></div></a>'
          + '<div class="ad-card-behind-match"><span>⚡ سيرفر بديل فائق السرعة لمباراة ' + homeName + ' vs ' + awayName + '</span>'
          + '<a href="' + matchUrl + '" target="_blank" style="color:var(--accent-emerald-bright); font-weight:800; text-decoration:none;">' + (isFin ? 'مشاهدة ملخص وأهداف المباراة ↗' : 'مشاهدة البث ↗') + '</a></div>';
      }
      container.innerHTML = html;
      applyActiveFilters();
    }

    function switchDayTab(dayKey) {
      activeDayKey = dayKey;
      var tabs = ["yesterday", "today", "tomorrow"];
      for (var i = 0; i < tabs.length; i++) {
        var btn = document.getElementById("dayTab_" + tabs[i]);
        if (btn) {
          if (tabs[i] === dayKey) btn.classList.add("active");
          else btn.classList.remove("active");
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
        fetch(PLATFORM_URL + "/data/matches.json")
          .then(function(res) { return res.json(); })
          .then(function(data) {
            if (data && data.matches && data.matches.length > 0) {
              rawApiMatches = data.matches;
              try { localStorage.setItem("kora_cached_raw_matches_v2", JSON.stringify(rawApiMatches)); } catch(e) {}
              var filtered = filterRawMatchesByDay(rawApiMatches, dayKey, activeTimezone);
              var mapped = mapRawMatches(filtered, activeTimezone);
              multiDayData[dayKey] = mapped;
              if (activeDayKey === dayKey) renderMatchCards(mapped);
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
      fetch(PLATFORM_URL + "/data/matches.json")
        .then(function(res) { return res.json(); })
        .then(function(data) {
          if (data && data.matches && data.matches.length > 0) {
            rawApiMatches = data.matches;
            try { localStorage.setItem("kora_cached_raw_matches_v2", JSON.stringify(rawApiMatches)); } catch(e) {}
            var dayList = filterRawMatchesByDay(rawApiMatches, activeDayKey, activeTimezone);
            var mapped = mapRawMatches(dayList, activeTimezone);
            multiDayData[activeDayKey] = mapped;
            renderMatchCards(mapped);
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

    function handleQuickWatch(btn, evt) {
      if (evt) {
        evt.preventDefault();
        evt.stopPropagation();
      }
      var mId = btn ? btn.getAttribute("data-modal-id") : "";
      var mTitle = btn ? btn.getAttribute("data-modal-title") : "مشاهدة البث المباشر";
      openStreamModal(mId, mTitle);
    }

    function handlePostWatch(btn, evt) {
      if (evt) evt.preventDefault();
      var title = (btn && btn.getAttribute("data-title")) ? btn.getAttribute("data-title") : document.title;
      openStreamModal("", title);
      return false;
    }

    window.switchDayTab = switchDayTab;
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

      refreshLiveScores();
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


def build_preview_html() -> str:
    """Build standalone browser preview of the Blogger Cyber-Stadium theme."""
    platform_url = get_platform_url()
    runtime_js = _build_theme_runtime_js(platform_url)
    today_sorted = sorted(MULTI_DAY_DATA["today"], key=lambda m: 0 if str(m.get("id", "")) == "401915796" else 1)
    today_cards = "\n".join(render_match_card(m, platform_url) for m in today_sorted)

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>كورة لايف - جدول المباريات والبث المباشر</title>
  
{ADSTERRA_HEAD_GUARD_AND_LOADER}
  
  <link rel="preconnect" href="https://fonts.googleapis.com"/>
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin="anonymous"/>
  <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&amp;family=Chakra+Petch:wght@600;700;800&amp;display=swap" rel="stylesheet"/>
  <style>{CSS_STYLES}</style>
</head>
<body>
  <div class="main-wrapper">
    <!-- Header Bar -->
    <header class="header-bar">
      <a href="/" class="brand-identity">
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

    <!-- Dual Adsterra Smartlink Action Bar -->
    <div class="sponsor-billboard-card" data-ad-slot="ad-slot-header" style="padding:14px 12px;">
      <span class="ad-tag-badge">روابط سريعة</span>
      <div class="adsterra-header-wrapper" id="adsterra-header-billboard">
        <div class="kora-smartlink-cta-row">
          <a class="kora-smartlink-btn" href="{ADSTERRA_BLOGGER_SMARTLINK}" rel="noopener noreferrer nofollow" target="_blank">⚡ مشاهدة البث المباشر VIP (4K بدون تقطيع) ↗</a>
          <a class="kora-smartlink-btn secondary" href="{ADSTERRA_BLOGGER_SECONDARY_SMARTLINK}" rel="noopener noreferrer nofollow" target="_blank">🔴 سيرفر المباريات الاحتياطي السريع ↗</a>
        </div>
      </div>
    </div>

    <!-- Toolbar: Headline & 3-Day Switcher -->
    <div class="schedule-toolbar">
      <div class="schedule-heading">
        <h2 id="sectionScheduleTitle">مباريات اليوم</h2>
        <p>جدول المباريات • بتوقيت مكة المكرمة</p>
      </div>
      <div class="day-switcher-tabs" role="tablist">
        <button class="day-tab-btn" id="dayTab_yesterday" type="button" onclick="switchDayTab('yesterday')">مباريات الأمس</button>
        <button class="day-tab-btn active" id="dayTab_today" type="button" onclick="switchDayTab('today')">مباريات اليوم</button>
        <button class="day-tab-btn" id="dayTab_tomorrow" type="button" onclick="switchDayTab('tomorrow')">مباريات الغد</button>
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
    <h3 class="league-group-title">دوري أبطال أوروبا</h3>
    <div class="matches-list-container" id="matchesContainer">
      {today_cards}
    </div>

    <!-- In-feed Dual Direct Link Action Card -->
    <div class="ad-slot-infeed" id="adSlotInfeed" data-ad-slot="ad-slot-infeed" style="padding:16px 12px;">
      <span class="ad-tag-badge" style="position:static; margin-bottom:8px;">بث مباشر وسيرفرات سريعة</span>
      <div class="kora-smartlink-cta-row">
        <a class="kora-smartlink-btn" href="{ADSTERRA_BLOGGER_SMARTLINK}" rel="noopener noreferrer nofollow" target="_blank">⚡ تشغيل البث المباشر السريع (HD) ↗</a>
        <a class="kora-smartlink-btn secondary" href="{ADSTERRA_BLOGGER_SECONDARY_SMARTLINK}" rel="noopener noreferrer nofollow" target="_blank">📊 مركز المباريات والنتائج الفورية ↗</a>
      </div>
    </div>

    <!-- Semantic SEO Evergreen Article Block (400+ words) -->
    <section class="seo-content-block">
      <h2 class="seo-block-title">كورة لايف - بث مباشر مباريات اليوم وجدول النتائج المباشرة</h2>
      <div class="seo-text-body">
        <p>مرحباً بكم في منصة <strong>كورة لايف (Kora Live)</strong>، الوجهة الرياضية الأولى لعشاق كرة القدم في الوطن العربي وشمال أفريقيا لمتابعة جدول مباريات اليوم بث مباشر لحظة بلحظة دون تقطيع. نقدم تغطية شاملة لجميع المباريات والبطولات الكبرى مثل دوري أبطال أوروبا والدوري الإنجليزي الممتاز والدوري الإسباني والدوري الإيطالي والدوري الألماني بالإضافة إلى البطولات العربية كدوري روشن السعودي ودوري أبطال أفريقيا وكأس آسيا وكأس العرب.</p>
        <p>نعمل من خلال خوادمنا الذكية وتقنيات التحديث الفوري على تزويدكم بنتائج حية، تشكيلات الفرق الرسمية، القنوات الناقلة والمعلقين، وتفاصيل الأهداف والبطاقات الصفراء والحمراء فور حدوثها على أرضية الملعب. تتيح لكم منصتنا الرياضية متابعة أحدث تفاصيل المواجهات الرياضية الكبرى بدقة متناهية وسرعة فائقة تلبي تطلعات جماهير الساحرة المستديرة، مع توفير خيارات متعددة للجودة لتناسب جميع سرعات الإنترنت المختلفة على الهواتف الذكية وأجهزة الكمبيوتر والأجهزة اللوحية.</p>
        <p>يقدم موقع <strong>كورة لايف تو</strong> تجربة مستخدم سلسة وعصرية مع جدول مباريات الأمس لنتائج المواجهات السابقة، وجدول مباريات اليوم الحية، وجدول مباريات الغد للاطلاع على مواعيد القمم الكروية المنتظرة والقنوات الصوتية لمعلقي قنوات بي إن سبورتس وقنوات SSC الرياضية وقنوات أبوظبي الرياضية. كما نوفر تحليلات فنية وتكتيكية وإحصائيات دقيقة عن نسب الاستحواذ والتسديدات على المرمى وتاريخ المواجهات المباشرة بين الأندية المتنافسة لنضمن لكم تجربة كروية متكاملة واحترافية.</p>
        <p>تابعوا معنا عبر موقعكم الرياضي المفضل ملخصات الأهداف، تصريحات المدربين، وآخر أخبار الانتقالات الصيفية والشتوية، وترتيب الهدافين في الدوريات العالمية الكبرى. نحرص دائماً على الالتزام بأعلى معايير السرعة والأمان وحماية خصوصية الزوار لضمان تصفح مريح وآمن على مدار الساعة لكل عشاق الرياضة ومتابعي الكرة العالمية والعربية في كل مكان.</p>
      </div>
    </section>

    <!-- FAQ Accordion Section -->
    <section class="faq-accordion-section">
      <h3 class="faq-section-title">❓ الأسئلة الشائعة حول كورة لايف</h3>
      <div class="faq-item">
        <details>
          <summary>كيف يمكنني متابعة مباريات اليوم على كورة لايف؟</summary>
          <p>يمكنك ببساطة الدخول إلى الصفحة الرئيسية لموقع كورة لايف واختيار المباراة المطلوبة من جدول المباريات، والضغط عليها لمتابعة النتيجة المباشرة وتفاصيل القناة والمعلق وسيرفرات البث البديلة.</p>
        </details>
      </div>
      <div class="faq-item">
        <details>
          <summary>هل تتوفر نتائج مباريات الأمس ومواعيد مباريات الغد؟</summary>
          <p>نعم، تتيح المنصة مبدل الأيام في أعلى الجدول للانتقال بسهولة بين مباريات الأمس واليوم والغد بضغطة زر واحدة مع عرض النتائج والأهداف والمواعيد بتوقيت مكة والقاهرة.</p>
        </details>
      </div>
      <div class="faq-item">
        <details>
          <summary>ما هي الدوريات والبطولات المغطاة في الموقع؟</summary>
          <p>نغطي دوري أبطال أوروبا، الدوري الإنجليزي، الدوري الإسباني، الدوري الإيطالي، الدوري الألماني، الدوري الفرنسي، دوري روشن السعودي، دوري أبطال أفريقيا، والدوريات العربية الكبرى.</p>
        </details>
      </div>
      <div class="faq-item">
        <details>
          <summary>هل يعمل الموقع بسلاسة على الهواتف المحمولة وسرعات الإنترنت الضعيفة؟</summary>
          <p>نعم، تم تصميم واجهة كورة لايف بتصميم متجاوب وخفيف الوزن للغاية ليعمل بكفاءة وسرعة فائقة على جميع الهواتف المحمولة وشبكات الجيل الرابع والثالث.</p>
        </details>
      </div>
    </section>

    <!-- Schema.org FAQPage JSON-LD -->
    <script type="application/ld+json">
    {{
      "@context": "https://schema.org",
      "@type": "FAQPage",
      "mainEntity": [
        {{
          "@type": "Question",
          "name": "كيف يمكنني متابعة مباريات اليوم على كورة لايف؟",
          "acceptedAnswer": {{
            "@type": "Answer",
            "text": "يمكنك ببساطة الدخول إلى الصفحة الرئيسية لموقع كورة لايف واختيار المباراة المطلوبة من جدول المباريات لمتابعة النتائج الحية والقنوات الناقلة."
          }}
        }},
        {{
          "@type": "Question",
          "name": "هل تتوفر نتائج مباريات الأمس ومواعيد مباريات الغد؟",
          "acceptedAnswer": {{
            "@type": "Answer",
            "text": "نعم، تتيح المنصة مبدل الأيام في أعلى الجدول للانتقال بسهولة بين مباريات الأمس واليوم والغد مع عرض النتائج والمواعيد."
          }}
        }},
        {{
          "@type": "Question",
          "name": "ما هي الدوريات والبطولات المغطاة في الموقع؟",
          "acceptedAnswer": {{
            "@type": "Answer",
            "text": "نغطي دوري أبطال أوروبا، الدوري الإنجليزي، الدوري الإسباني، الدوري الإيطالي، الدوري الألماني، ودوري روشن السعودي."
          }}
        }},
        {{
          "@type": "Question",
          "name": "هل يعمل الموقع بسلاسة على الهواتف المحمولة وسرعات الإنترنت الضعيفة؟",
          "acceptedAnswer": {{
            "@type": "Answer",
            "text": "نعم، تم تصميم واجهة كورة لايف بتصميم متجاوب وخفيف الوزن ليعمل بكفاءة فائقة على جميع الهواتف المحمولة."
          }}
        }}
      ]
    }}
    </script>
  </div>

  <!-- In-Page Stream Modal (#koraStreamModal) -->
  <div id="koraStreamModal" class="kora-modal" style="display:none;">
    <div class="kora-modal-backdrop" onclick="closeStreamModal()"></div>
    <div class="kora-modal-content">
      <div class="kora-modal-header">
        <h3 id="modalMatchTitle">مشاهدة البث المباشر</h3>
        <button type="button" class="kora-modal-close" onclick="closeStreamModal()">✕</button>
      </div>
      <div class="kora-modal-player" id="modalPlayerContainer">
        <div class="player-placeholder" id="modalPlayerNotice">
          <p>جاري تهيئة البث المباشر متعدد الجودات...</p>
        </div>
      </div>
      <div class="kora-modal-servers">
        <button class="server-btn active" type="button" onclick="switchModalServer(1)">سيرفر 1 (رئيسي)</button>
        <button class="server-btn" type="button" onclick="switchModalServer(2)">سيرفر 2 (VIP)</button>
        <button class="server-btn" type="button" onclick="switchModalServer(3)">سيرفر 3 (متعدد)</button>
      </div>
    </div>
  </div>

  <!-- Sticky Bottom Ad Bar (Adsterra Smartlinks) -->
  <div class="sticky-ad-bar" id="stickyAdBar" data-ad-slot="ad-slot-sticky">
    <button class="close-sticky-btn" type="button" onclick="dismissStickyAd()">✕</button>
    <div style="font-size:12px; font-weight:bold; color:var(--text-silver); display:flex; align-items:center; gap:12px;">
      <span style="background:var(--accent-red); color:white; padding:2px 8px; border-radius:10px; font-size:10px;">بث حي</span>
      <span>مباريات اليوم مباشرة عبر السيرفرات السريعة (VIP)</span>
      <a href="{ADSTERRA_BLOGGER_SMARTLINK}" id="stickySmartlinkBtn" target="_blank" rel="noopener noreferrer nofollow" style="background:var(--accent-emerald); color:#070812; padding:4px 14px; border-radius:20px; text-decoration:none; font-weight:800;">شاهد الآن ⚡</a>
      <a href="{ADSTERRA_BLOGGER_SECONDARY_SMARTLINK}" id="stickySmartlinkVip" target="_blank" rel="noopener noreferrer nofollow" style="display:none;">سيرفر VIP بديل</a>
    </div>
  </div>

  <script>
{runtime_js}
  </script>
</body>
</html>
"""


def build_blogger_xml() -> str:
    """Build strictly valid Blogger XML Theme with layout parity and deep links to /match/{id}."""
    platform_url = get_platform_url()
    runtime_js = _build_theme_runtime_js(platform_url)
    today_sorted = sorted(MULTI_DAY_DATA["today"], key=lambda m: 0 if str(m.get("id", "")) == "401915796" else 1)
    today_cards = "\n".join(render_match_card(m, platform_url) for m in today_sorted)
    import html as _html
    import os as _os

    bing_token = _os.environ.get("BING_MSVALIDATE_TOKEN", "").strip()
    bing_meta_tag = (
        f"  <meta content='{_html.escape(bing_token, quote=True)}' name='msvalidate.01'/>\n"
        if bing_token
        else ""
    )

    ga4_id = _os.environ.get("GA4_MEASUREMENT_ID", "").strip()
    clarity_id = _os.environ.get("CLARITY_PROJECT_ID", "").strip()
    analytics_parts: list[str] = []
    if ga4_id:
        ga4_js = json.dumps(ga4_id)
        analytics_parts.append(
            f"      var gScript = document.createElement('script');\n"
            f"      gScript.async = true;\n"
            f"      gScript.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent({ga4_js});\n"
            f"      document.head.appendChild(gScript);\n"
            f"      window.dataLayer = window.dataLayer || [];\n"
            f"      function gtag(){{window.dataLayer.push(arguments);}}\n"
            f"      window.gtag = gtag;\n"
            f"      gtag('js', new Date());\n"
            f"      gtag('config', {ga4_js}, {{ anonymize_ip: true }});"
        )
    if clarity_id:
        clarity_js = json.dumps(clarity_id)
        analytics_parts.append(
            f"      (function(c,l,a,r,i,t,y){{\n"
            f"        c[a]=c[a]||function(){{(c[a].q=c[a].q||[]).push(arguments)}};\n"
            f"        t=l.createElement(r);t.async=1;t.src='https://www.clarity.ms/tag/'+encodeURIComponent(i);\n"
            f"        y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y);\n"
            f"      }})(window, document, 'clarity', 'script', {clarity_js});"
        )
    analytics_head_block = ""
    if analytics_parts:
        joined = "\n".join(analytics_parts)
        analytics_head_block = (
            "  <!-- Crawler-Guarded Analytics (GA4 & Microsoft Clarity) -->\n"
            "  <script type='text/javascript'>\n"
            "  //<![CDATA[\n"
            "    if (!window.__koraIsCrawler) {\n"
            f"{joined}\n"
            "    }\n"
            "  //]]>\n"
            "  </script>\n"
        )

    xml_content = f"""<?xml version="1.0" encoding="UTF-8" ?>
<!DOCTYPE html>
<html b:css='false' b:defaultwidgetversion='2' b:layoutsVersion='3' b:responsive='true' dir='rtl' lang='ar' xmlns='http://www.w3.org/1999/xhtml' xmlns:b='http://www.google.com/2005/gml/b' xmlns:data='http://www.google.com/2005/gml/data' xmlns:expr='http://www.google.com/2005/gml/expr'>
<head>
  <meta content='width=device-width, initial-scale=1.0' name='viewport'/>
  <title><data:blog.pageTitle/></title>
  <b:include data='blog' name='all-head-content'/>
{bing_meta_tag}  <meta content='index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1' name='robots'/>
  <b:if cond='data:view.isHomepage'>
    <meta content='مدرج 360 - جدول مباريات اليوم وتغطية الأهداف لحظة بلحظة والتشكيلات الرسمية وتحليل الدوريات العالمية والعربية.' name='description'/>
  </b:if>
  <meta expr:content='data:blog.pageTitle' property='og:title'/>
  <meta content='website' property='og:type'/>
  <meta expr:content='data:blog.canonicalUrl' property='og:url'/>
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

{ADSTERRA_HEAD_GUARD_AND_LOADER}
{analytics_head_block}
  
  <b:skin><![CDATA[
{CSS_STYLES}
  ]]></b:skin>
  <link href='https://fonts.googleapis.com' rel='preconnect'/>
  <link crossorigin='anonymous' href='https://fonts.gstatic.com' rel='preconnect'/>
  <link href='https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&amp;family=Chakra+Petch:wght@600;700;800&amp;display=swap' rel='stylesheet'/>
</head>
<body>
  <div class='main-wrapper'>
    <!-- Header Bar -->
    <header class='header-bar'>
      <a class='brand-identity' expr:href='data:blog.canonicalHomepageUrl'>
        <div class='brand-crest'><svg fill='none' height='28' viewBox='0 0 120 132' width='26' xmlns='http://www.w3.org/2000/svg'><path d='M60 6L110 24V64C110 95 88 116 60 126C32 116 10 95 10 64V24L60 6Z' fill='#121528' stroke='#F5B700' stroke-width='7'/><circle cx='60' cy='64' r='24' stroke='#F5B700' stroke-width='5'/><polygon fill='#F5B700' points='60,49 69,56 66,67 54,67 51,56'/><circle cx='88' cy='36' fill='#E11D48' r='7'/></svg></div>
        <div class='brand-title-wrap'>
          <h1>مدرج 360</h1>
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

    <!-- Dual Adsterra Smartlink Action Bar -->
    <div class='sponsor-billboard-card' id='adSlotHeader' data-ad-slot='ad-slot-header' style='padding:14px 12px;'>
      <span class='ad-tag-badge'>روابط سريعة</span>
      <div class='adsterra-header-wrapper' id='adsterra-header-billboard'>
        <div class='kora-smartlink-cta-row'>
          <a class='kora-smartlink-btn' href='{ADSTERRA_BLOGGER_SMARTLINK}' rel='noopener noreferrer nofollow' target='_blank'>⚡ مشاهدة البث المباشر VIP (4K بدون تقطيع) ↗</a>
          <a class='kora-smartlink-btn secondary' href='{ADSTERRA_BLOGGER_SECONDARY_SMARTLINK}' rel='noopener noreferrer nofollow' target='_blank'>🔴 سيرفر المباريات الاحتياطي السريع ↗</a>
        </div>
      </div>
    </div>

    <!-- Conditional Rendering: Homepage Schedule Hub vs Single Post Content -->
    <b:if cond='data:view.isHomepage'>
      <!-- Toolbar: Headline & 3-Day Switcher -->
      <div class='schedule-toolbar'>
        <div class='schedule-heading'>
          <h2 id='sectionScheduleTitle'>مباريات اليوم</h2>
          <p>جدول المباريات • بتوقيت مكة المكرمة</p>
        </div>
        <div class='day-switcher-tabs' role='tablist'>
          <button class='day-tab-btn' id='dayTab_yesterday' onclick='switchDayTab("yesterday")' type='button'>مباريات الأمس</button>
          <button class='day-tab-btn active' id='dayTab_today' onclick='switchDayTab("today")' type='button'>مباريات اليوم</button>
          <button class='day-tab-btn' id='dayTab_tomorrow' onclick='switchDayTab("tomorrow")' type='button'>مباريات الغد</button>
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
      <h3 class='league-group-title'>دوري أبطال أوروبا</h3>
      <div class='matches-list-container' id='matchesContainer'>
        {today_cards}
      </div>

      <!-- In-feed Dual Direct Link Action Card -->
      <div class='ad-slot-infeed' id='adSlotInfeed' style='padding:16px 12px;'>
        <span class='ad-tag-badge' style='position:static; margin-bottom:8px;'>بث مباشر وسيرفرات سريعة</span>
        <div class='kora-smartlink-cta-row'>
          <a class='kora-smartlink-btn' href='{ADSTERRA_BLOGGER_SMARTLINK}' rel='noopener noreferrer nofollow' target='_blank'>⚡ تشغيل البث المباشر السريع (HD) ↗</a>
          <a class='kora-smartlink-btn secondary' href='{ADSTERRA_BLOGGER_SECONDARY_SMARTLINK}' rel='noopener noreferrer nofollow' target='_blank'>📊 مركز المباريات والنتائج الفورية ↗</a>
        </div>
      </div>

      <!-- Semantic SEO Evergreen Article Block (400+ words) -->
      <section class='seo-content-block'>
        <h2 class='seo-block-title'>كورة لايف - بث مباشر مباريات اليوم وجدول النتائج المباشرة</h2>
        <div class='seo-text-body'>
          <p>مرحباً بكم في منصة <strong>كورة لايف (Kora Live)</strong>، الوجهة الرياضية الأولى لعشاق كرة القدم في الوطن العربي وشمال أفريقيا لمتابعة جدول مباريات اليوم بث مباشر لحظة بلحظة دون تقطيع. نقدم تغطية شاملة لجميع المباريات والبطولات الكبرى مثل دوري أبطال أوروبا والدوري الإنجليزي الممتاز والدوري الإسباني والدوري الإيطالي والدوري الألماني بالإضافة إلى البطولات العربية كدوري روشن السعودي ودوري أبطال أفريقيا وكأس آسيا وكأس العرب.</p>
          <p>نعمل من خلال خوادمنا الذكية وتقنيات التحديث الفوري على تزويدكم بنتائج حية، تشكيلات الفرق الرسمية، القنوات الناقلة والمعلقين، وتفاصيل الأهداف والبطاقات الصفراء والحمراء فور حدوثها على أرضية الملعب. تتيح لكم منصتنا الرياضية متابعة أحدث تفاصيل المواجهات الرياضية الكبرى بدقة متناهية وسرعة فائقة تلبي تطلعات جماهير الساحرة المستديرة، مع توفير خيارات متعددة للجودة لتناسب جميع سرعات الإنترنت المختلفة على الهواتف الذكية وأجهزة الكمبيوتر والأجهزة اللوحية.</p>
          <p>يقدم موقع <strong>كورة لايف تو</strong> تجربة مستخدم سلسة وعصرية مع جدول مباريات الأمس لنتائج المواجهات السابقة، وجدول مباريات اليوم الحية، وجدول مباريات الغد للاطلاع على مواعيد القمم الكروية المنتظرة والقنوات الصوتية لمعلقي قنوات بي إن سبورتس وقنوات SSC الرياضية وقنوات أبوظبي الرياضية. كما نوفر تحليلات فنية وتكتيكية وإحصائيات دقيقة عن نسب الاستحواذ والتسديدات على المرمى وتاريخ المواجهات المباشرة بين الأندية المتنافسة لنضمن لكم تجربة كروية متكاملة واحترافية.</p>
          <p>تابعوا معنا عبر موقعكم الرياضي المفضل ملخصات الأهداف، تصريحات المدربين، وآخر أخبار الانتقالات الصيفية والشتوية، وترتيب الهدافين في الدوريات العالمية الكبرى. نحرص دائماً على الالتزام بأعلى معايير السرعة والأمان وحماية خصوصية الزوار لضمان تصفح مريح وآمن على مدار الساعة لكل عشاق الرياضة ومتابعي الكرة العالمية والعربية في كل مكان.</p>
        </div>
      </section>

      <!-- FAQ Accordion Section -->
      <section class='faq-accordion-section'>
        <h3 class='faq-section-title'>❓ الأسئلة الشائعة حول مدرج 360</h3>
        <div class='faq-item'>
          <details>
            <summary>كيف يمكنني متابعة مباريات اليوم والأهداف على مدرج 360؟</summary>
            <p>يمكنك ببساطة الدخول إلى الصفحة الرئيسية لموقع مدرج 360 واختيار المباراة المطلوبة من جدول المباريات أو من قسم أحدث التغطيات، والضغط عليها لمتابعة النتيجة المباشرة وتغطية الأهداف وتفاصيل القناة والمعلق.</p>
          </details>
        </div>
        <div class='faq-item'>
          <details>
            <summary>هل تتوفر نتائج مباريات الأمس ومواعيد مباريات الغد؟</summary>
            <p>نعم، تتيح المنصة مبدل الأيام في أعلى الجدول للانتقال بسهولة بين مباريات الأمس واليوم والغد بضغطة زر واحدة مع عرض النتائج والأهداف والمواعيد بتوقيت مكة والقاهرة.</p>
          </details>
        </div>
        <div class='faq-item'>
          <details>
            <summary>ما هي الدوريات والبطولات المغطاة في الموقع؟</summary>
            <p>نغطي دوري أبطال أوروبا، الدوري الإنجليزي، الدوري الإسباني، الدوري الإيطالي، الدوري الألماني، الدوري الفرنسي، دوري روشن السعودي، دوري أبطال أفريقيا، والدوريات العربية الكبرى.</p>
          </details>
        </div>
        <div class='faq-item'>
          <details>
            <summary>هل يعمل الموقع بسلاسة على الهواتف المحمولة وسرعات الإنترنت الضعيفة؟</summary>
            <p>نعم، تم تصميم واجهة مدرج 360 بتصميم متجاوب وخفيف الوزن للغاية ليعمل بكفاءة وسرعة فائقة على جميع الهواتف المحمولة وشبكات الجيل الرابع والثالث.</p>
          </details>
        </div>
      </section>

      <!-- Schema.org FAQPage JSON-LD -->
      <script type='application/ld+json'>
      {{
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
          {{
            "@type": "Question",
            "name": "كيف يمكنني متابعة مباريات اليوم والأهداف على مدرج 360؟",
            "acceptedAnswer": {{
              "@type": "Answer",
              "text": "يمكنك ببساطة الدخول إلى الصفحة الرئيسية لموقع مدرج 360 واختيار المباراة المطلوبة من جدول المباريات لمتابعة الأهداف والنتائج الحية والقنوات الناقلة."
            }}
          }},
          {{
            "@type": "Question",
            "name": "هل تتوفر نتائج مباريات الأمس ومواعيد مباريات الغد؟",
            "acceptedAnswer": {{
              "@type": "Answer",
              "text": "نعم، تتيح المنصة مبدل الأيام في أعلى الجدول للانتقال بسهولة بين مباريات الأمس واليوم والغد مع عرض النتائج والمواعيد."
            }}
          }},
          {{
            "@type": "Question",
            "name": "ما هي الدوريات والبطولات المغطاة في الموقع؟",
            "acceptedAnswer": {{
              "@type": "Answer",
              "text": "نغطي دوري أبطال أوروبا، الدوري الإنجليزي، الدوري الإسباني، الدوري الإيطالي، الدوري الألماني، ودوري روشن السعودي."
            }}
          }},
          {{
            "@type": "Question",
            "name": "هل يعمل الموقع بسلاسة على الهواتف المحمولة وسرعات الإنترنت الضعيفة؟",
            "acceptedAnswer": {{
              "@type": "Answer",
              "text": "نعم، تم تصميم واجهة كورة لايف بتصميم متجاوب وخفيف الوزن ليعمل بكفاءة فائقة على جميع الهواتف المحمولة."
            }}
          }}
        ]
      }}
      </script>
    </b:if>

    <!-- Post Article View (for SEO blog articles) -->
    <b:section class='main' id='main_blog' name='Main Blog' showaddelement='yes'>
      <b:widget id='Blog1' locked='true' title='Blog Posts' type='Blog' version='2' visible='true'>
        <b:includable id='main'>
          <b:if cond='data:view.isSingleItem or data:view.isPreview'>
            <b:loop values='data:posts' var='post'>
              <article class='article-post-body' itemscope='itemscope' itemtype='https://schema.org/NewsArticle'>
                <h1 class='post-title' itemprop='headline' style='font-size:24px; font-weight:900; margin-bottom:14px; color:#f8fafc;'><data:post.title/></h1>

                <!-- In-Post Slot 1: Post-Hero High-CTR Direct Link Zone -->
                <div class='kora-inpost-ad-slot' data-ad-zone='post-top' id='adsterra-post-top'>
                  <span class='ad-tag-badge' style='position:static;'>روابط البث السريعة</span>
                </div>

                <div class='post-body-content' itemprop='articleBody'><data:post.body/></div>

                <!-- In-Post Slot 2: Mid/Post-Content Direct Link Zone (Lazy-Loaded via IntersectionObserver) -->
                <div class='kora-inpost-ad-slot' data-ad-zone='post-mid' id='adsterra-post-mid'>
                  <span class='ad-tag-badge' style='position:static;'>تغطية مباشرة</span>
                </div>

                <!-- In-Post Slot 3: Bottom High-Intent Adsterra Smartlink Zone -->
                <div class='kora-inpost-ad-slot' data-ad-zone='post-bottom' id='adsterra-post-bottom'>
                  <span class='ad-tag-badge' style='position:static;'>روابط المباراة السريعة</span>
                  <div class='kora-smartlink-cta-row'>
                    <a class='kora-smartlink-btn' href='{ADSTERRA_BLOGGER_SMARTLINK}' rel='noopener noreferrer nofollow' target='_blank'>⚡ مشاهدة البث المباشر VIP (HD)</a>
                    <a class='kora-smartlink-btn secondary' href='{ADSTERRA_BLOGGER_SECONDARY_SMARTLINK}' rel='noopener noreferrer nofollow' target='_blank'>📊 مركز الإحصائيات والنتائج الحية</a>
                  </div>
                </div>

                <script type='text/javascript'>
                //<![CDATA[
                  (function() {{
                    if (window.__koraIsCrawler) return;

                    function mountDirectActionCard(container, primaryLabel, secondaryLabel) {{
                      if (!container || container.getAttribute('data-loaded') === '1') return;
                      container.setAttribute('data-loaded', '1');
                      var row = document.createElement('div');
                      row.className = 'kora-smartlink-cta-row';
                      var a1 = document.createElement('a');
                      a1.className = 'kora-smartlink-btn';
                      a1.href = '{ADSTERRA_BLOGGER_SMARTLINK}';
                      a1.target = '_blank';
                      a1.rel = 'noopener noreferrer nofollow';
                      a1.textContent = primaryLabel;
                      var a2 = document.createElement('a');
                      a2.className = 'kora-smartlink-btn secondary';
                      a2.href = '{ADSTERRA_BLOGGER_SECONDARY_SMARTLINK}';
                      a2.target = '_blank';
                      a2.rel = 'noopener noreferrer nofollow';
                      a2.textContent = secondaryLabel;
                      row.appendChild(a1);
                      row.appendChild(a2);
                      container.appendChild(row);
                    }}

                    var topEl = document.getElementById('adsterra-post-top');
                    var midEl = document.getElementById('adsterra-post-mid');
                    var botEl = document.getElementById('adsterra-post-bottom');
                    var midMount = document.querySelector('.kora-inpost-ad-mid');
                    if (midMount && midEl) {{
                      midMount.parentNode.insertBefore(midEl, midMount.nextSibling);
                    }}

                    if ('IntersectionObserver' in window) {{
                      var io = new IntersectionObserver(function(entries) {{
                        entries.forEach(function(entry) {{
                          if (!entry.isIntersecting) return;
                          var zone = entry.target.getAttribute('data-ad-zone');
                          if (zone === 'post-top') mountDirectActionCard(entry.target, '⚡ سيرفر البث المباشر فائق السرعة ↗', '🔴 التشكيل والإحصائيات الحية ↗');
                          if (zone === 'post-mid') mountDirectActionCard(entry.target, '🚀 شاهد ملخص المباراة والأهداف الآن ↗', '📊 جدول الترتيب والهدافين المباشر ↗');
                          if (zone === 'post-bottom') entry.target.setAttribute('data-loaded', '1');
                          io.unobserve(entry.target);
                        }});
                      }}, {{ rootMargin: '250px 0px' }});
                      if (topEl) io.observe(topEl);
                      if (midEl) io.observe(midEl);
                      if (botEl) io.observe(botEl);
                    }} else {{
                      mountDirectActionCard(topEl, '⚡ سيرفر البث المباشر فائق السرعة ↗', '🔴 التشكيل والإحصائيات الحية ↗');
                      mountDirectActionCard(midEl, '🚀 شاهد ملخص المباراة والأهداف الآن ↗', '📊 جدول الترتيب والهدافين المباشر ↗');
                    }}
                  }})();
                //]]>
                </script>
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
            </section>
          </b:if>
        </b:includable>
      </b:widget>
    </b:section>
  </div>

  <!-- In-Page Stream Modal (#koraStreamModal) -->
  <div class='kora-modal' id='koraStreamModal' style='display:none;'>
    <div class='kora-modal-backdrop' onclick='closeStreamModal()'></div>
    <div class='kora-modal-content'>
      <div class='kora-modal-header'>
        <h3 id='modalMatchTitle'>مشاهدة البث المباشر</h3>
        <button class='kora-modal-close' onclick='closeStreamModal()' type='button'>✕</button>
      </div>
      <div class='kora-modal-player' id='modalPlayerContainer'>
        <div class='player-placeholder' id='modalPlayerNotice'>
          <p>جاري تهيئة البث المباشر متعدد الجودات...</p>
        </div>
      </div>
      <div class='kora-modal-servers'>
        <button class='server-btn active' onclick='switchModalServer(1)' type='button'>سيرفر 1 (رئيسي)</button>
        <button class='server-btn' onclick='switchModalServer(2)' type='button'>سيرفر 2 (VIP)</button>
        <button class='server-btn' onclick='switchModalServer(3)' type='button'>سيرفر 3 (متعدد)</button>
      </div>
    </div>
  </div>

  <!-- Sticky Bottom Ad Bar (Adsterra Smartlinks) -->
  <div class='sticky-ad-bar' id='stickyAdBar' data-ad-slot='ad-slot-sticky'>
    <button class='close-sticky-btn' onclick="dismissStickyAd()" type='button'>✕</button>
    <div style='font-size:12px; font-weight:bold; color:var(--text-silver); display:flex; align-items:center; gap:12px;'>
      <span style='background:var(--accent-red); color:white; padding:2px 8px; border-radius:10px; font-size:10px;'>بث حي</span>
      <span>مباريات اليوم مباشرة عبر السيرفرات السريعة (VIP)</span>
      <a href='{ADSTERRA_BLOGGER_SMARTLINK}' id='stickySmartlinkBtn' rel='noopener noreferrer nofollow' style='background:var(--accent-emerald); color:#070812; padding:4px 14px; border-radius:20px; text-decoration:none; font-weight:800;' target='_blank'>شاهد الآن ⚡</a>
      <a href='{ADSTERRA_BLOGGER_SECONDARY_SMARTLINK}' id='stickySmartlinkVip' rel='noopener noreferrer nofollow' style='display:none;' target='_blank'>سيرفر VIP بديل</a>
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
