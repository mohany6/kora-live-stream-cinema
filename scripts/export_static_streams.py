# -*- coding: utf-8 -*-
"""Export live/scheduled matches and stream servers to static JSON for Cloudflare Pages."""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from live_score.api.catalog import LiveFixturesCatalog
from live_score.api.fixtures import build_demo_fixtures, create_catalog
from live_score.api.presenters import (
    _stats_out,
    build_match_card,
    resolve_timezone,
    stream_out,
)
from live_score.api.schemas import (
    LineupPlayerOut,
    MatchEventOut,
    StandingRowOut,
    StatItemOut,
)
from live_score.api.store import AdminStore
from live_score.domain.models import Match, MatchDetail, MatchStatus, StreamServer
from live_score.domain.resolver import (
    ChannelStreamMapper,
    PriorityResolver,
    is_major_stream_match,
    should_hydrate_channel_stream,
)
from live_score.domain.stream_discovery import discover_clean_channel_servers

logger = logging.getLogger(__name__)

DEFAULT_TIMEZONE = "Asia/Riyadh"
DEFAULT_OUTPUT_PATH = ROOT / "frontend" / "public" / "data" / "matches.json"
SECONDARY_OUTPUT_PATH = ROOT / "data" / "matches.json"
DEFAULT_OVERRIDES_PATH = ROOT / "data" / "match_overrides.json"
DEFAULT_ADMIN_DB_PATH = ROOT / "data" / "live_score.db"
PLAYER_PROXY_PREFIX = "/api/v1/stream/player/"


def _ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _utc_iso(value: datetime) -> str:
    return _ensure_utc(value).isoformat().replace("+00:00", "Z")


def _normalize_static_stream_url(url: str) -> str:
    """Rewrite relative FastAPI proxy URLs to unblocked upstream mirror URLs for static hosting."""
    clean = url.strip()
    if clean.startswith(PLAYER_PROXY_PREFIX):
        rest = clean[len(PLAYER_PROXY_PREFIX) :]
        slug, sep, query = rest.partition("?")
        slug = slug.strip("/")
        if sep and query:
            # Query-parameter ?serv=N sets restrictive CSP frame-ancestors on shootinggames1.com;
            # route the backup slot to the clean unblocked mirror host instead.
            mirror_host = ChannelStreamMapper.ALBA_MIRROR_URLS[1]
            return f"{mirror_host}/{slug}/"
        return f"{ChannelStreamMapper.ALBA_BASE_URL}/{slug}/"
    return clean


def _serialize_servers(servers: Sequence[StreamServer]) -> list[dict[str, Any]]:
    serialized: list[dict[str, Any]] = []
    for server in servers:
        payload = stream_out(server).model_dump(mode="json")
        payload["url"] = _normalize_static_stream_url(str(payload["url"]))
        serialized.append(payload)
    return serialized


def _serialize_stats(raw_stats: Any) -> list[dict[str, Any]]:
    if isinstance(raw_stats, list):
        return [
            StatItemOut.model_validate(item).model_dump(mode="json")
            for item in raw_stats
        ]
    return [item.model_dump(mode="json") for item in _stats_out(raw_stats)]


def _serialize_lineup(players: Sequence[Any]) -> list[dict[str, Any]]:
    return [
        LineupPlayerOut.model_validate(
            player.model_dump() if hasattr(player, "model_dump") else player
        ).model_dump(mode="json")
        for player in players
    ]


def _serialize_events(events: Sequence[Any], match_id: str) -> list[dict[str, Any]]:
    serialized: list[dict[str, Any]] = []
    for idx, event in enumerate(events, start=1):
        raw = event.model_dump() if hasattr(event, "model_dump") else dict(event)
        if not raw.get("id"):
            raw["id"] = f"ev_{match_id}_{idx}"
        serialized.append(MatchEventOut.model_validate(raw).model_dump(mode="json"))
    return serialized


def _serialize_standings(standings: Sequence[Any]) -> list[dict[str, Any]]:
    return [
        StandingRowOut.model_validate(row).model_dump(mode="json")
        for row in standings
    ]


def _coerce_override_streams(raw_streams: Sequence[Any]) -> list[StreamServer]:
    streams: list[StreamServer] = []
    for idx, entry in enumerate(raw_streams, start=1):
        data = dict(entry) if isinstance(entry, dict) else {}
        url = str(data.get("url") or "").strip()
        if not url:
            continue
        streams.append(
            StreamServer(
                id=str(data.get("id") or f"ovr_srv_{idx}"),
                server_name=str(data.get("server_name") or f"سيرفر {idx}"),
                url=url,
                type=str(data.get("type") or "iframe"),
                is_active=bool(data.get("is_active", True)),
                quality=data.get("quality"),
                sandbox=data.get("sandbox"),
            )
        )
    return streams


