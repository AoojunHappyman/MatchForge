# PostgreSQL warehouse

Gold is authoritative: JDBC copies values without recalculating football metrics.
Version 0001 contracts are frozen in `src/pitchiq/warehouse/schema_v1.json`.
SQLAlchemy metadata defines constraints/indexes; Alembic manages upgrade/downgrade.

| Table | Source | Primary key |
|---|---|---|
| dim_competitions | Silver competitions | competition_id, season_id |
| dim_teams | Silver teams | team_id |
| dim_players | Silver players | player_id |
| dim_matches | Silver matches | match_id |
| fact_player_match_stats | Gold player_match_stats | match_id, team_id, player_id |
| fact_team_match_stats | Gold team_match_stats | match_id, team_id |
| fact_player_tournament_stats | Gold player_tournament_stats | competition_id, season_id, team_id, player_id |
| fact_team_tournament_stats | Gold team_tournament_stats | competition_id, season_id, team_id |

Columns are the existing source contracts without operational lineage columns.
Silver integer/bigint/date/boolean/string become PostgreSQL
integer/bigint/date/boolean/text; Gold doubles become double precision, preserving
IEEE-754 values and meaningful NULL. See [Gold dictionary](gold_data_dictionary.md)
for every metric and formula. Own goals, shootouts, minutes and per-90 values
retain Phase 2 definitions exactly.

Seventeen foreign keys link competition-season, teams, players and matches.
Fact match references include competition_id/season_id so a match cannot be
attributed to a different scope. PKs are non-null; fact entity references are
non-null. Checks reject nonfinite doubles, negative basic counts/minutes/xG,
completed passes exceeding attempts, shots-on-target exceeding shots and invalid
pass percentages. Indexes support competition-season/team, player/scope,
match scope/date and entity-name ordering. PK indexes support resource lookups.

## Loading and publication

1. Require quality-PASS, full-scope Silver and Gold publications at the configured
   source revision and matching Silver run lineage. Reject match-limit inputs.
2. Project actual Parquet columns; validate exact types, non-null/unique keys and
   Gold publication row counts. Select requested competition-season scopes.
   Team dimensions follow selected matches; player dimensions follow selected
   lineups, including unused substitutes.
3. Create unique run-scoped staging schema and tables with types, PKs and checks.
   Load dimensions before facts using native Spark JDBC append (one connection,
   batch size 1,000).
4. Read staging back through JDBC; compare counts and every field using Spark
   exceptAll in both directions. No numeric rounding or NULL substitution.
5. Obtain a PostgreSQL transaction advisory lock. Delete facts and matches only
   within explicitly selected scopes, insert dimensions then facts, update
   publication metadata and commit together. FK failures roll back all changes.
6. Drop staging in finally; record run duration and counts using existing reports.

Competition dimensions are upserted. Shared player/team dimensions are inserted
if new; conflicting descriptions for an existing shared ID fail publication
instead of silently altering entities used outside the requested scope.
Global dimensions are retained even if no longer referenced. Stale match/fact
rows within the selected scope are removed. Other competition-seasons are
preserved. Metadata records the source Gold run and revision per published scope.

No destructive overwrite is used against production tables. A partial-match
publication cannot replace a complete competition-season. Readers use
repeatable-read transactions for internally consistent pagination/counts.
A hard process kill can leave an orphan stage_<run_id> schema; it does not expose
partial production facts. Cleanup of orphan schemas is an operator action.

## Startup and credentials

For a fresh checkout, follow [runtime setup](setup.md) first, create a new .venv
and install the repository with `pip install -r requirements-dev.txt -e .`.
The environment script only selects already installed runtimes; it does not
download Python, Java or Hadoop. Then:

```powershell
. ./scripts/environment.ps1
python -m pip install -r requirements-dev.txt
python scripts/setup_jdbc.py
```

Native Windows alternative (requires PostgreSQL binaries on PATH):

```powershell
python scripts/start_local_postgres.py
```

This generates a git-ignored .env with separate random passwords when absent,
initializes only .runtime/postgres, binds 127.0.0.1:55432, and creates the database.
Existing .env values are preserved. Stop this cluster using:

```powershell
pg_ctl -D .runtime/postgres -w stop
```

The supported Compose image is `postgres:18.6-alpine`, pinned to the PostgreSQL
version verified by the fresh-checkout warehouse and API tests. No image override
is required. Docker Compose alternative: copy .env.example to .env, replace both password
placeholders, and start `docker compose up -d postgres`. The port binds only
127.0.0.1. Native and Compose alternatives must not use the same port concurrently.
The Compose PostgreSQL data volume is persistent; do not remove it to rerun loads.

Then, for either alternative:

```powershell
python -m alembic upgrade head
python scripts/setup_api_role.py
python -m pitchiq.pipeline.runner warehouse --config config/local-low-memory.yaml
python -m pitchiq.api.main
```

DATABASE_* variables configure migration/loading credentials. API_DATABASE_USER
and API_DATABASE_PASSWORD are required separately; the API refuses writer or
superuser roles. The provisioning script grants SELECT, revokes public schema
creation and enables default read-only transactions. Both paths bootstrap a
local administrative owner; production credential/role management is outside scope.
SQLAlchemy uses bounded pools, timeout and pre-ping. Credentials are not placed
in pipeline YAML or logged reports. CORS_ORIGINS must be explicit, never '*'.

JDBC is pinned to PostgreSQL 42.7.8; setup downloads over HTTPS and verifies Maven's
published SHA-1, then prints SHA-256 for the local artifact. Spark 3.5 documentation:
[JDBC data source](https://downloads.apache.org/spark/docs/3.5.7/sql-data-sources-jdbc.html).
