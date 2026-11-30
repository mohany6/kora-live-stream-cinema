import xml.etree.ElementTree as ET
from pathlib import Path
from scripts.build_modern_blogger_theme import (
    build_preview_html,
    build_blogger_xml,
    MULTI_DAY_DATA,
)

def test_multi_day_datasets_present():
    assert "yesterday" in MULTI_DAY_DATA
    assert "today" in MULTI_DAY_DATA
    assert "tomorrow" in MULTI_DAY_DATA
    assert len(MULTI_DAY_DATA["yesterday"]) >= 2
    assert len(MULTI_DAY_DATA["today"]) >= 2
    assert len(MULTI_DAY_DATA["tomorrow"]) >= 2

def test_xml_is_valid_and_contains_day_switcher():
    xml = build_blogger_xml()
    tree = ET.fromstring(xml)
    assert tree.tag == "{http://www.w3.org/1999/xhtml}html"
    assert "dayTab_yesterday" in xml
    assert "dayTab_today" in xml
    assert "dayTab_tomorrow" in xml

def test_day_switcher_script_in_html():
    html = build_preview_html()
    assert "switchDayTab" in html
    assert "activeDayKey" in html
    assert "dayTab_today" in html

def test_compact_mode_markup_and_style():
    html = build_preview_html()
    assert "ay-match-compact" in html
    assert "toggleViewMode" in html
    assert "ad-card-behind-match" in html


def test_theme_day_filter_big_game_sort_and_toggles_runtime():
    import json
    import shutil
    import subprocess
    from scripts.build_modern_blogger_theme import _build_theme_runtime_js

    node = shutil.which("node")
    assert node is not None, "Node.js is required to verify runtime theme JS"

    xml = build_blogger_xml()
    assert "body.light-theme" in xml
    assert "toggleThemeMode" in xml
    assert "changeTimezone" in xml

    runtime_js = _build_theme_runtime_js("https://kora-stream-cinema.pages.dev")
    driver = f"""
    const storage = {{}};
    const classes = new Set();
    const elements = {{
      themeBtn: {{ innerText: "☀️ نهاري" }},
      tzSelector: {{ value: "Asia/Riyadh" }},
      matchesContainer: {{ innerHTML: "" }},
      sectionScheduleTitle: {{ innerText: "" }},
    }};
    const headingP = {{ innerText: "جدول المباريات • بتوقيت مكة المكرمة" }};
    global.localStorage = {{
      getItem: (k) => (k in storage ? storage[k] : null),
      setItem: (k, v) => {{ storage[k] = String(v); }},
      removeItem: (k) => {{ delete storage[k]; }},
    }};
    global.sessionStorage = global.localStorage;
    global.window = global;
    global.document = {{
      body: {{
        classList: {{
          add: (c) => classes.add(c),
          remove: (c) => classes.delete(c),
          contains: (c) => classes.has(c),
        }},
      }},
      getElementById: (id) => elements[id] || null,
      querySelector: (sel) => sel === ".schedule-heading p" ? headingP : null,
      querySelectorAll: () => [],
      addEventListener: () => {{}},
    }};

    {runtime_js}

    const now = new Date();
    const yestIso = new Date(now.getTime() - 86400000).toISOString();
    const todayBase = new Date(now.getTime());
    todayBase.setUTCHours(20, 0, 0, 0);
    const todayIso = todayBase.toISOString();
    const tomIso = new Date(now.getTime() + 86400000).toISOString();

    const sample = [
      {{ id: "m_yest", status: "FINISHED", kickoff_time_utc: yestIso, league: {{ name_ar: "دوري روشن السعودي" }}, home_team: {{ name_ar: "الحزم", name_en: "Al Hazem" }}, away_team: {{ name_ar: "النصر", name_en: "Al Nassr" }}, home_score: 0, away_score: 1 }},
      {{ id: "m_small", status: "SCHEDULED", kickoff_time_utc: todayIso, league: {{ name_ar: "سوبر ليغ التركي" }}, home_team: {{ name_ar: "غوزتبه", name_en: "Goztepe" }}, away_team: {{ name_ar: "طرابزون سبور", name_en: "Trabzonspor" }} }},
      {{ id: "m_big", status: "SCHEDULED", kickoff_time_utc: todayIso, league: {{ name_ar: "الدوري الإسباني" }}, home_team: {{ name_ar: "ريال مدريد", name_en: "Real Madrid" }}, away_team: {{ name_ar: "برشلونة", name_en: "Barcelona" }} }},
      {{ id: "m_live", status: "IN_PLAY", kickoff_time_utc: todayIso, league: {{ name_ar: "الدوري الإيطالي" }}, home_team: {{ name_ar: "كالياري", name_en: "Cagliari" }}, away_team: {{ name_ar: "ميلان", name_en: "AC Milan" }} }},
      {{ id: "m_tom", status: "SCHEDULED", kickoff_time_utc: tomIso, league: {{ name_ar: "الدوري الإنجليزي الممتاز" }}, home_team: {{ name_ar: "أرسنال", name_en: "Arsenal" }}, away_team: {{ name_ar: "تشيلسي", name_en: "Chelsea" }} }},
    ];

    const todayOnly = filterRawMatchesByDay(sample, "today", "Asia/Riyadh");
    const todayIds = todayOnly.map(m => m.id);
    if (todayIds.includes("m_yest") || todayIds.includes("m_tom")) {{
      throw new Error("Leak detected in todayIds: " + JSON.stringify(todayIds));
    }}

    const sorted = mapRawMatches(todayOnly, "Asia/Riyadh");
    if (sorted[0].id !== "m_live" || sorted[1].id !== "m_big" || sorted[2].id !== "m_small") {{
      throw new Error("Big-game priority order wrong: " + JSON.stringify(sorted.map(x => x.id)));
    }}

    toggleThemeMode();
    if (!classes.has("light-theme") || elements.themeBtn.innerText !== "🌙 ليلي") {{
      throw new Error("Light theme toggle failed");
    }}
    toggleThemeMode();
    if (classes.has("light-theme") || elements.themeBtn.innerText !== "☀️ نهاري") {{
      throw new Error("Dark theme toggle restore failed");
    }}

    rawApiMatches = sample;
    changeTimezone("Africa/Cairo");
    const cairoTime = formatKickoffTimeInTz("2026-11-30T20:00:00Z", "", "Africa/Cairo");
    const utcTime = formatKickoffTimeInTz("2026-11-30T20:00:00Z", "", "UTC");
    const riyadhTime = formatKickoffTimeInTz("2026-11-30T20:00:00Z", "", "Asia/Riyadh");
    if (riyadhTime !== "23:00" || cairoTime !== "22:00" || utcTime !== "20:00") {{
      throw new Error("Timezone conversions wrong: " + JSON.stringify({{ riyadhTime, cairoTime, utcTime }}));
    }}
    if (!headingP.innerText.includes("القاهرة")) {{
      throw new Error("Heading subtitle did not update: " + headingP.innerText);
    }}
    console.log(JSON.stringify({{ ok: true, sorted: sorted.map(x => x.id), riyadhTime, cairoTime, utcTime }}));
    """

    proc = subprocess.run([node, "-"], input=driver, capture_output=True, text=True, encoding="utf-8", check=True)
    res = json.loads(proc.stdout.strip())
    assert res["ok"] is True
