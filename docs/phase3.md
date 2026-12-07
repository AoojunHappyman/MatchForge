# MatchForge — Phase 3

## Data Warehouse & REST API

Prerequisite: Phase 1 and Phase 2 completed.

## 1. Objective

Load validated Silver dimensions and Gold analytics tables into PostgreSQL and expose football analytics through a read-only REST API.

Reuse existing architecture, configuration, logging, validation, and Spark utilities.

## 2. Scope

In scope:

- PostgreSQL data warehouse
- Database schema and migrations
- Spark JDBC loading
- Transactional data publication
- REST API
- Filtering, sorting, pagination
- API documentation
- Integration testing

Out of scope:

- Frontend
- Authentication
- Machine learning
- Kafka
- Airflow
- Cloud deployment
- Unrelated refactoring

## 3. Technology Stack

- Existing Python and PySpark environment
- PostgreSQL
- PostgreSQL JDBC driver
- FastAPI
- SQLAlchemy
- Psycopg
- Pydantic
- Alembic
- Docker Compose
- Pytest

Use compatible pinned dependencies. Do not unnecessarily upgrade existing dependencies.

## 4. Data Warehouse

Inspect actual Silver and Gold schemas before implementation.

Use a lightweight star-schema-inspired analytics model.

### Dimension Tables

| Table | Grain |
|---|---|
| dim_competitions | Competition and season |
| dim_teams | Football team |
| dim_players | Football player |
| dim_matches | Football match |

### Fact Tables

| Table | Source |
|---|---|
| fact_player_match_stats | Gold player_match_stats |
| fact_team_match_stats | Gold team_match_stats |
| fact_player_tournament_stats | Gold player_tournament_stats |
| fact_team_tournament_stats | Gold team_tournament_stats |

Requirements:

- Preserve existing source identifiers.
- Define primary and foreign keys.
- Preserve Gold metric definitions and precision.
- Preserve meaningful null values.
- Create indexes based on actual API query patterns.
- Use Alembic for migrations.
- Document table mappings and constraints.

Do not recalculate football metrics inside the API.

Gold remains the authoritative analytics source.

## 5. Data Loading Pipeline

Implement Spark-to-PostgreSQL loading using JDBC.

Requirements:

- Read validated Parquet datasets.
- Validate schema compatibility.
- Load dimensions before facts.
- Use staging tables.
- Validate row counts and key uniqueness.
- Publish staged data transactionally.
- Use safe upserts or scope-aware replacement.
- Remove stale records within the explicitly replaced scope.
- Preserve data outside the selected competition and season.
- Avoid duplicate records.
- Roll back failed publication.
- Record execution duration and row counts.

Do not use destructive overwrite against production tables.

Repeated loads of the same dataset must produce equivalent database contents.

Add a warehouse command to the existing pipeline CLI.

    python -m {existing_package}.pipeline.runner warehouse

Reuse existing configuration and competition/season options.

## 6. REST API

Use FastAPI with versioned routes.

Base path:

    /api/v1

### System

    GET /health
    GET /api/v1/metadata

### Competitions

    GET /api/v1/competitions
    GET /api/v1/competitions/{competition_id}/seasons

### Players

    GET /api/v1/players
    GET /api/v1/players/{player_id}
    GET /api/v1/players/{player_id}/stats
    GET /api/v1/players/{player_id}/matches

### Teams

    GET /api/v1/teams
    GET /api/v1/teams/{team_id}
    GET /api/v1/teams/{team_id}/stats
    GET /api/v1/teams/{team_id}/matches

### Matches

    GET /api/v1/matches
    GET /api/v1/matches/{match_id}
    GET /api/v1/matches/{match_id}/players
    GET /api/v1/matches/{match_id}/teams

### Analytics

    GET /api/v1/analytics/overview
    GET /api/v1/analytics/player-leaderboard
    GET /api/v1/analytics/team-leaderboard

Use competition_id and season_id filters for scoped statistics.

## 7. Filtering and Pagination

Support applicable parameters:

    competition_id
    season_id
    team_id
    player_id
    position
    min_minutes
    min_passes
    search
    sort_by
    sort_order
    page
    page_size

Defaults:

