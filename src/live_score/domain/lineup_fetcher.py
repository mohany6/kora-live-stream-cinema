# -*- coding: utf-8 -*-
"""Demo-match guard and live Official Starting XI fetcher (ESPN Summary + FotMob fallback)."""

from __future__ import annotations

from typing import Any, Callable, Mapping

import requests

DEMO_MATCH_IDS = frozenset({
    "match_clasico",
    "match_liverpool_city",
    "match_demo",
    "demo_match",
})
_DEMO_PREFIXES = ("demo_", "mock_", "sample_", "fake_", "test_match")

_ESPN_HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
_FOTMOB_HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

LEAGUE_AR_TO_ESPN_SLUG = {
    "دوري أبطال أوروبا": "uefa.champions",
    "الدوري الإنجليزي": "eng.1",
    "الدوري الإسباني": "esp.1",
    "دوري روشن السعودي": "ksa.1",
    "الدوري الإيطالي": "ita.1",
    "الدوري الألماني": "ger.1",
    "الدوري الفرنسي": "fra.1",
    "الدوري الأوروبي": "uefa.europa",
    "دوري المؤتمر الأوروبي": "uefa.europa.conf",
    "الدوري المصري": "egy.1",
    "سوبر ليغ التركي": "tur.1",
}


def is_demo_match(match: Any) -> bool:
    """Return True if a match dict or model represents a fallback/demo fixture."""
    if match is None:
        return True
    if isinstance(match, Mapping):
        raw_id = str(match.get("id") or "").strip().lower()
        if match.get("is_demo") or match.get("demo"):
            return True
    else:
        raw_id = str(getattr(match, "id", "") or "").strip().lower()
        if getattr(match, "is_demo", False) or getattr(match, "demo", False):
            return True

    if not raw_id:
        return True
    if raw_id in DEMO_MATCH_IDS:
        return True
    return any(raw_id.startswith(prefix) for prefix in _DEMO_PREFIXES)


def _empty_lineups(source: str = "none") -> dict[str, Any]:
    return {
        "confirmed": False,
        "source": source,
        "home": {"formation": "", "starters": [], "bench": []},
        "away": {"formation": "", "starters": [], "bench": []},
    }


def _normalize_player(
    name: Any,
    jersey: Any = "",
    position: Any = "",
    formation_place: int = 0,
    athlete_id: Any = "",
    headshot_url: Any = "",
) -> dict[str, Any]:
    clean_id = str(athlete_id or "").strip()
    clean_headshot = str(headshot_url or "").strip()
    if not clean_headshot and clean_id.isdigit():
        clean_headshot = (
            f"https://a.espncdn.com/combiner/i?img=/i/headshots/soccer/players/full/{clean_id}.png&w=180&h=130"
        )
    return {
        "name": str(name or "").strip(),
        "number": str(jersey or "").strip(),
        "position": str(position or "").strip().upper(),
        "formation_place": int(formation_place or 0),
        "athlete_id": clean_id,
        "headshot_url": clean_headshot,
    }


