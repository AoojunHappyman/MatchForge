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
Overview accepts competition/season filters and returns counts and sums of published
Gold goals, xG and shots. It does not redefine metric formulas.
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
Authentication and write APIs remain outside scope.

## Phase 4 additive fields and routes

- Entity/fact rows add nullable `media`, `team_media`, `home_team_media`,
  `away_team_media` and `opponent_team_media` where relevant. Assets include
  `image_url`, `source_url`, `license`, `license_url`, `author`, `attribution`,
  `asset_type`, and `external_entity_id`. Only verified primary licensed assets
  on approved hosts are returned. Lookups are batched across the current page.
- Match rows add home/away team names; facts add opponent names and flags.
- `stage` filters `dim_matches.competition_stage` exactly; inapplicable use is 422.
- `GET /api/v1/analytics/options?competition_id=43&season_id=106` returns actual
  distinct `positions` and `stages` for controls.
- `GET /api/v1/metadata/data-lab` accepts optional competition/season context and
  returns publications, catalogue counts, linked successful runs, sanitized
  quality checks, benchmarks and media coverage. Missing reports give empty
  evidence lists, never inferred success.
- Overview adds `players_indexed` (all retained warehouse player identities),
  `goals`, `xg`, and `shots`. Existing `players` remains scoped participating
  count: initially 829 indexed versus 680 participating players.

Existing routes, fields, pagination and football formulas remain unchanged.
Team tournament W/D/L excludes shootout decisions; separate shootout counts and
match-level final outcomes retain their original Gold meanings.
