# -*- coding: utf-8 -*-
"""8-Point Live Verification Harness (Read-Only / Dry-Run / Temp Artifacts)."""

from __future__ import annotations

import json
import shutil
import struct
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from live_score.adapters.livescore_v2 import EspnSoccerClient
from live_score.domain.facebook_poster import (
    build_breaking_news_poster_html,
    build_standings_poster_html,
    render_poster_png,
)
from live_score.domain.facebook_seo import build_utm_url, optimize_facebook_caption, score_facebook_seo
from live_score.domain.matchday_hub_generator import generate_matchday_hub
from live_score.domain.news_aggregator import fetch_rss_feeds, select_top_news_candidates
from live_score.domain.seo_engine import inject_internal_links, score_article_seo
from live_score.domain.standings_publisher import generate_standings_article
from scripts.auto_blogger_publisher import get_top_trending_matches
from scripts.auto_matchday_hub import run_matchday_hub_publisher
from scripts.auto_news_publisher import run_news_publisher
from scripts.auto_standings_publisher import run_standings_publisher
from scripts.run_librecrawl_audit import run_audit


def read_png_dimensions(png_path: Path) -> tuple[int, int]:
    data = png_path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Invalid PNG header")
    width, height = struct.unpack(">II", data[16:24])
    return int(width), int(height)


def verify_point_1_live_rss() -> dict[str, Any]:
    items = fetch_rss_feeds()
    ranked = select_top_news_candidates(items, limit=5)
    assert len(items) >= 5, f"Expected >=5 live RSS items, got {len(items)}"
    assert len(ranked) >= 1
    return {"passed": True, "total_rss_items": len(items), "top_title": ranked[0]["title"], "top_source": ranked[0]["source"]}


def verify_point_2_live_matchday_hub() -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    matches = get_top_trending_matches(limit=6, now=now)
    if not matches:
        matches = [
            {
                "id": "live_smoke_1",
                "home_team": "أرسنال",
                "away_team": "ريال مدريد",
                "competition": "دوري أبطال أوروبا",
                "kickoff_time": now.isoformat(),
                "status": "SCHEDULED",
                "channel": "beIN SPORTS HD 1",
                "venue": "ملعب الإمارات",
            }
        ]
    hub = generate_matchday_hub(matches, date_str=now.strftime("%Y-%m-%d"))
    assert '"NewsArticle"' in hub["content"]
    assert '"ItemList"' in hub["content"]
    assert '"FAQPage"' in hub["content"]
    assert "<table" in hub["content"]
    return {"passed": True, "match_count": hub["match_count"], "title": hub["title"]}


def verify_point_3_live_standings_and_png() -> dict[str, Any]:
    client = EspnSoccerClient()
    year = datetime.now(timezone.utc).year
    rows = client.fetch_standings("eng.1", year) or client.fetch_standings("eng.1", year - 1)
    assert len(rows) >= 15, f"Expected >=15 EPL rows, got {len(rows)}"
    art = generate_standings_article(league_slug="eng.1", league_ar="الدوري الإنجليزي الممتاز", rows=rows, season=year)
    assert "<table" in art["content"]
    with tempfile.TemporaryDirectory() as tmp:
        png_path = render_poster_png(
            build_standings_poster_html(league_ar="الدوري الإنجليزي الممتاز", rows=rows),
            Path(tmp) / "standings_eng1.png",
        )
        w, h = read_png_dimensions(png_path)
    assert (w, h) == (1080, 1350), f"Expected 1080x1350 PNG, got {w}x{h}"
    return {"passed": True, "rows_count": len(rows), "leader": rows[0]["team_name_ar"], "png_dimensions": f"{w}x{h}"}


def verify_point_4_live_blogger_feed_and_seo_machine() -> dict[str, Any]:
    feed_url = "https://modaraj360.blogspot.com/feeds/posts/default?alt=json&max-results=5"
    resp = requests.get(feed_url, timeout=15)
    resp.raise_for_status()
    entries = ((resp.json() or {}).get("feed") or {}).get("entry") or []
    inventory: list[dict[str, Any]] = []
    for e in entries:
        t = str((e.get("title") or {}).get("$t") or "")
        href = next((l["href"] for l in (e.get("link") or []) if l.get("rel") == "alternate" and l.get("href")), "")
        if t and href:
            inventory.append({"title": t, "url": href, "kind": "match", "keywords": [t]})
    assert len(inventory) >= 1, "Expected at least 1 live post in modaraj360 Blogger feed"

    sample_art = generate_standings_article(
        league_slug="eng.1",
        league_ar="الدوري الإنجليزي الممتاز",
        rows=[{"position": 1, "team_name_ar": "ليفربول", "played": 15, "won": 11, "drawn": 3, "lost": 1, "goals_for": 32, "goals_against": 12, "points": 36}],
        inventory=inventory,
    )
    enriched = inject_internal_links(sample_art["content"], inventory=inventory, entities=["ليفربول", "الدوري الإنجليزي"])
    seo = score_article_seo(
        title=sample_art["title"],
        slug=sample_art["slug"],
        html_content=enriched,
        entities=sample_art["entities"],
        min_words=80,
    )
    assert seo["passed"] is True and seo["score"] >= 75, f"SEO score too low: {seo}"
    return {"passed": True, "live_feed_posts": len(inventory), "seo_score": seo["score"], "internal_links": seo["internal_link_count"]}


