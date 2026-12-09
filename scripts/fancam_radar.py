"""Stadium Fan-Cam & Creative Commons Goal Discovery Radar for Modaraj 360.

Builds copyright-safe matchday discovery links (X native video, YouTube CC-BY,
YouTube recent stands POV, TikTok), optionally queries YouTube Data API v3 with
``videoLicense=creativeCommon&videoDuration=short``, and generates creator
permission templates with mandatory attribution.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import json
import os
import sys
from typing import Any, Callable, Mapping, Sequence
import urllib.parse
import urllib.request


_YOUTUBE_SEARCH_API = "https://youtube.googleapis.com/youtube/v3/search"


def build_match_discovery_links(
    home_en: str,
    away_en: str,
    home_ar: str = "",
    away_ar: str = "",
    stadium: str = "",
) -> dict[str, str]:
    """Build real-time discovery URLs for stadium fan-cam POV clips."""
    teams_en = f'"{home_en}" "{away_en}"'.strip()
    stadium_clause = f' OR "{stadium}"' if stadium.strip() else ""

    x_en_q = f'({home_en} OR {away_en}) ("from the stands" OR "fan cam" OR "goal reaction"{stadium_clause}) filter:native_video'
    ar_left = home_ar or home_en
    ar_right = away_ar or away_en
    x_ar_q = f'({ar_left} OR {ar_right}) ("من المدرجات" OR "تصوير جمهور" OR "فرحة الجمهور") filter:native_video'

    yt_cc_q = f"{home_en} {away_en} from the stands goal"
    yt_recent_q = f"{home_en} vs {away_en} from the stands"
    tiktok_q = f"{home_en} {away_en} from the stands goal"

    return {
        "x_native_video_en": f"https://x.com/search?q={urllib.parse.quote(x_en_q)}&f=live",
        "x_native_video_ar": f"https://x.com/search?q={urllib.parse.quote(x_ar_q)}&f=live",
        "youtube_cc_short": f"https://www.youtube.com/results?search_query={urllib.parse.quote_plus(yt_cc_q)}&sp=EgIwAQ%253D%253D",
        "youtube_recent_stands": f"https://www.youtube.com/results?search_query={urllib.parse.quote_plus(yt_recent_q)}&sp=CAI%253D",
        "tiktok_stands": f"https://www.tiktok.com/search/video?q={urllib.parse.quote(tiktok_q)}",
        "teams_label_en": teams_en,
    }


def _default_fetcher(url: str, timeout: float) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Modaraj360/1.0)"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def search_youtube_creative_commons(
    query: str,
    api_key: str,
    *,
    max_results: int = 5,
    timeout: float = 10.0,
    fetcher: Callable[[str, float], dict[str, Any]] | None = None,
) -> list[dict[str, str]]:
    """Query YouTube Data API v3 strictly for Creative Commons short videos."""
    clean_key = (api_key or "").strip()
    clean_query = (query or "").strip()
    if not clean_key or not clean_query:
        return []

    params = urllib.parse.urlencode(
        {
            "part": "snippet",
            "q": clean_query,
            "type": "video",
            "videoLicense": "creativeCommon",
            "videoDuration": "short",
            "order": "date",
            "maxResults": max(1, min(int(max_results), 25)),
            "key": clean_key,
        }
    )
    url = f"{_YOUTUBE_SEARCH_API}?{params}"
    fn = fetcher or _default_fetcher
    payload = fn(url, timeout)

    results: list[dict[str, str]] = []
    for item in payload.get("items", []):
        vid = str((item.get("id") or {}).get("videoId") or "").strip()
        snippet = item.get("snippet") or {}
        if not vid:
            continue
        results.append(
            {
                "video_id": vid,
                "title": str(snippet.get("title") or "").strip(),
                "channel_title": str(snippet.get("channelTitle") or "").strip(),
                "published_at": str(snippet.get("publishedAt") or "").strip(),
                "watch_url": f"https://www.youtube.com/watch?v={vid}",
                "license": "CC-BY",
            }
        )
    return results


def build_permission_templates(
    home_ar: str,
    away_ar: str,
    home_en: str,
    away_en: str,
) -> dict[str, str]:
    """Return polite Arabic and English creator permission request messages."""
    match_ar = f"{home_ar or home_en} × {away_ar or away_en}"
    match_en = f"{home_en} vs {away_en}"
    return {
        "ar": (
            f"لقطة رائعة من المدرجات لمباراة {match_ar}! 👏⚽ "
            "هل تسمح لنا بإعادة نشرها مع تعليق تحليلي على صفحة «مدرج 360» "
            "مع كتابة اسم حسابك (@credit) بشكل واضح في الفيديو والوصف؟"
        ),
        "en": (
            f"Incredible view from the stands for {match_en}! 👏⚽ "
            "May we feature your clip with Arabic commentary on Modaraj 360 "
            "with full on-screen @credit and tag?"
        ),
    }


def format_radar_markdown(
    fixtures: Sequence[Mapping[str, Any]],
    *,
    cc_results_by_match: Mapping[str, Sequence[Mapping[str, str]]] | None = None,
) -> str:
    """Format discovery links, CC-BY hits, and permission templates as Markdown."""
    lines: list[str] = [
        "# رادار فيديوهات المدرجات والملخصات المرخّصة (Fan-Cam Radar — مدرج 360)",
        "",
        "> **قاعدة الأمان:** لا تعِد رفع أي مقطع خام بدون إذن أو رخصة `CC-BY`. عند استخدام مقطع مأذون به، مرّره عبر `scripts/wrap_fancam_reel.py` لإضافة إطار **مدرج 360** وذكر `@credit` المصوّر.",
        "",
    ]

    for fx in fixtures:
        home_en = str(fx.get("home_en") or "")
        away_en = str(fx.get("away_en") or "")
        home_ar = str(fx.get("home_ar") or home_en)
        away_ar = str(fx.get("away_ar") or away_en)
        stadium = str(fx.get("stadium") or "")
        key = str(fx.get("id") or f"{home_en}-{away_en}")

        links = build_match_discovery_links(home_en, away_en, home_ar, away_ar, stadium)
        templates = build_permission_templates(home_ar, away_ar, home_en, away_en)

        lines.extend(
            [
                f"## {home_ar} × {away_ar} (`{home_en} vs {away_en}`)",
                f"- **X فيديو مباشر (إنجليزي):** {links['x_native_video_en']}",
                f"- **X فيديو مباشر (عربي):** {links['x_native_video_ar']}",
                f"- **YouTube Creative Commons (`CC-BY`):** {links['youtube_cc_short']}",
                f"- **YouTube أحدث لقطات المدرجات:** {links['youtube_recent_stands']}",
                f"- **TikTok من المدرجات:** {links['tiktok_stands']}",
                "",
                "**رسالة طلب الإذن من المصوّر:**",
                f"- **عربي:** `{templates['ar']}`",
                f"- **English:** `{templates['en']}`",
                "",
            ]
        )

        cc_hits = (cc_results_by_match or {}).get(key) or []
        if cc_hits:
            lines.append("**نتائج YouTube Creative Commons (`CC-BY`):**")
            for hit in cc_hits:
                lines.append(
                    f"- [{hit.get('title')}]({hit.get('watch_url')}) — `{hit.get('channel_title')}` (`{hit.get('license')}`)"
                )
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _load_marquee_from_matches_json(path: Path, limit: int = 4) -> list[dict[str, str]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    matches = payload.get("matches", payload) if isinstance(payload, dict) else payload
    fixtures: list[dict[str, str]] = []
    for m in matches[:limit]:
        ht = m.get("home_team") or {}
        at = m.get("away_team") or {}
        fixtures.append(
            {
                "id": str(m.get("id") or ""),
                "home_en": str(ht.get("name_en") or ht.get("name_ar") or ""),
                "away_en": str(at.get("name_en") or at.get("name_ar") or ""),
                "home_ar": str(ht.get("name_ar") or ht.get("name_en") or ""),
                "away_ar": str(at.get("name_ar") or at.get("name_en") or ""),
                "stadium": str(m.get("venue") or ""),
            }
        )
    return fixtures


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate Fan-Cam & CC-BY goal video radar.")
    parser.add_argument("--home", default="", help="Home team (English)")
    parser.add_argument("--away", default="", help="Away team (English)")
    parser.add_argument("--home-ar", default="", help="Home team (Arabic)")
    parser.add_argument("--away-ar", default="", help="Away team (Arabic)")
    parser.add_argument("--stadium", default="", help="Stadium name")
    parser.add_argument("--from-matches-json", type=Path, default=None, help="Load fixtures from matches.json")
    parser.add_argument("--limit", type=int, default=4, help="Max fixtures when using --from-matches-json")
    parser.add_argument("--markdown-out", type=Path, default=None, help="Optional Markdown output path")
    args = parser.parse_args(argv)

    fixtures: list[dict[str, str]] = []
    if args.from_matches_json and args.from_matches_json.exists():
        fixtures = _load_marquee_from_matches_json(args.from_matches_json, limit=args.limit)
    elif args.home and args.away:
        fixtures = [
            {
                "id": f"{args.home}-{args.away}",
                "home_en": args.home,
                "away_en": args.away,
                "home_ar": args.home_ar or args.home,
                "away_ar": args.away_ar or args.away,
                "stadium": args.stadium,
            }
        ]
    else:
        parser.error("Provide --home and --away, or --from-matches-json.")

    api_key = os.environ.get("YOUTUBE_API_KEY", "").strip()
    cc_map: dict[str, list[dict[str, str]]] = {}
    if api_key:
        for fx in fixtures:
            key = fx["id"]
            try:
                cc_map[key] = search_youtube_creative_commons(
                    f"{fx['home_en']} {fx['away_en']} stands goal",
                    api_key,
                )
            except Exception as exc:  # noqa: BLE001
                print(f"[!] YouTube CC query failed for {key}: {exc}", file=sys.stderr)

    md = format_radar_markdown(fixtures, cc_results_by_match=cc_map)
    if args.markdown_out:
        args.markdown_out.parent.mkdir(parents=True, exist_ok=True)
        args.markdown_out.write_text(md, encoding="utf-8")
        print(f"Saved Fan-Cam radar to {args.markdown_out}")
    else:
        print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