- page: 1
- page_size: 20
- maximum page_size: 100
- leaderboard min_minutes: 180

Requirements:

- Whitelist sortable fields.
- Use parameterized queries.
- Apply deterministic secondary sorting.
- Validate all request parameters.
- Return HTTP 404 for missing resources.
- Return HTTP 422 for invalid parameters.
- Return empty collections for valid filters with no results.

Do not expose arbitrary SQL execution.

## 8. API Response Format

Use consistent response schemas.

List response:

    {
      "data": [],
      "pagination": {
        "page": 1,
        "page_size": 20,
        "total": 0,
        "total_pages": 0
      }
    }

Single-resource response:

    {
      "data": {}
    }

Preserve null metrics. Do not convert missing statistics into zero.

Do not return NaN or Infinity in JSON.

Use response models and OpenAPI documentation.

## 9. Backend Structure

Adapt to the existing repository.

    src/{existing_package}/
      warehouse/
        loader.py
        mappings.py
        validators.py
      api/
        main.py
        database.py
        config.py
        routers/
        schemas/
        services/
        repositories/

    migrations/
    tests/
    docs/
      PHASE_3.md
      warehouse_schema.md
      api_reference.md
      phase3_report.md

    docker-compose.yml
    .env.example

Separate API routes, validation, database access, and business logic.

Avoid unnecessary abstraction.

## 10. Configuration and Security

Use environment variables for database credentials.

    DATABASE_HOST
    DATABASE_PORT
    DATABASE_NAME
    DATABASE_USER
    DATABASE_PASSWORD
    API_HOST
    API_PORT
    CORS_ORIGINS

Requirements:

- Never commit credentials.
- Provide .env.example.
- Use connection pooling.
- Use restricted database permissions for the API.
- Configure CORS explicitly.
- Avoid exposing database errors to clients.
- Keep the local database inaccessible from public networks by default.

## 11. Testing

Test:

- Database migration
- Dimension and fact loading
- Referential integrity
- Source-to-target row reconciliation
- Metric reconciliation
- Duplicate prevention
- Scope-aware replacement
- Failed publication rollback
- API response schemas
- Filtering and sorting
- Pagination boundaries
- Missing resources
- Invalid parameters
- Null metric handling
- Existing Phase 1 and Phase 2 regression tests

Use small deterministic fixtures for automated tests.

Verify the real StatsBomb dataset separately.

## 12. Implementation Plan

### Step 1 — Inspect

Inspect existing code, Gold schemas, and Phase 2 reports. Identify blockers and reuse opportunities.

### Step 2 — Warehouse

Configure PostgreSQL, create migrations, constraints, indexes, and dimension/fact tables.

### Step 3 — Data Loading

Implement JDBC staging, transactional publication, reconciliation, and CLI integration.

### Step 4 — API

Implement FastAPI routes, response models, filters, pagination, and error handling.

### Step 5 — Verification

Load real data, execute all endpoints, run tests, benchmark representative queries, and update documentation.

## 13. Acceptance Criteria

- [ ] AC01: Phase 1 and Phase 2 remain functional.
- [ ] AC02: PostgreSQL starts using documented instructions.
- [ ] AC03: Database migrations execute successfully.
- [ ] AC04: Four dimensions and four fact tables are populated.
- [ ] AC05: Database metrics reconcile with source Gold tables.
- [ ] AC06: Primary and foreign key checks pass.
- [ ] AC07: Repeated loads do not create duplicate records.
- [ ] AC08: Failed loads preserve previously published data.
- [ ] AC09: All required REST endpoints work.
- [ ] AC10: Filtering, sorting, and pagination work.
- [ ] AC11: Invalid requests return appropriate HTTP errors.
- [ ] AC12: Swagger UI and OpenAPI documentation work.
- [ ] AC13: Secrets are excluded from Git.
- [ ] AC14: Automated tests and lint checks pass.
- [ ] AC15: Real-data execution results are documented.

## 14. Definition of Done

All mandatory acceptance criteria must be verified.

Document actual row counts, test results, API query performance, known limitations, and reproduction commands.

Mark unverified or blocked criteria explicitly.

Do not fabricate results.

Do not implement Phase 4.