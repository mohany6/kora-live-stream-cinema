# -*- coding: utf-8 -*-
"""Free $0 Arabic Football Keyword Measurement CLI (Google/YouTube/Bing/DDG Suggest + Optional Trends)."""

from __future__ import annotations

import argparse
import http.cookiejar
import json
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Sequence

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"

DEFAULT_KEYWORDS: tuple[str, ...] = (
    "مباريات اليوم مباشر",
    "مباراة اليوم مباشر",
    "موعد مباراة",
    "نتيجة مباراة اليوم",
    "ملخص وأهداف مباراة",
    "ماتش اليوم",
    "القنوات الناقلة لمباراة",
    "القنوات المفتوحة الناقلة لمباراة",
    "تشكيل مباراة",
    "تشكيلة مباراة",
    "معلق مباراة",
    "حكم مباراة",
    "جدول ترتيب الدوري المصري",
    "جدول ترتيب دوري روشن",
    "ترتيب هدافي الدوري الإنجليزي",
)


def _norm_ar(text: str) -> str:
    return (
        str(text or "")
        .replace("أ", "ا")
        .replace("إ", "ا")
        .replace("آ", "ا")
        .replace("ة", "ه")
        .strip()
    )


def score_suggestion_list(suggestions: Sequence[str], query: str) -> float:
    """Score autocomplete list fullness and top-3 exact/normalized match (0.0 to 1.0)."""
    clean = [str(s).strip() for s in suggestions if str(s).strip() and not str(s).startswith("ERR:")]
    if not clean:
        return 0.0
    base = min(len(clean), 10) / 10.0 * 0.65
    norm_q = _norm_ar(query)
    norm_list = [_norm_ar(s) for s in clean]
    if any(norm_q in s for s in norm_list[:3]):
        bonus = 0.35
    elif any(norm_q in s for s in norm_list):
        bonus = 0.18
    else:
        bonus = 0.0
    return round(min(1.0, base + bonus), 4)


def _fetch_json(url: str, timeout: int = 6) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ar,en;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def fetch_google_suggest(query: str, *, gl: str = "eg", ds: str = "") -> list[str]:
    params: dict[str, str] = {"client": "firefox", "hl": "ar", "gl": gl, "q": query}
    if ds:
        params["ds"] = ds
    url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode(params)
    try:
        data = _fetch_json(url)
        return [str(x) for x in data[1]] if isinstance(data, list) and len(data) > 1 and isinstance(data[1], list) else []
    except Exception:
        return []


def fetch_bing_suggest(query: str, *, market: str = "ar-EG") -> list[str]:
    url = "https://api.bing.com/osjson.aspx?" + urllib.parse.urlencode({"query": query, "Market": market})
    try:
        data = _fetch_json(url)
        return [str(x) for x in data[1]] if isinstance(data, list) and len(data) > 1 and isinstance(data[1], list) else []
    except Exception:
        return []


def fetch_ddg_suggest(query: str, *, kl: str = "xa-ar") -> list[str]:
    url = "https://duckduckgo.com/ac/?" + urllib.parse.urlencode({"q": query, "kl": kl})
    try:
        data = _fetch_json(url)
        if isinstance(data, list):
            return [str(x.get("phrase", "")).strip() for x in data if isinstance(x, dict) and x.get("phrase")]
    except Exception:
        pass
    return []


def measure_keyword_autocomplete(keyword: str, *, geos: Sequence[str] = ("eg", "sa", "ma")) -> dict[str, Any]:
    """Measure a single Arabic keyword across Google (per geo), YouTube, Bing, and DuckDuckGo."""
    geo_results: dict[str, list[str]] = {}
    for g in geos:
        geo_results[g] = fetch_google_suggest(keyword, gl=g)

    yt = fetch_google_suggest(keyword, gl=(geos[0] if geos else "eg"), ds="yt")
    bg = fetch_bing_suggest(keyword)
    ddg = fetch_ddg_suggest(keyword)

    geo_weight = 64.0 / max(len(geos), 1)
    score = sum(score_suggestion_list(geo_results[g], keyword) * geo_weight for g in geos)
    score += score_suggestion_list(yt, keyword) * 16.0
    score += score_suggestion_list(bg, keyword) * 10.0
    score += score_suggestion_list(ddg, keyword) * 10.0

    primary_geo = geos[0] if geos else "eg"
    return {
        "keyword": keyword,
        "demand_score": round(score, 1),
        "counts": {
            **{f"google_{g}": len(geo_results[g]) for g in geos},
            "youtube": len(yt),
            "bing": len(bg),
            "ddg": len(ddg),
        },
        "top_suggestions": geo_results.get(primary_geo, [])[:3],
    }