def parse_espn_summary_lineups(payload: Mapping[str, Any] | None) -> dict[str, Any]:
    """Parse ESPN soccer summary JSON (`rosters[]`) into normalized lineups.

    Marks `confirmed=True` strictly when BOTH teams have at least 11 starters.
    """
    if not isinstance(payload, Mapping):
        return _empty_lineups("espn")

    rosters = payload.get("rosters")
    if not isinstance(rosters, list) or len(rosters) < 2:
        return _empty_lineups("espn")

    parsed: dict[str, dict[str, Any]] = {}
    for idx, entry in enumerate(rosters[:2]):
        if not isinstance(entry, Mapping):
            continue
        side = str(entry.get("homeAway") or ("home" if idx == 0 else "away")).strip().lower()
        if side not in ("home", "away"):
            side = "home" if idx == 0 else "away"

        formation = str(entry.get("formation") or "").strip()
        team_obj = entry.get("team") if isinstance(entry.get("team"), Mapping) else {}
        team_id = str(team_obj.get("id") or "").strip()
        team_name = str(team_obj.get("displayName") or team_obj.get("name") or "").strip()
        starters: list[dict[str, Any]] = []
        bench: list[dict[str, Any]] = []

        for item in entry.get("roster") or []:
            if not isinstance(item, Mapping):
                continue
            athlete = item.get("athlete") if isinstance(item.get("athlete"), Mapping) else {}
            name = athlete.get("displayName") or athlete.get("fullName") or athlete.get("shortName") or ""
            if not str(name).strip():
                continue
            jersey = athlete.get("jersey") or item.get("jersey") or ""
            athlete_id = athlete.get("id") or item.get("athleteId") or ""
            hs_obj = athlete.get("headshot")
            headshot_url = hs_obj.get("href") if isinstance(hs_obj, Mapping) else (hs_obj if isinstance(hs_obj, str) else "")
            pos_obj = item.get("position") if isinstance(item.get("position"), Mapping) else athlete.get("position")
            pos_abbr = pos_obj.get("abbreviation") if isinstance(pos_obj, Mapping) else ""
            place = item.get("formationPlace") or 0
            try:
                place_int = int(place)
            except (TypeError, ValueError):
                place_int = 0

            player = _normalize_player(
                name,
                jersey=jersey,
                position=pos_abbr,
                formation_place=place_int,
                athlete_id=athlete_id,
                headshot_url=headshot_url,
            )
            if item.get("starter") is True:
                starters.append(player)
            else:
                bench.append(player)

        starters.sort(key=lambda p: (p["formation_place"] or 99, p["name"]))
        parsed[side] = {
            "team_id": team_id,
            "team_name": team_name,
            "formation": formation,
            "starters": starters,
            "bench": bench,
        }

    home = parsed.get("home", {"formation": "", "starters": [], "bench": []})
    away = parsed.get("away", {"formation": "", "starters": [], "bench": []})
    confirmed = len(home["starters"]) >= 11 and len(away["starters"]) >= 11
    return {
        "confirmed": confirmed,
        "source": "espn",
        "home": home,
        "away": away,
    }


def parse_fotmob_match_lineups(payload: Mapping[str, Any] | None) -> dict[str, Any]:
    """Parse FotMob `matchDetails` JSON into the same normalized lineup structure."""
    if not isinstance(payload, Mapping):
        return _empty_lineups("fotmob")

    content = payload.get("content") if isinstance(payload.get("content"), Mapping) else {}
    lineup = content.get("lineup") if isinstance(content.get("lineup"), Mapping) else payload.get("lineup")
    if not isinstance(lineup, Mapping):
        return _empty_lineups("fotmob")

    def _parse_side(team_obj: Any) -> dict[str, Any]:
        if not isinstance(team_obj, Mapping):
            return {"formation": "", "starters": [], "bench": []}
        formation = str(team_obj.get("formation") or "").strip()
        starters: list[dict[str, Any]] = []
        bench: list[dict[str, Any]] = []

        raw_starters = team_obj.get("starters") or []
        for idx, p in enumerate(raw_starters):
            if not isinstance(p, Mapping):
                continue
            name = p.get("name") or (p.get("name", {}) if isinstance(p.get("name"), Mapping) else "")
            if isinstance(name, Mapping):
                name = name.get("fullName") or name.get("lastName") or ""
            if not str(name).strip():
                continue
            starters.append(
                _normalize_player(
                    name,
                    jersey=p.get("shirtNumber") or p.get("shirt") or "",
                    position=p.get("positionStringShort") or p.get("usualPosition") or "",
                    formation_place=idx + 1,
                )
            )

        for p in team_obj.get("subs") or team_obj.get("bench") or []:
            if not isinstance(p, Mapping):
                continue
            name = p.get("name") or ""
            if isinstance(name, Mapping):
                name = name.get("fullName") or name.get("lastName") or ""
            if not str(name).strip():
                continue
            bench.append(
                _normalize_player(
                    name,
                    jersey=p.get("shirtNumber") or p.get("shirt") or "",
                    position=p.get("positionStringShort") or "",
                )
            )
        return {"formation": formation, "starters": starters, "bench": bench}

    home = _parse_side(lineup.get("homeTeam"))
    away = _parse_side(lineup.get("awayTeam"))
    confirmed = len(home["starters"]) >= 11 and len(away["starters"]) >= 11
    return {
        "confirmed": confirmed,
        "source": "fotmob",
        "home": home,
        "away": away,
    }