def _load_match_overrides(
    overrides_path: Path | str | None = DEFAULT_OVERRIDES_PATH,
    admin_db_path: Path | str | None = None,
) -> dict[str, dict[str, Any]]:
    """Load committed static match overrides and optional local AdminStore overrides."""
    merged: dict[str, dict[str, Any]] = {}

    if overrides_path:
        path = Path(overrides_path)
        if path.exists():
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                raw_matches = raw.get("matches", {}) if isinstance(raw, dict) else {}
                if isinstance(raw_matches, dict):
                    for match_id, entry in raw_matches.items():
                        if isinstance(entry, dict):
                            merged[str(match_id)] = dict(entry)
            except (OSError, ValueError) as exc:
                logger.warning("Failed to read %s: %s", path, exc)

    env_db = os.environ.get("LIVE_SCORE_DB_PATH", "").strip()
    resolved_db = Path(admin_db_path) if admin_db_path is not None else (Path(env_db) if env_db else DEFAULT_ADMIN_DB_PATH)
    if resolved_db.exists():
        store: AdminStore | None = None
        try:
            store = AdminStore(resolved_db)
            for mid, ov in store.list_overrides().items():
                entry = dict(merged.get(str(mid), {}))
                for field in ("home_score", "away_score", "status", "channel", "commentator"):
                    val = getattr(ov, field, None)
                    if val is not None:
                        entry[field] = val
                merged[str(mid)] = entry
            for mid, streams in store.list_all_streams().items():
                entry = dict(merged.get(str(mid), {}))
                entry["streams"] = [s.model_dump() for s in streams]
                merged[str(mid)] = entry
        except Exception as exc:  # noqa: BLE001 - keep static export resilient
            logger.warning("AdminStore unavailable at %s: %s", resolved_db, exc)
        finally:
            if store is not None:
                try:
                    store.close()
                except Exception:
                    pass

    return merged


def _apply_match_overrides(base_match: Match, override_entry: dict[str, Any] | None) -> Match:
    """Apply broadcast metadata, custom stream servers, and optional score overrides."""
    if not override_entry:
        return base_match

    updates: dict[str, Any] = {}
    for field in ("channel", "commentator", "home_score", "away_score"):
        if override_entry.get(field) is not None:
            updates[field] = override_entry[field]
    if override_entry.get("status") is not None:
        raw_status = override_entry["status"]
        updates["status"] = raw_status if isinstance(raw_status, MatchStatus) else MatchStatus(str(raw_status))

    updated_match = base_match.model_copy(update=updates) if updates else base_match
    custom_streams = _coerce_override_streams(override_entry.get("streams") or [])
    if custom_streams:
        seen_urls = {s.url for s in custom_streams}
        merged_streams = list(custom_streams) + [s for s in updated_match.stream_servers if s.url not in seen_urls]
        updated_match = updated_match.model_copy(
            update={"stream_servers": merged_streams, "is_admin_override": True}
        )
    elif updates:
        updated_match = updated_match.model_copy(update={"is_admin_override": True})
    return updated_match


def _extract_verified_stream_slug(servers: Sequence[StreamServer]) -> str | None:
    """Return the first verified AlbaPlayer slug present in existing stream servers."""
    for server in servers or ():
        slug = ChannelStreamMapper.extract_slug_from_url(getattr(server, "url", None))
        if slug:
            return slug
    return None


def _resolve_match_stream_slug(match: Match, override_channel: str | None = None) -> str | None:
    """Resolve the active stream slug, preferring manual overrides then verified kooralive slugs."""
    if override_channel:
        return ChannelStreamMapper.normalize_slug(override_channel)
    verified_slug = _extract_verified_stream_slug(match.stream_servers)
    if verified_slug:
        return verified_slug
    return ChannelStreamMapper.normalize_slug(match.channel)


def _discover_major_channel_cache(
    fixture_map: Mapping[str, Any],
    overrides: Mapping[str, dict[str, Any]],
    now: datetime,
    *,
    discover_fn: Any = discover_clean_channel_servers,
    window_minutes: int = 60,
) -> dict[str, list[StreamServer]]:
    """Probe each active broadcast channel once across eligible major-league matches."""
    slug_to_channel: dict[str, str] = {}
    for item in (fixture_map or {}).values():
        match = item.match if isinstance(item, MatchDetail) else item
        override = overrides.get(str(match.id)) or {}
        if override.get("streams"):
            continue
        override_channel = str(override.get("channel") or "").strip() or None
        channel = str(override_channel or match.channel or "").strip()
        check_match = match.model_copy(update={"channel": channel}) if override_channel else match
        if not is_major_stream_match(check_match):
            continue
        if not should_hydrate_channel_stream(check_match, now=now, window_minutes=window_minutes):
            continue
        slug = _resolve_match_stream_slug(check_match, override_channel=override_channel)
        if not slug:
            continue
        probe_target = slug if ChannelStreamMapper.normalize_slug(channel) != slug else (channel or slug)
        if slug not in slug_to_channel:
            slug_to_channel[slug] = probe_target

    if not slug_to_channel:
        return {}

    results: dict[str, list[StreamServer]] = {}
    def _probe(entry: tuple[str, str]) -> tuple[str, list[StreamServer]]:
        slug, ch_name = entry
        try:
            return slug, list(discover_fn(ch_name) or [])
        except Exception as exc:  # noqa: BLE001 - discovery is best-effort
            logger.debug("Stream discovery failed for %s: %s", slug, exc)
            return slug, []

    with ThreadPoolExecutor(max_workers=min(4, len(slug_to_channel))) as pool:
        for slug, servers in pool.map(_probe, slug_to_channel.items()):
            if servers:
                results[slug] = servers
    return results


