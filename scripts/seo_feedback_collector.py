# -*- coding: utf-8 -*-
"""Strictly $0 SEO Feedback Collector: Google Search Console + Umami Analytics."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence
from urllib.parse import quote

import requests

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.auto_blogger_publisher import _get_setting, load_env_vars

DEFAULT_SEO_FEEDBACK_OUTPUT = ROOT / "data" / "seo_feedback.json"
DEFAULT_GSC_SITE_URL = "https://modaraj360.blogspot.com/"


def extract_gsc_opportunity_queries(
    rows: Sequence[Mapping[str, Any]],
    *,
    min_position: float = 5.0,
    max_position: float = 20.0,
    min_impressions: int = 50,
) -> list[dict[str, Any]]:
    """Extract high-impression queries ranking in positions 5-20 (biggest CTR/title upside)."""
    opportunities: list[dict[str, Any]] = []
    for row in rows:
        keys = row.get("keys") or []
        query = str(keys[0]).strip() if keys else ""
        if not query:
            continue
        pos = float(row.get("position") or 0.0)
        imps = int(row.get("impressions") or 0)
        clicks = int(row.get("clicks") or 0)
        ctr = float(row.get("ctr") or 0.0)
        if min_position <= pos <= max_position and imps >= min_impressions:
            opportunities.append(
                {
                    "query": query,
                    "position": round(pos, 2),
                    "impressions": imps,
                    "clicks": clicks,
                    "ctr": round(ctr, 4),
                }
            )
    opportunities.sort(key=lambda r: r["impressions"], reverse=True)
    return opportunities[:50]


def _exchange_gsc_token(
    env: Mapping[str, str],
    *,
    post_fn: Callable[..., Any],
) -> str | None:
    refresh = _get_setting("GSC_REFRESH_TOKEN", env)
    if not refresh:
        return None
    client_id = _get_setting("GSC_CLIENT_ID", env) or _get_setting("BLOGGER_CLIENT_ID", env)
    client_secret = _get_setting("GSC_CLIENT_SECRET", env) or _get_setting("BLOGGER_CLIENT_SECRET", env)
    if not (client_id and client_secret):
        return None
    resp = post_fn(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh,
            "grant_type": "refresh_token",
        },
        timeout=15,
    )
    resp.raise_for_status()
    return str((resp.json() or {}).get("access_token") or "") or None


def collect_seo_feedback(
    *,
    output_path: Path = DEFAULT_SEO_FEEDBACK_OUTPUT,
    env_vars: Mapping[str, str] | None = None,
    soft_fail: bool = False,
    now: datetime | None = None,
    post_fn: Callable[..., Any] | None = None,
    get_fn: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    """Pull 28-day GSC opportunity queries & Umami top pages into data/seo_feedback.json."""
    resolved_env = dict(env_vars) if env_vars is not None else {**load_env_vars(), **os.environ}
    current_now = now or datetime.now(timezone.utc)
    poster = post_fn or requests.post
    getter = get_fn or requests.get

    rising_queries: list[dict[str, Any]] = []
    top_pages: list[dict[str, Any]] = []
    warnings: list[str] = []

    # 1. Google Search Console (modaraj360.blogspot.com)
    try:
        gsc_token = _exchange_gsc_token(resolved_env, post_fn=poster)
        if gsc_token:
            site_url = _get_setting("GSC_SITE_URL", resolved_env) or DEFAULT_GSC_SITE_URL
            end_d = current_now.strftime("%Y-%m-%d")
            start_d = (current_now - timedelta(days=28)).strftime("%Y-%m-%d")
            endpoint = f"https://www.googleapis.com/webmasters/v3/sites/{quote(site_url, safe='')}/searchAnalytics/query"
            resp = poster(
                endpoint,
                headers={"Authorization": f"Bearer {gsc_token}", "Content-Type": "application/json"},
                json={"startDate": start_d, "endDate": end_d, "dimensions": ["query"], "rowLimit": 100},
                timeout=20,
            )
            resp.raise_for_status()
            rows = (resp.json() or {}).get("rows") or []
            rising_queries = extract_gsc_opportunity_queries(rows)
        else:
            warnings.append("GSC_REFRESH_TOKEN not configured; skipping Search Console query pull.")
    except Exception as exc:
        if not soft_fail:
            raise
        warnings.append(f"GSC pull warning: {exc}")

    # 2. Umami Analytics (modaraj360.blogspot.com + kora-stream-cinema.pages.dev UTM traffic)
    umami_token = _get_setting("UMAMI_API_TOKEN", resolved_env)
    umami_site_id = _get_setting("UMAMI_WEBSITE_ID", resolved_env)
    umami_base = (_get_setting("UMAMI_API_URL", resolved_env) or "https://api.umami.is/v1").rstrip("/")
    if umami_token and umami_site_id:
        try:
            end_ms = int(current_now.timestamp() * 1000)
            start_ms = int((current_now - timedelta(days=7)).timestamp() * 1000)
            u_resp = getter(
                f"{umami_base}/websites/{umami_site_id}/metrics",
                headers={"Authorization": f"Bearer {umami_token}"},
                params={"startAt": start_ms, "endAt": end_ms, "type": "url"},
                timeout=15,
            )
            u_resp.raise_for_status()
            data = u_resp.json()
            if isinstance(data, list):
                top_pages = data[:25]
        except Exception as exc:
            if not soft_fail:
                raise
            warnings.append(f"Umami pull warning: {exc}")
    else:
        warnings.append("UMAMI_API_TOKEN / UMAMI_WEBSITE_ID not configured; skipping Umami metrics pull.")

    payload = {
        "updated_at": current_now.isoformat(),
        "rising_queries": rising_queries,
        "top_pages": top_pages,
        "warnings": warnings,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = output_path.with_name(output_path.name + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, output_path)

    for w in warnings:
        print(f"::warning title=SEO Feedback::{w}")
    return {"ok": True, "rising_queries_count": len(rising_queries), "top_pages_count": len(top_pages), "warnings": warnings}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Collect GSC & Umami SEO feedback into data/seo_feedback.json.")
    parser.add_argument("--soft-fail", action="store_true")
    args = parser.parse_args(argv)
    res = collect_seo_feedback(soft_fail=args.soft_fail)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