def _resolve_espn_slugs(competition: str = "", league_slug: str = "") -> list[str]:
    slugs: list[str] = []
    if league_slug.strip():
        slugs.append(league_slug.strip())
    comp = (competition or "").strip()
    for ar_name, slug in LEAGUE_AR_TO_ESPN_SLUG.items():
        if ar_name in comp and slug not in slugs:
            slugs.append(slug)
    if "all" not in slugs:
        slugs.append("all")
    return slugs


def fetch_match_lineups(
    match_id: str,
    *,
    competition: str = "",
    league_slug: str = "",
    fotmob_match_id: str = "",
    get_fn: Callable[..., Any] | None = None,
    timeout: int = 8,
) -> dict[str, Any]:
    """Fetch confirmed official lineups from ESPN Summary API with FotMob fallback."""
    clean_id = str(match_id or "").strip()
    if not clean_id or is_demo_match({"id": clean_id}):
        return _empty_lineups("blocked_demo")

    getter = get_fn or requests.get

    # 1. Primary: ESPN Soccer Summary API (numeric ESPN event IDs)
    if clean_id.isdigit():
        for slug in _resolve_espn_slugs(competition, league_slug):
            url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/summary"
            try:
                resp = getter(url, params={"event": clean_id}, headers=_ESPN_HEADERS, timeout=timeout)
                if getattr(resp, "status_code", 0) == 200:
                    parsed = parse_espn_summary_lineups(resp.json())
                    if parsed["confirmed"]:
                        return parsed
            except Exception:
                continue

    # 2. Secondary Fallback: FotMob Match Details API
    fm_id = str(fotmob_match_id or "").strip()
    if fm_id and fm_id.isdigit():
        try:
            resp = getter(
                "https://www.fotmob.com/api/matchDetails",
                params={"matchId": fm_id},
                headers=_FOTMOB_HEADERS,
                timeout=timeout,
            )
            if getattr(resp, "status_code", 0) == 200:
                parsed = parse_fotmob_match_lineups(resp.json())
                if parsed["confirmed"]:
                    return parsed
        except Exception:
            pass

    return _empty_lineups("unavailable")


def hydrate_match_lineups(
    match: Mapping[str, Any],
    *,
    get_fn: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    """Return a copy of `match` enriched with confirmed official lineups when available."""
    out = dict(match)
    if is_demo_match(out):
        out["lineups_confirmed"] = False
        return out

    # Respect explicit lineups_confirmed=False unless fetched live as confirmed
    existing_home = out.get("home_lineup") or []
    existing_away = out.get("away_lineup") or []
    if out.get("lineups_confirmed") is not False and len(existing_home) >= 11 and len(existing_away) >= 11:
        out["lineups_confirmed"] = True
        return out

    fetched = fetch_match_lineups(
        str(out.get("id") or ""),
        competition=str(out.get("competition") or ""),
        league_slug=str(out.get("league_slug") or ""),
        fotmob_match_id=str(out.get("fotmob_match_id") or ""),
        get_fn=get_fn,
    )
    out["lineups_confirmed"] = bool(fetched["confirmed"])
    out["lineups_source"] = fetched["source"]
    if fetched["confirmed"]:
        # Guard against team-ID mismatch or swapped home/away order
        exp_h = str(out.get("home_team_id") or "").strip()
        exp_a = str(out.get("away_team_id") or "").strip()
        got_h = str(fetched["home"].get("team_id") or "").strip()
        got_a = str(fetched["away"].get("team_id") or "").strip()
        home_side = fetched["home"]
        away_side = fetched["away"]
        if exp_h and exp_a and got_h and got_a:
            if got_h == exp_a and got_a == exp_h:
                home_side, away_side = away_side, home_side
            elif {got_h, got_a} != {exp_h, exp_a}:
                out["lineups_confirmed"] = False
                out["lineups_source"] = "team_mismatch_blocked"
                return out

        out["home_lineup"] = home_side["starters"]
        out["away_lineup"] = away_side["starters"]
        out["home_bench"] = home_side["bench"]
        out["away_bench"] = away_side["bench"]
        if home_side["formation"]:
            out["home_formation"] = home_side["formation"]
        if away_side["formation"]:
            out["away_formation"] = away_side["formation"]
    return out
