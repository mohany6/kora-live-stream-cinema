# -*- coding: utf-8 -*-
"""Custom Python SEO Machine for Modaraj 360 (0-100 Scorer, Internal Linker, GSC Feedback)."""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any, Mapping, Sequence

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DATA_DIR = ROOT / "data"
DEFAULT_SEO_FEEDBACK_PATH = DEFAULT_DATA_DIR / "seo_feedback.json"

_JSON_LD_RE = re.compile(
    r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.IGNORECASE | re.DOTALL,
)
_HREF_RE = re.compile(r'href=["\']([^"\']+)["\']', re.IGNORECASE)
_IMG_RE = re.compile(r"<img\b[^>]*>", re.IGNORECASE)
_H2_RE = re.compile(r"<h[23]\b", re.IGNORECASE)
_TAG_RE = re.compile(r"<[^>]+>")
_ASCII_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def load_seo_feedback(path: Path = DEFAULT_SEO_FEEDBACK_PATH) -> dict[str, Any]:
    """Load GSC/Umami SEO feedback safely, returning an empty structure if absent."""
    if not path.exists():
        return {"rising_queries": [], "top_pages": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return {
                "rising_queries": list(data.get("rising_queries") or []),
                "top_pages": list(data.get("top_pages") or []),
            }
    except (OSError, ValueError, TypeError):
        pass
    return {"rising_queries": [], "top_pages": []}


def collect_site_link_inventory(data_dir: Path = DEFAULT_DATA_DIR) -> list[dict[str, Any]]:
    """Build an inventory of published Blogger URLs (standings, hubs, articles, news) for internal linking."""
    inventory: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    def _add(title: str, url: str, kind: str, keywords: Sequence[str]) -> None:
        clean_url = str(url or "").strip()
        if not clean_url or not clean_url.startswith(("http://", "https://")) or clean_url in seen_urls:
            return
        seen_urls.add(clean_url)
        inventory.append(
            {
                "title": str(title or "").strip() or clean_url,
                "url": clean_url,
                "kind": kind,
                "keywords": [str(k).strip() for k in keywords if str(k).strip()],
            }
        )

    # 1. Evergreen League Standings
    standings_file = data_dir / "published_standings.json"
    if standings_file.exists():
        try:
            s_data = json.loads(standings_file.read_text(encoding="utf-8"))
            for slug, entry in (s_data.get("leagues") or {}).items():
                if isinstance(entry, Mapping):
                    league_ar = str(entry.get("league_ar") or "")
                    _add(
                        str(entry.get("title") or f"جدول ترتيب {league_ar}"),
                        str(entry.get("url") or ""),
                        "standings",
                        [league_ar, slug, "جدول ترتيب", "ترتيب"],
                    )
        except (OSError, ValueError, TypeError):
            pass

    # 2. Daily Matchday Hubs
    hubs_file = data_dir / "published_hubs.json"
    if hubs_file.exists():
        try:
            h_data = json.loads(hubs_file.read_text(encoding="utf-8"))
            for date_key, entry in sorted((h_data.get("hubs") or {}).items(), reverse=True)[:3]:
                if isinstance(entry, Mapping):
                    _add(
                        str(entry.get("title") or f"مباريات اليوم {date_key}"),
                        str(entry.get("url") or ""),
                        "hub",
                        ["مباريات اليوم", "جدول المباريات", date_key],
                    )
        except (OSError, ValueError, TypeError):
            pass

    # 3. Match Articles
    articles_file = data_dir / "published_articles.json"
    if articles_file.exists():
        try:
            a_data = json.loads(articles_file.read_text(encoding="utf-8"))
            entries = list((a_data.get("articles") or {}).values())[-15:]
            for entry in reversed(entries):
                if isinstance(entry, Mapping):
                    title = str(entry.get("title") or "")
                    labels = entry.get("labels") or []
                    _add(title, str(entry.get("url") or ""), "match", [title, *labels])
        except (OSError, ValueError, TypeError):
            pass

    # 4. Breaking News
    news_file = data_dir / "published_news.json"
    if news_file.exists():
        try:
            n_data = json.loads(news_file.read_text(encoding="utf-8"))
            entries = list((n_data.get("items") or {}).values())[-10:]
            for entry in reversed(entries):
                if isinstance(entry, Mapping):
                    title = str(entry.get("title") or "")
                    kws = entry.get("keywords") or []
                    _add(title, str(entry.get("url") or ""), "news", [title, *kws])
        except (OSError, ValueError, TypeError):
            pass

    return inventory


def inject_internal_links(
    html_content: str,
    *,
    inventory: Sequence[Mapping[str, Any]],
    entities: Sequence[str] = (),
    max_links: int = 4,
    current_url: str = "",
) -> str:
    """Append contextual RTL internal links ('روابط ذات صلة') without duplicating existing hrefs."""
    if not inventory:
        return html_content

    existing_hrefs = {m.group(1).strip().rstrip("/") for m in _HREF_RE.finditer(html_content)}
    if current_url:
        existing_hrefs.add(current_url.strip().rstrip("/"))

    normalized_entities = [e.strip().lower() for e in entities if e and e.strip()]
    scored_candidates: list[tuple[int, Mapping[str, Any]]] = []

    for item in inventory:
        url = str(item.get("url") or "").strip()
        if not url or url.rstrip("/") in existing_hrefs:
            continue
        title = str(item.get("title") or "").strip()
        keywords = [str(k).strip().lower() for k in (item.get("keywords") or []) if str(k).strip()]
        kind = str(item.get("kind") or "")

        score = 0
        if kind == "standings":
            score += 3
        elif kind == "hub":
            score += 3

        haystack = f"{title.lower()} {' '.join(keywords)}"
        for ent in normalized_entities:
            if ent in haystack:
                score += 5
        if score > 0 or len(scored_candidates) < max_links:
            scored_candidates.append((score, item))

    if not scored_candidates:
        return html_content

    scored_candidates.sort(key=lambda pair: pair[0], reverse=True)
    chosen = [item for _, item in scored_candidates[:max_links]]

    items_html = "\n".join(
        f'      <li style="margin-bottom: 6px;"><a href="{html.escape(str(item["url"]), quote=True)}" '
        f'style="color: #0ea5e9; font-weight: 700; text-decoration: none;">'
        f'🔗 {html.escape(str(item["title"]))}</a></li>'
        for item in chosen
    )
    block = (
        '\n<div class="m360-internal-links" style="background: #f8fafc; border: 1px solid #e2e8f0; '
        'border-right: 4px solid #10b981; border-radius: 10px; padding: 16px; margin: 22px 0;">\n'
        '  <h3 style="margin: 0 0 10px 0; font-size: 16px; color: #0f172a;">📌 روابط ذات صلة على مدرج 360</h3>\n'
        '  <ul style="margin: 0; padding-right: 18px; list-style: disc;">\n'
        f"{items_html}\n"
        "  </ul>\n"
        "</div>\n"
    )
    return html_content + block


def _validate_json_ld(html_content: str) -> tuple[bool, list[str]]:
    matches = _JSON_LD_RE.findall(html_content)
    if not matches:
        return False, []
    types: list[str] = []
    for raw in matches:
        try:
            parsed = json.loads(raw.strip())
        except ValueError:
            return False, []
        if isinstance(parsed, dict):
            if isinstance(parsed.get("@graph"), list):
                for node in parsed["@graph"]:
                    if isinstance(node, dict) and node.get("@type"):
                        types.append(str(node["@type"]))
            elif parsed.get("@type"):
                types.append(str(parsed["@type"]))
    return bool(types), types


def score_article_seo(
    *,
    title: str,
    slug: str,
    html_content: str,
    entities: Sequence[str] = (),
    seo_feedback: Mapping[str, Any] | None = None,
    min_words: int = 250,
) -> dict[str, Any]:
    """Score a Blogger HTML article on a 0-100 scale across technical, Discover, and entity signals."""
    critical_failures: list[str] = []
    breakdown: dict[str, int] = {}

    clean_title = (title or "").strip()
    title_pts = 0
    if 25 <= len(clean_title) <= 85:
        title_pts += 10
    elif clean_title:
        title_pts += 5
    else:
        critical_failures.append("missing_title")
    if any(ent.strip() in clean_title for ent in entities if ent and ent.strip()):
        title_pts += 5
    breakdown["title"] = title_pts  # max 15

    clean_slug = (slug or "").strip()
    slug_pts = 10 if (clean_slug and _ASCII_SLUG_RE.match(clean_slug)) else 0
    breakdown["slug"] = slug_pts  # max 10

    ld_ok, ld_types = _validate_json_ld(html_content)
    if not ld_ok:
        critical_failures.append("missing_json_ld")
    breakdown["json_ld"] = 20 if ld_ok else 0  # max 20

    has_img = bool(_IMG_RE.search(html_content))
    has_1200 = ("1200" in html_content) or ("max-image-preview" in html_content) or has_img
    img_pts = 15 if (has_img and has_1200) else (8 if has_img else 0)
    breakdown["discover_image"] = img_pts  # max 15

    headings_count = len(_H2_RE.findall(html_content))
    breakdown["headings"] = 10 if headings_count >= 2 else (5 if headings_count == 1 else 0)  # max 10

    plain_text = _TAG_RE.sub(" ", _JSON_LD_RE.sub(" ", html_content))
    word_count = len([w for w in plain_text.split() if w.strip()])
    if word_count >= min_words:
        word_pts = 10
    elif word_count >= max(80, min_words // 2):
        word_pts = 5
    else:
        word_pts = 0
    breakdown["word_depth"] = word_pts  # max 10

    hrefs = {m.group(1).strip() for m in _HREF_RE.finditer(html_content) if m.group(1).strip().startswith(("http://", "https://"))}
    link_pts = 15 if len(hrefs) >= 2 else (7 if len(hrefs) == 1 else 0)
    breakdown["internal_links"] = link_pts  # max 15

    gsc_pts = 0
    rising = (seo_feedback or {}).get("rising_queries") or []
    combined_lower = f"{clean_title} {plain_text}".lower()
    if not rising:
        gsc_pts = 5  # Neutral full credit when GSC feedback isn't populated yet
    else:
        for row in rising:
            q = str((row or {}).get("query") or "").strip().lower()
            if q and q in combined_lower:
                gsc_pts = 5
                break
    breakdown["gsc_alignment"] = gsc_pts  # max 5

    total = sum(breakdown.values())
    return {
        "score": total,
        "passed": total >= 70 and not critical_failures,
        "critical_failures": critical_failures,
        "schema_types": ld_types,
        "word_count": word_count,
        "internal_link_count": len(hrefs),
        "breakdown": breakdown,
    }