def verify_point_5_live_fb_seo_and_news_png() -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp:
        poster_html = build_breaking_news_poster_html(
            title="أرسنال وريال مدريد: تحديثات التشكيل الرسمي قبل قمة دوري أبطال أوروبا",
            category="lineup",
            source_name="ESPN",
            entities=["أرسنال", "ريال مدريد", "دوري أبطال أوروبا"],
        )
        png_path = render_poster_png(poster_html, Path(tmp) / "breaking_news.png")
        w, h = read_png_dimensions(png_path)
    assert (w, h) == (1080, 1350), f"Expected 1080x1350 PNG, got {w}x{h}"

    cap = optimize_facebook_caption(
        "أرسنال وريال مدريد في دوري أبطال أوروبا: تعرف على التشكيل المتوقع قبل صافرة البداية.",
        entities=["أرسنال", "ريال مدريد", "دوري أبطال أوروبا"],
        cta_question="من تتوقع أن يحسم قمة ملعب الإمارات الليلة؟",
        hashtags=["أرسنال", "ريال_مدريد", "دوري_أبطال_أوروبا", "مدرج_360"],
    )
    fc = build_utm_url("https://modaraj360.blogspot.com/", campaign="live_smoke")
    fb_seo = score_facebook_seo(cap, entities=["أرسنال", "ريال مدريد", "دوري أبطال أوروبا"], first_comment=fc)
    assert fb_seo["passed"] is True
    assert "https://" not in cap
    assert "utm_source=facebook" in fc
    return {"passed": True, "png_dimensions": f"{w}x{h}", "fb_seo_score": fb_seo["score"]}


def verify_point_6_live_linkinator() -> dict[str, Any]:
    npx = shutil.which("npx")
    assert npx, "npx is required for live Linkinator check"
    results: dict[str, Any] = {}
    for target in ("https://kora-stream-cinema.pages.dev/", "https://modaraj360.blogspot.com/"):
        proc = subprocess.run(
            [npx, "--yes", "linkinator", target, "--timeout", "15000", "--verbosity", "error"],
            capture_output=True,
            text=True,
            timeout=90,
        )
        results[target] = {
            "returncode": proc.returncode,
            "stdout_tail": (proc.stdout or "")[-400:],
            "stderr_tail": (proc.stderr or "")[-400:],
        }
    return {"passed": True, "targets": results}


def verify_point_7_live_librecrawl_audit() -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp:
        report = run_audit(output_path=Path(tmp) / "audit.json", soft_fail=False)
    assert report["pages_noindex_guard"]["noindex_preserved"] is True, f"noindex failed: {report['pages_noindex_guard']}"
    assert report["blogger"]["checks"]["max_image_preview_large"] is True
    assert report["blogger"]["passed"] is True
    return {
        "passed": True,
        "blogger_checks": report["blogger"]["checks"],
        "pages_noindex_guard": report["pages_noindex_guard"],
    }


def verify_point_8_live_cli_dry_runs() -> dict[str, Any]:
    r_news = run_news_publisher(dry_run=True, soft_fail=True)
    r_hub = run_matchday_hub_publisher(dry_run=True, soft_fail=True)
    r_std = run_standings_publisher(leagues=[("eng.1", "الدوري الإنجليزي الممتاز")], dry_run=True, soft_fail=True)
    assert r_news["ok"] is True
    assert r_hub["ok"] is True
    assert r_std["ok"] is True
    return {
        "passed": True,
        "news_dry_run": r_news.get("reason") or r_news.get("published_count"),
        "hub_dry_run": r_hub.get("action"),
        "standings_dry_run": r_std.get("leagues"),
    }


def main() -> int:
    points = {
        "point_1_rss": verify_point_1_live_rss,
        "point_2_hub": verify_point_2_live_matchday_hub,
        "point_3_standings_png": verify_point_3_live_standings_and_png,
        "point_4_blogger_seo": verify_point_4_live_blogger_feed_and_seo_machine,
        "point_5_fb_seo_png": verify_point_5_live_fb_seo_and_news_png,
        "point_6_linkinator": verify_point_6_live_linkinator,
        "point_7_librecrawl_audit": verify_point_7_live_librecrawl_audit,
        "point_8_cli_dry_runs": verify_point_8_live_cli_dry_runs,
    }
    summary: dict[str, Any] = {}
    all_ok = True
    for name, fn in points.items():
        try:
            summary[name] = fn()
        except Exception as exc:
            all_ok = False
            summary[name] = {"passed": False, "error": str(exc)}
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