def _serialize_match_entry(
    item: MatchDetail | Match,
    now: datetime,
    zone: Any,
    override_entry: dict[str, Any] | None = None,
    discovered_channels: Mapping[str, list[StreamServer]] | None = None,
    major_window_minutes: int = 60,
) -> dict[str, Any]:
    detail = item if isinstance(item, MatchDetail) else MatchDetail(match=item)
    base_match = detail.match
    if base_match.kickoff_time.tzinfo is None:
        base_match = base_match.model_copy(
            update={"kickoff_time": _ensure_utc(base_match.kickoff_time)}
        )

    resolved_match = PriorityResolver.resolve(api_match=base_match, now=now)
    resolved_match = _apply_match_overrides(resolved_match, override_entry)
    override_channel = str((override_entry or {}).get("channel") or "").strip() or None

    # Widen stream hydration to 60m before kickoff for major-league fixtures when discover_streams is enabled
    if discovered_channels is not None and not (override_entry and override_entry.get("streams")):
        slug = _resolve_match_stream_slug(resolved_match, override_channel=override_channel)
        if (resolved_match.channel or slug) and is_major_stream_match(resolved_match) and should_hydrate_channel_stream(
            resolved_match, now=now, window_minutes=major_window_minutes
        ):
            discovered = list(discovered_channels.get(slug or "", []))
            existing_slug = _extract_verified_stream_slug(resolved_match.stream_servers)
            if override_channel and slug and existing_slug and existing_slug != slug:
                base_servers = ChannelStreamMapper.get_servers_for_slug(slug)
            else:
                base_servers = (
                    list(resolved_match.stream_servers)
                    or ChannelStreamMapper.get_servers_for_slug(slug)
                    or ChannelStreamMapper.get_servers(resolved_match.channel)
                )
            if discovered:
                seen_urls = {s.url for s in discovered}
                merged = discovered + [s for s in base_servers if _normalize_static_stream_url(s.url) not in seen_urls]
                resolved_match = resolved_match.model_copy(update={"stream_servers": merged})
            elif not resolved_match.stream_servers or (override_channel and slug and existing_slug != slug):
                resolved_match = resolved_match.model_copy(update={"stream_servers": base_servers})

    card = build_match_card(resolved_match, now, zone).model_dump(mode="json")
    card["servers"] = _serialize_servers(resolved_match.stream_servers)
    card["home_lineup"] = _serialize_lineup(detail.home_lineup)
    card["away_lineup"] = _serialize_lineup(detail.away_lineup)
    card["home_formation"] = detail.home_formation
    card["away_formation"] = detail.away_formation
    card["events"] = _serialize_events(detail.events, resolved_match.id)
    card["stats"] = _serialize_stats(detail.stats)
    card["standings"] = _serialize_standings(detail.standings)
    return card


def _should_hydrate_detail(detail: MatchDetail, now: datetime) -> bool:
    match = detail.match
    if match.is_live:
        return True
    kickoff = _ensure_utc(match.kickoff_time)
    return (now - timedelta(hours=12)) <= kickoff <= (now + timedelta(hours=24))


def _hydrate_catalog_details(
    catalog: LiveFixturesCatalog,
    fixture_map: dict[str, Any],
    now: datetime,
) -> dict[str, Any]:
    """Best-effort hydration of lineups, events, stats, standings, and channels."""
    updated = dict(fixture_map)
    targets = [
        (match_id, detail)
        for match_id, detail in updated.items()
        if isinstance(detail, MatchDetail) and _should_hydrate_detail(detail, now)
    ]
    if not targets:
        return updated

    def _hydrate_one(entry: tuple[str, MatchDetail]) -> tuple[str, MatchDetail]:
        match_id, base_detail = entry
        hydrated = base_detail
        try:
            fetched = catalog.get_detail(match_id, now)
            if isinstance(fetched, MatchDetail):
                hydrated = fetched
        except Exception as exc:  # noqa: BLE001 - best-effort hydration
            logger.debug("Detail hydration skipped for %s: %s", match_id, exc)
        try:
            catalog._enrich_broadcast_meta(hydrated.match, now)
        except Exception:  # noqa: BLE001 - best-effort channel enrichment
            pass
        return match_id, hydrated

    with ThreadPoolExecutor(max_workers=min(6, len(targets))) as pool:
        for match_id, hydrated in pool.map(_hydrate_one, targets):
            updated[match_id] = hydrated
    return updated


