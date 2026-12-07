# Phase 3 engineering report

Date: 2026-12-07 (Asia/Bangkok). Specification: docs/phase3.md.
Phase 3 implements PostgreSQL, Spark JDBC loading and a read-only FastAPI service.
No Phase 4 work. Gold metric definitions and Phase 1/2 outputs are unchanged.

## Checklist

- [x] Inspect existing utilities, source contracts and actual published Phase 2 output.
- [x] Configure PostgreSQL, migrations, constraints and query indexes.
- [x] Implement JDBC staging, exact reconciliation and transactional scope replacement.
- [x] Implement versioned API routes, typed responses, filters and pagination.
- [x] Load real data twice and verify database equality.
- [x] Exercise all required endpoints over HTTP and measure representative queries.
- [x] Complete combined Phase 1–3 tests and final lint checks.
- [x] Document commands, artifacts and known limitations.

## Runtime and source

Windows; Python 3.11.14; Spark 3.5.7; Java 17.0.21.1;
PostgreSQL 18.6; JDBC 42.7.8.
Direct Python dependencies are pinned in requirements.txt/requirements-dev.txt;
existing Spark, requests, PyYAML, pytest and Ruff pins were retained.
Pip dependency consistency check passes.

Input is real StatsBomb World Cup 2022, competition 43 / season 106, 64 matches.
Source revision: `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`.
Silver run: `edeec1b2d6eb427abdb8891fda2b0f18`.
Gold run: `2c65eaa7f6a8408fbcd02e2c4dc639e4`.

Native PostgreSQL was initialized in .runtime/postgres on 127.0.0.1:55432.
Docker Compose configuration validates, but Docker's Linux daemon was not
running; Compose container startup was not verified. Native startup/migrations
and all database tests were executed against real PostgreSQL.

## Implementation

The warehouse uses existing configuration, CLI scope selection, Spark factory,
logging and run-report utilities. Four dimensions project existing Silver
contracts; four facts copy Gold values unchanged. No Pandas or production mock
data is used. Frozen version-0001 contracts define SQLAlchemy metadata and typed
API responses; Alembic manages migrations.

Each load validates source publication lineage, schemas, counts and keys, writes
a separate staging schema through Spark JDBC, then reads it back and compares
every field in both directions. An advisory-locked database transaction replaces
only explicitly selected competition-season match/fact rows, inserts dimensions,
checks foreign keys and updates lineage metadata. Failed publication rolls back
deletions and inserts together. Shared player/team descriptions are never silently
changed across scopes. Partial match-limit publications are rejected.

The API uses a separate SELECT-only role, pooled connections and repeatable-read
queries. Parameters are validated and bound; sortable fields are whitelisted;
primary-key tie-breakers make pagination deterministic. It returns Gold metrics
without recalculation, preserves NULL, and rejects nonfinite metrics.
See [warehouse schema/setup](warehouse_schema.md) and [API reference](api_reference.md).

## Actual data loading results

| Run | ID | CLI wall time | Result |
|---|---|---:|---|
| First full load | cd3779f9aaa0459e8d367e911001eea9 | 23.223 s | SUCCESS |
| Repeat, explicit 43/106 scope | 4e50c1c55f374d80a1ef9d3c63ca8ccf | 22.624 s | SUCCESS |

Both used config/local-low-memory.yaml, local[1], 512 MB Spark driver and
one JDBC writer connection. Durations are local observations, not scale benchmarks.

| PostgreSQL table | Rows |
|---|---:|
| dim_competitions | 1 |
| dim_teams | 32 |
| dim_players | 829 |
| dim_matches | 64 |
| fact_player_match_stats | 1,995 |
| fact_team_match_stats | 128 |
| fact_player_tournament_stats | 680 |
| fact_team_tournament_stats | 32 |

All eight canonical, primary-key-ordered database hashes match between loads,
including every value and null. There are **17 validated foreign keys** and
**0 unvalidated constraints**. Primary keys prevent duplicate/non-null violations.
JDBC roundtrips preserve doubles exactly; no metric rounding occurs in loading.

Observed database totals: 172 team goals, 3 own goals, 1,453 shots,
155.89854193019994 xG and 68,515 pass attempts. They match Phase 2.
Real API Messi tournament row: 7 goals, 3 assists, xG 6.031649225,
xA 2.445524903 and 791.2343999999999 minutes (source precision preserved).

Artifacts (local, git-ignored):

- reports/warehouse/cd3779f9aaa0459e8d367e911001eea9.json
- reports/warehouse/4e50c1c55f374d80a1ef9d3c63ca8ccf.json
- reports/warehouse/baseline.json
- reports/warehouse/inspection.json
- reports/pipeline/<run_id>.json
- .runtime/warehouse-first.log and .runtime/warehouse-repeat.log

Initial setup encountered a missing Maven .sha256 sidecar; setup now verifies
the published .sha1 and records SHA-256 locally. A preflight attempt before the
driver was available failed without publishing. The successful loads above used
the verified driver.

## API execution and timing

A real Uvicorn process ran on 127.0.0.1:8000 using the restricted database login.
All **19 required endpoints**, plus /docs and /openapi.json, returned HTTP 200
against the real warehouse. Inspection records each response status and timing.

Ten sequential HTTP samples per representative query after endpoint warm-up:

| Query | Median | Maximum |
|---|---:|---:|
| Player leaderboard, competition 43 / season 106 | 6.825 ms | 9.726 ms |
| Messi match statistics | 6.534 ms | 7.466 ms |
| Analytics overview | 5.609 ms | 6.781 ms |

