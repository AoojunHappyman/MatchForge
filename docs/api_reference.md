# MatchForge REST API v1

Start: `python -m pitchiq.api.main`. Default http://127.0.0.1:8000.
Interactive Swagger: /docs; machine-readable schemas: /openapi.json.
The API uses a separate SELECT-only PostgreSQL login and does not calculate
football metrics. Gold-derived values and nulls are returned unchanged.

| GET route | Response |
|---|---|
| /health | {status: ok}; 503 if database unavailable |
| /api/v1/metadata | API version, metric source, publication lineage by scope |
| /api/v1/competitions | Competition-season dimension rows |
| /api/v1/competitions/{competition_id}/seasons | Seasons for an existing competition |
| /api/v1/players | Player dimension rows |
| /api/v1/players/{player_id} | One player |
| /api/v1/players/{player_id}/stats | Gold player tournament rows |
| /api/v1/players/{player_id}/matches | Gold player match rows |
| /api/v1/teams | Team dimension rows |
| /api/v1/teams/{team_id} | One team |
| /api/v1/teams/{team_id}/stats | Gold team tournament rows |
| /api/v1/teams/{team_id}/matches | Gold team match rows |
| /api/v1/matches | Match dimension rows |
| /api/v1/matches/{match_id} | One match |
| /api/v1/matches/{match_id}/players | Participating player match rows |
| /api/v1/matches/{match_id}/teams | Team match rows |
| /api/v1/analytics/overview | Distinct matches, teams and participating players |
| /api/v1/analytics/player-leaderboard | Player tournament rows, defaults goals descending |
| /api/v1/analytics/team-leaderboard | Team tournament rows, defaults xG descending |

Lists return `{data: [...], pagination: {page, page_size, total, total_pages}}`.
Single resources return `{data: {...}}`. Health is a system response.
Every source table has a typed Pydantic row schema in OpenAPI. No NaN/Infinity
is emitted; database checks and response models reject nonfinite metrics.

## Parameters

- competition_id, season_id, team_id, player_id: positive integers where applicable.
  Statistics can span scopes unless filters are supplied; tournament rows remain
  separate by team/competition/season.
- position: exact source position name (position_name at match grain,
  primary_position at tournament grain).
- min_minutes: finite nonnegative number; player leaderboard default 180.
- min_passes: nonnegative integer; no API default threshold.
- search: literal case-insensitive substring of name columns, maximum 100 characters.
  Wildcards are escaped and values bound, not interpolated.
- sort_by: whitelist of columns in the returned table; unknown fields return 422.
- sort_order: asc or desc. Nulls sort last; remaining primary-key fields break ties.
- page: minimum/default 1. page_size: 1–100, default 20.

Dimensions support direct filters and applicable membership filters.
Scoped players use participating player tournament facts; an unused roster
player remains available in the unfiltered player dimension but has no appearance.
Match team filters check either home or away; player filters use player-match facts.
Overview accepts competition/season filters and returns counts, not recalculated metrics.
Inapplicable filters and unknown collection parameters return 422.

Missing resource IDs (including nested resource routes) return 404.
Valid filters with no rows, or pages beyond the end, return an empty collection.
Invalid IDs, pagination, thresholds and sort fields return 422.
Database failures return generic 503 without database details.
Only GET routes are provided; there is no arbitrary SQL endpoint.

## Examples

```text
/api/v1/analytics/player-leaderboard?competition_id=43&season_id=106&sort_by=xg_per90&sort_order=desc&min_minutes=180
/api/v1/players/5503/matches?sort_by=match_date&page_size=20
/api/v1/analytics/team-leaderboard?competition_id=43&season_id=106&sort_by=xg_difference&sort_order=desc
/api/v1/players?search=Messi
```

CORS is restricted to the comma-separated CORS_ORIGINS environment setting.
No frontend, authentication, write API or Phase 4 components are included.