def _write_json_atomic(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(path.name + ".tmp")
    temp_path.write_text(content, encoding="utf-8")
    os.replace(temp_path, path)


def export_static_matches_json(
    target_path: Path | str | None = None,
    now: datetime | None = None,
    *,
    timezone_name: str = DEFAULT_TIMEZONE,
    force_refresh: bool = False,
    hydrate_details: bool = False,
    overrides_path: Path | str | None = DEFAULT_OVERRIDES_PATH,
    admin_db_path: Path | str | None = None,
    discover_streams: bool = False,
    discover_fn: Any = discover_clean_channel_servers,
    fetch_highlights: bool = False,
) -> int:
    """Export fixtures and streaming servers to static JSON; return match count."""
    current_now = _ensure_utc(now or datetime.now(timezone.utc))
    zone, timezone_label = resolve_timezone(timezone_name)
    overrides = _load_match_overrides(overrides_path=overrides_path, admin_db_path=admin_db_path)

    catalog = create_catalog(current_now)
    if catalog is not None:
        if force_refresh and isinstance(catalog, LiveFixturesCatalog):
            catalog.refresh(current_now, force=True)
        fixture_map = catalog.fixture_map(current_now)
        if hydrate_details and isinstance(catalog, LiveFixturesCatalog):
            fixture_map = _hydrate_catalog_details(catalog, fixture_map, current_now)
    else:
        fixture_map = {d.match.id: d for d in build_demo_fixtures(current_now)}

    discovered_channels: dict[str, list[StreamServer]] | None = None
    if discover_streams:
        discovered_channels = _discover_major_channel_cache(
            fixture_map or {},
            overrides,
            current_now,
            discover_fn=discover_fn,
            window_minutes=60,
        )

    serialized_matches = [
        _serialize_match_entry(
            item,
            current_now,
            zone,
            overrides.get(str(item.match.id if isinstance(item, MatchDetail) else item.id)),
            discovered_channels=discovered_channels,
        )
        for item in (fixture_map or {}).values()
    ]
    serialized_matches.sort(key=lambda m: (m["kickoff_time_utc"], m["id"]))

    if fetch_highlights:
        try:
            from live_score.domain.highlight_aggregator import attach_official_highlights

            enriched_count = attach_official_highlights(serialized_matches)
            logger.info("Attached official highlights to %d matches", enriched_count)
        except Exception as exc:  # noqa: BLE001 - keep static export resilient
            logger.warning("Highlight enrichment skipped: %s", exc)

    payload = {
        "date": current_now.astimezone(zone).date().isoformat(),
        "timezone": timezone_name,
        "timezone_label_ar": timezone_label,
        "updated_at": _utc_iso(current_now),
        "count": len(serialized_matches),
        "matches": serialized_matches,
    }
    encoded = json.dumps(payload, ensure_ascii=False, indent=2)

    destinations = (
        [Path(target_path)]
        if target_path is not None
        else [DEFAULT_OUTPUT_PATH, SECONDARY_OUTPUT_PATH]
    )
    for dest in destinations:
        _write_json_atomic(dest, encoded)

    return len(serialized_matches)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Export matches and stream servers to static JSON."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional target JSON path (defaults to frontend/public/data/matches.json).",
    )
    parser.add_argument(
        "--refresh",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Force synchronous live catalog refresh before exporting.",
    )
    parser.add_argument(
        "--hydrate-details",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Hydrate lineups, events, stats, standings, and channel metadata.",
    )
    parser.add_argument(
        "--discover-streams",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Probe live/imminent major-league channels for clean stream players.",
    )
    parser.add_argument(
        "--fetch-highlights",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Fetch official YouTube RSS highlights and attach embeddable/preview cards.",
    )
    args = parser.parse_args(argv)
    discover_flag = args.discover_streams if args.discover_streams is not None else args.hydrate_details
    highlights_flag = args.fetch_highlights if args.fetch_highlights is not None else args.hydrate_details

    count = export_static_matches_json(
        target_path=args.output,
        force_refresh=args.refresh,
        hydrate_details=args.hydrate_details,
        discover_streams=discover_flag,
        fetch_highlights=highlights_flag,
    )
    saved_path = args.output or DEFAULT_OUTPUT_PATH
    print(f"Exported {count} matches to {saved_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