These are local roundtrip timings with a warm pool and uncontrolled OS/DB cache;
they are not concurrency or production performance claims.

## Automated verification

Phase 3 targeted suite: **38 passed in 54.70 s**.
It creates a separate randomly named PostgreSQL test database, upgrades,
downgrades and upgrades migrations, writes deterministic fixtures through JDBC,
then removes the test database. Production data is not used as test fixtures.

Coverage includes exact values/nulls, repeated publication, invalid schema,
duplicate keys, FK failure after production deletions with full rollback, stale
row removal and preservation of a second competition-season, all endpoints,
422/404 behavior, NaN/Infinity input rejection, literal search, sorting,
pagination and denied API-role writes.

Combined Phase 1–3 regression result: **76 passed, 0 failed, 0 skipped in
259.43 seconds**. One nonfatal TestClient deprecation warning.
Ruff check passes; Ruff format check reports 57 files already formatted.
Pip check reports no broken requirements; git diff whitespace check passes.
Docker Compose configuration validation passes.
Evidence: reports/phase3-tests.xml and reports/phase3-all-tests.xml.

## Acceptance criteria

| AC | Status | Evidence |
|---|---|---|
| AC01 | PASS | All 38 existing Phase 1/2 tests pass; original artifacts preserved |
| AC02 | PASS | Native PostgreSQL startup executed using documented script |
| AC03 | PASS | Real migration plus upgrade/downgrade/upgrade integration test |
| AC04 | PASS | Four dimensions and four populated fact tables above |
| AC05 | PASS | Exact Parquet/JDBC equality and observed Gold metric totals |
| AC06 | PASS | PK enforcement, 17 validated FKs, negative FK test |
| AC07 | PASS | Repeat load produces identical hashes for all eight tables |
| AC08 | PASS | Failed FK publication rolls back previous deletes/inserts |
| AC09 | PASS | All 19 required endpoints return 200 on real data |
| AC10 | PASS | Scope/entity/position/search/threshold/sort/pagination tests |
| AC11 | PASS | Missing resources 404, invalid requests 422 |
| AC12 | PASS | Swagger HTML and typed OpenAPI served successfully |
| AC13 | PASS | .env, database files and generated reports excluded from Git |
| AC14 | PASS | Combined 76 tests pass; lint, formatting and dependency checks pass |
| AC15 | PASS | Real counts, timings, artifacts and limitations recorded |

## Reproduction

Existing runtime and full validated Silver/Gold are required:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
. ./scripts/environment.ps1
python -m pip install -r requirements-dev.txt
python scripts/start_local_postgres.py
python scripts/setup_jdbc.py
python -m alembic upgrade head
python scripts/setup_api_role.py
python -m pitchiq.pipeline.runner warehouse --config config/local-low-memory.yaml

# In another terminal with the same runtime/environment:
python -m pitchiq.api.main

# Baseline creation is only needed once; it refuses to overwrite:
python scripts/inspect_warehouse.py --save-baseline
python -m pitchiq.pipeline.runner warehouse --config config/local-low-memory.yaml --competition-id 43 --season-id 106
python scripts/inspect_warehouse.py --compare-baseline --api-url http://127.0.0.1:8000

$env:MATCHFORGE_TEST_DATABASE = '1'
$env:PITCHIQ_TEST_CONFIG = 'config/local-low-memory.yaml'
python -m pytest -q --junitxml=reports/phase3-all-tests.xml
python -m ruff check .
python -m ruff format --check .
python -m pip check
docker compose config --quiet
```

For Docker instead of native PostgreSQL, configure .env from .env.example with
separate passwords and run docker compose up -d postgres before migrations.
Do not run both PostgreSQL alternatives on the same port.

## Files changed

New: src/pitchiq/warehouse/{settings,mappings,validators,loader}.py and
schema_v1.json; src/pitchiq/api/{main,config,database,routers,schemas,services,repositories}.py;
package initializers; migrations/env.py, migrations/versions/0001_warehouse.py,
alembic.ini, docker-compose.yml; scripts/{start_local_postgres,setup_jdbc,setup_api_role,inspect_warehouse}.py;
tests/integration/test_warehouse_api.py; docs/warehouse_schema.md,
docs/api_reference.md and this report. Supplied docs/phase3.md remains unchanged.

Small integration edits: runner.py (warehouse command), spark_session.py
(optional jars), tests/conftest.py (opt-in JDBC tests), requirements files,
pyproject.toml (packaged schema), .env.example, .gitignore and README links.

## Limitations and blockers

No current implementation blocker. Compose runtime remains unverified because
its daemon is unavailable; native PostgreSQL execution is verified.
API authentication and public deployment are explicitly outside Phase 3.

- Gold's existing 20 invalid position-interval warnings and stoppage-time convention
  remain unchanged; the warehouse/API do not invent replacement metrics.
- Complete competition-season replacement is supported; match-limit input is
  rejected to prevent a partial tournament from erasing a full publication.
- Unreferenced global team/player dimensions are retained. Conflicting updates
  to shared dimensions fail and require an explicit broader data-management policy.
- Windows Spark reports a nonfatal temp-directory cleanup warning for its loaded
  JDBC JAR; completed publications, exact reconciliation and process exit succeed.
- Hard termination can leave an isolated staging schema; normal failures clean it.
- PostgreSQL tests require MATCHFORGE_TEST_DATABASE=1 and a local role allowed to
  create/drop the isolated test database; otherwise those tests explicitly skip.
- The selected FastAPI/Starlette TestClient emits an httpx deprecation warning;
  the current pinned dependencies and HTTP tests work.