def fetch_trends_relative_batch(
    keywords: Sequence[str],
    *,
    geo: str = "EG",
    timeframe: str = "today 3-m",
) -> list[dict[str, Any]]:
    """Query public Google Trends explore+multiline API for up to 5 keywords normalized to index 0."""
    batch = list(keywords)[:5]
    if not batch:
        return []
    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    opener.addheaders = [("User-Agent", UA), ("Accept-Language", "ar-EG,ar;q=0.9,en;q=0.8")]
    opener.open(f"https://trends.google.com/trends/?geo={urllib.parse.quote(geo)}", timeout=8).read()

    req_payload = {
        "comparisonItem": [{"keyword": k, "geo": geo, "time": timeframe} for k in batch],
        "category": 0,
        "property": "",
    }
    explore_url = "https://trends.google.com/trends/api/explore?" + urllib.parse.urlencode(
        {"hl": "ar", "tz": "-120", "req": json.dumps(req_payload, ensure_ascii=False)}
    )
    raw = opener.open(explore_url, timeout=10).read().decode("utf-8", errors="replace")
    if raw.startswith(")]}'"):
        raw = raw[4:].lstrip(",\n ")
    data = json.loads(raw)
    widget = next(w for w in data.get("widgets", []) if w.get("id") == "TIMESERIES")

    ml_url = "https://trends.google.com/trends/api/widgetdata/multiline?" + urllib.parse.urlencode(
        {
            "hl": "ar",
            "tz": "-120",
            "req": json.dumps(widget["request"], ensure_ascii=False),
            "token": widget["token"],
        }
    )
    raw2 = opener.open(ml_url, timeout=10).read().decode("utf-8", errors="replace")
    if raw2.startswith(")]}'"):
        raw2 = raw2[4:].lstrip(",\n ")
    ts = json.loads(raw2).get("default", {}).get("timelineData", [])
    totals = [0.0] * len(batch)
    peaks = [0] * len(batch)
    for pt in ts:
        for idx, val in enumerate(pt.get("value", [])):
            if idx < len(batch):
                totals[idx] += float(val)
                peaks[idx] = max(peaks[idx], int(val))
    n = max(len(ts), 1)
    anchor_avg = (totals[0] / n) or 1.0
    return [
        {
            "keyword": batch[i],
            "avg": round(totals[i] / n, 1),
            "peak": peaks[i],
            "vs_anchor_pct": round((totals[i] / n) / anchor_avg * 100.0, 1),
        }
        for i in range(len(batch))
    ]


def main(argv: Sequence[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Measure Arabic football SEO keywords using free public APIs.")
    parser.add_argument("--keywords", default="", help="Comma-separated list of keywords to measure.")
    parser.add_argument("--geos", default="eg,sa,ma", help="Comma-separated Google geo codes (default: eg,sa,ma).")
    parser.add_argument("--trends", action="store_true", help="Also run Google Trends 90-day comparison against first keyword.")
    parser.add_argument("--json-out", default="", help="Optional path to save JSON results.")
    args = parser.parse_args(list(argv) if argv is not None else None)

    keywords = [k.strip() for k in args.keywords.split(",") if k.strip()] or list(DEFAULT_KEYWORDS)
    geos = [g.strip().lower() for g in args.geos.split(",") if g.strip()] or ["eg", "sa", "ma"]

    with ThreadPoolExecutor(max_workers=8) as ex:
        rows = list(ex.map(lambda kw: measure_keyword_autocomplete(kw, geos=geos), keywords))
    rows.sort(key=lambda r: -r["demand_score"])

    print(f"{'SCORE':>5} | {'COUNTS':28} | KEYWORD -> TOP SUGGESTIONS")
    print("-" * 100)
    for r in rows:
        cnt_str = " ".join(f"{k[:2].upper()}:{v:2d}" for k, v in r["counts"].items())
        print(f"{r['demand_score']:5.1f} | {cnt_str:28} | {r['keyword']} -> {r['top_suggestions']}")

    trends_data: dict[str, Any] = {}
    if args.trends and keywords:
        anchor = keywords[0]
        for g in geos:
            geo_upper = g.upper()
            batch = [anchor] + [k for k in keywords[1:5] if k != anchor]
            try:
                res = fetch_trends_relative_batch(batch, geo=geo_upper)
                trends_data[geo_upper] = res
                print(f"\n[Trends 90d {geo_upper}] " + " | ".join(f"{x['keyword']}: {x['vs_anchor_pct']}%" for x in res))
            except Exception as exc:
                trends_data[geo_upper] = {"error": str(exc)}
                print(f"\n[Trends 90d {geo_upper}] skipped ({exc})")

    if args.json_out:
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps({"autocomplete": rows, "trends": trends_data}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
