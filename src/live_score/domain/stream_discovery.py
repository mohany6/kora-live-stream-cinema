"""Live pre-kickoff stream player auto-discovery for major leagues."""

from __future__ import annotations

import logging
import re
from typing import Any, Mapping, Optional
from urllib.parse import urlparse

import requests

from live_score.domain.models import StreamServer
from live_score.domain.resolver import ChannelStreamMapper

logger = logging.getLogger(__name__)

PINKSHOOTERS_BASE_URL = "https://27.pinkshooters.com"
DEFAULT_DISCOVERY_TIMEOUT = 4.0

_BROWSER_HEADERS: dict[str, str] = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

_IFRAME_SRC_RE = re.compile(r'<iframe[^>]+src=["\']([^"\']+)["\']', re.IGNORECASE)
_M3U8_URL_RE = re.compile(r'https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*', re.IGNORECASE)
_BLOGGER_LIVE_RE = re.compile(
    r"^https?://[a-z0-9.-]+\.blogspot\.com/p/live[0-9a-z_-]*\.html(?:\?.*)?$",
    re.IGNORECASE,
)


def _is_embeddable_response(headers: Mapping[str, Any], body: str) -> bool:
    """Return True if headers permit cross-origin framing and HTML looks like a video player."""
    lowered_headers = {str(k).lower(): str(v).lower() for k, v in (headers or {}).items()}
    xfo = lowered_headers.get("x-frame-options", "")
    if "deny" in xfo or "sameorigin" in xfo:
        return False

    csp = lowered_headers.get("content-security-policy", "")
    if "frame-ancestors" in csp and "'none'" in csp:
        return False

    lowered_body = (body or "").lower()
    return "<video" in lowered_body or ".m3u8" in lowered_body or "hls" in lowered_body or "<iframe" in lowered_body


def _is_clean_blogger_video_player(url: str, body: str, headers: Mapping[str, Any]) -> bool:
    """Return True for standalone Blogger `<video>` HLS players (no WordPress article header)."""
    if not _BLOGGER_LIVE_RE.match(url.strip()):
        return False
    lowered = (body or "").lower()
    if "koora live" in lowered or "wp-content" in lowered:
        return False
    return _is_embeddable_response(headers, body) and ("<video" in lowered or ".m3u8" in lowered or "hls" in lowered)


def _fetch_text(
    client: Any,
    url: str,
    *,
    referer: Optional[str] = None,
    timeout: float = DEFAULT_DISCOVERY_TIMEOUT,
) -> tuple[int, Mapping[str, Any], str]:
    headers = dict(_BROWSER_HEADERS)
    if referer:
        headers["Referer"] = referer
    resp = client.get(url, headers=headers, timeout=timeout)
    status = int(getattr(resp, "status_code", 0) or 0)
    resp_headers = getattr(resp, "headers", {}) or {}
    text = str(getattr(resp, "text", "") or "")
    return status, resp_headers, text


def _pick_albaplayer_candidates(portal_body: str, slug: str) -> list[str]:
    """Return ordered shootinggames1/albaplayer embed URLs from portal HTML + active mirrors."""
    candidates: list[str] = []
    for raw_src in _IFRAME_SRC_RE.findall(portal_body or ""):
        src = raw_src.strip()
        if "albaplayer/" in src.lower() and src not in candidates:
            candidates.append(src)
    for mirror in ChannelStreamMapper.ALBA_MIRROR_URLS[:2]:
        fallback = f"{mirror}/{slug}/"
        if fallback not in candidates:
            candidates.append(fallback)
    return candidates


def discover_clean_channel_servers(
    channel_name: Optional[str],
    *,
    portal_base_url: str = PINKSHOOTERS_BASE_URL,
    session: Optional[Any] = None,
    timeout: float = DEFAULT_DISCOVERY_TIMEOUT,
) -> list[StreamServer]:
    """
    Discover active, embeddable video player URLs for a broadcast channel.

    Probes `27.pinkshooters.com/{slug}/` to follow current rotated embed hosts
    (`26.`/`25.shootinggames1.com`) and promotes clean standalone Blogger `<video>`
    embeds (`*.blogspot.com/p/live*.html`) as Server 1 when live and frame-safe.
    Returns `[]` if nothing live can be verified so callers keep static mirrors cleanly.
    """
    slug = ChannelStreamMapper.normalize_slug(channel_name)
    if not slug:
        return []

    owns_session = session is None
    client = session if session is not None else requests.Session()
    discovered: list[StreamServer] = []
    seen_urls: set[str] = set()

    def _add_server(server_id: str, server_name: str, url: str, quality: str = "1080p") -> None:
        clean_url = url.strip()
        if not clean_url or clean_url in seen_urls:
            return
        seen_urls.add(clean_url)
        discovered.append(
            StreamServer(
                id=server_id,
                server_name=server_name,
                url=clean_url,
                type="iframe",
                is_active=True,
                quality=quality,
                sandbox=ChannelStreamMapper.SANDBOX_CONFIG,
            )
        )

    try:
        portal_url = f"{portal_base_url.rstrip('/')}/{slug}/"
        portal_body = ""
        try:
            p_status, _, p_text = _fetch_text(client, portal_url, referer=f"{portal_base_url.rstrip('/')}/", timeout=timeout)
            if p_status == 200:
                portal_body = p_text
        except Exception as exc:
            logger.debug("Portal probe skipped for %s: %s", slug, exc)

        alba_candidates = _pick_albaplayer_candidates(portal_body, slug)
        verified_alba: list[str] = []

        for alba_url in alba_candidates:
            try:
                status, headers, body = _fetch_text(
                    client,
                    alba_url,
                    referer=f"{portal_base_url.rstrip('/')}/",
                    timeout=timeout,
                )
            except Exception as exc:
                logger.debug("Alba candidate probe failed for %s (%s): %s", slug, alba_url, exc)
                continue

            if status != 200 or not _is_embeddable_response(headers, body):
                continue

            verified_alba.append(alba_url)

            # Check inner iframes for a clean standalone Blogger HLS `<video>` player
            parsed = urlparse(alba_url)
            alba_origin = f"{parsed.scheme}://{parsed.netloc}/" if parsed.scheme and parsed.netloc else portal_base_url
            for inner_src in _IFRAME_SRC_RE.findall(body):
                inner_url = inner_src.strip()
                if not _BLOGGER_LIVE_RE.match(inner_url):
                    continue
                try:
                    b_status, b_headers, b_body = _fetch_text(
                        client,
                        inner_url,
                        referer=alba_origin,
                        timeout=timeout,
                    )
                except Exception:
                    continue
                if b_status == 200 and _is_clean_blogger_video_player(inner_url, b_body, b_headers):
                    _add_server(
                        f"srv_clean_{slug}",
                        "سيرفر 1 الرئيسي - البث المباشر (FHD)",
                        inner_url,
                        quality="1080p",
                    )
                    break

            if len(verified_alba) >= 2:
                break

        for idx, alba_url in enumerate(verified_alba, start=1):
            label_num = len(discovered) + 1
            suffix = "الأساسي" if idx == 1 else "احتياطي"
            _add_server(
                f"alba_live_{slug}_{idx}",
                f"سيرفر {label_num} - مشغل AlbaPlayer ({suffix})",
                alba_url,
                quality="multi",
            )
    finally:
        if owns_session and hasattr(client, "close"):
            try:
                client.close()
            except Exception:
                pass

    return discovered


__all__ = ["PINKSHOOTERS_BASE_URL", "discover_clean_channel_servers"]
