# PitchIQ — Football Intelligence & Scouting Platform

> **Phase 4 web application:** [Frontend setup](docs/frontend_setup.md),
> [actual results and acceptance criteria](docs/phase4_report.md), and
> [media attribution](docs/media_attribution.md). The application is branded MatchForge.

> **MatchForge implementation:** Phase 1 code and execution evidence are available in
> [setup instructions](docs/setup.md), [implementation checklist](docs/implementation_plan.md),
> and [engineering report](docs/phase1_report.md). The original specification below is
> preserved. The CLI package remains `pitchiq`. Phase 2 Gold analytics are described in
> [the Gold dictionary](docs/gold_data_dictionary.md) and [Phase 2 report](docs/phase2_report.md).
> Phase 3: [warehouse setup](docs/warehouse_schema.md),
> [REST API](docs/api_reference.md), and [execution report](docs/phase3_report.md).

**Phase 1: Data Engineering Foundation**

Status: Ready for Development

Project Type: End-to-End Data Engineering  
Domain: Football Analytics & Scouting  
Primary Technology: Apache Spark (PySpark)

---

## 1. Project Overview

PitchIQ is a football intelligence and scouting platform designed to transform raw football event data into structured, reliable, and analytics-ready datasets.

The long-term objective is to build a football analytics platform that enables users to analyze player performance, evaluate team tactics, explore match events, and discover potential transfer targets using data-driven approaches.

Phase 1 focuses exclusively on building a scalable, reproducible, and maintainable data engineering foundation using PySpark and StatsBomb Open Data.

This project must demonstrate practical data engineering skills rather than simply displaying football statistics.

## 2. Instructions for Codex

Act as a Senior Data Engineer and Software Architect responsible for implementing Phase 1 of PitchIQ.

Before implementation:

- Inspect the existing repository and development environment.
- Identify existing files and avoid unnecessary modifications.
- Create an implementation plan and task checklist.
- Validate Python, Java, and Spark compatibility.
- Inspect the actual StatsBomb JSON structure before defining schemas.

During implementation:

- Write modular, maintainable, production-oriented Python code.
- Use PySpark as the primary data processing engine.
- Implement explicit schemas and type hints.
- Avoid unnecessary dependencies and overengineering.
- Do not use mock data in the production pipeline.
- Use synthetic fixtures only for automated testing.
- Implement error handling, structured logging, and data validation.
- Update the task checklist after completing each component.
- Execute tests and verify actual pipeline outputs.

Do not stop after generating boilerplate. Complete the implementation and validate the pipeline using real football data.

## 3. Phase 1 Objectives

- Build an automated football data ingestion pipeline.
- Download historical football data from StatsBomb Open Data.
- Implement Bronze and Silver data layers.
- Process nested JSON datasets using PySpark.
- Normalize football entities into structured tables.
- Validate schema, data types, and relationships.
- Store processed datasets using Apache Parquet.
- Implement configurable and reproducible pipeline execution.
- Establish automated testing and data quality reporting.
- Prepare analytics-ready datasets for Phase 2.

## 4. Phase 1 Scope

### In Scope

- Local Apache Spark environment
- StatsBomb data ingestion
- JSON processing
- Bronze Layer
- Silver Layer
- Schema management
- Data transformation
- Data validation
- Parquet storage
- Partitioning
- Logging
- Pipeline execution
- Automated testing
- Technical documentation

### Out of Scope

- Frontend dashboard
- REST API
- PostgreSQL integration
- Apache Airflow
- Machine Learning
- Match prediction
- Player recommendation models
- Real-time streaming
- Kafka
- Cloud deployment
- Gold Layer business aggregations
- StatsBomb 360 processing

These features will be implemented in later phases.

## 5. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.11 | Primary programming language |
| Apache Spark 3.5.x | Data processing engine |
| PySpark | DataFrame transformations |
| Spark SQL | Structured data processing |
| Java 17 | Spark runtime |
| Apache Parquet | Columnar data storage |
| Requests | Dataset ingestion |
| PyYAML | Pipeline configuration |
| Pytest | Automated testing |
| Ruff | Linting and code quality |
| GitHub Actions | Continuous integration |
| Docker | Optional reproducible environment |
| Git | Version control |

Pin compatible dependency versions in the requirements file.

The initial implementation must support local execution without requiring paid cloud services.

## 6. System Architecture

    StatsBomb Open Data
            |
            v
      Data Ingestion
      Python / HTTP
            |
            v
       Bronze Layer
        Raw JSON
            |
            v
      PySpark Processing
      - Schema validation
      - Data cleaning
      - JSON flattening
      - Deduplication
      - Normalization
            |
            v
      Data Quality Gate
         /       \
        /         \
      Valid      Invalid
        |           |
        v           v
    Silver Layer  Quarantine
       Parquet
        |
        v
    Future Gold Layer
        (Phase 2)

Architecture principles:

- Separate ingestion, transformation, validation, and storage.
- Preserve original source data.
- Never silently discard invalid records.
- Ensure repeated execution does not create duplicate records.
- Make pipeline configuration independent of business logic.
- Design for future expansion to additional football data providers.

## 7. Data Source

### StatsBomb Open Data

Official repository:

https://github.com/hudl/open-data

Use the official open-data repository as the primary data source.

Available source structure:

    data/
    ├── competitions.json
    ├── matches/
    │   └── {competition_id}/
    │       └── {season_id}.json
    ├── events/
    │   └── {match_id}.json
    ├── lineups/
    │   └── {match_id}.json
    └── three-sixty/

### Initial Dataset

Start with:

- Competition: FIFA World Cup
- Season: 2022
- Competition ID: 43
- Season ID: 106

Verify these identifiers against competitions.json before ingestion.

The initial dataset must contain:

- Competition metadata
- Match metadata
- Match events
- Team information
- Player information
- Match lineups

After the initial pipeline is validated, expand ingestion to additional competitions through configuration.

Do not assume every match or competition has the same optional attributes.

### Data Attribution

All data belongs to its respective providers.

Include StatsBomb attribution in project documentation and follow the current terms of use and attribution requirements.

Do not redistribute raw datasets publicly unless permitted.

## 8. Repository Structure

    PitchIQ/
    ├── .github/
    │   └── workflows/
    │       └── ci.yml
    ├── config/
    │   ├── pipeline.yaml
    │   └── data_sources.yaml
    ├── data/
    │   ├── bronze/
    │   │   └── statsbomb/
    │   ├── silver/
    │   ├── quarantine/
    │   └── metadata/
    ├── docs/
    │   ├── architecture.md
    │   ├── data_dictionary.md
    │   ├── data_quality.md
    │   ├── implementation_plan.md
    │   └── phase1_report.md
    ├── logs/
    ├── reports/
    ├── scripts/
    │   ├── setup_environment.py
    │   └── inspect_dataset.py
    ├── src/
    │   └── pitchiq/
    │       ├── __init__.py
    │       ├── ingestion/
    │       │   ├── __init__.py
    │       │   ├── client.py
    │       │   ├── downloader.py
    │       │   └── manifest.py
    │       ├── schemas/
    │       │   ├── competitions.py
    │       │   ├── matches.py
    │       │   ├── events.py
    │       │   └── lineups.py
    │       ├── processing/
    │       │   ├── competitions.py
    │       │   ├── matches.py
    │       │   ├── teams.py
    │       │   ├── players.py
    │       │   ├── lineups.py
    │       │   └── events.py
    │       ├── quality/
    │       │   ├── validators.py
    │       │   ├── rules.py
    │       │   └── reports.py
    │       ├── storage/
    │       │   └── parquet_writer.py
    │       ├── utils/
    │       │   ├── config.py
    │       │   ├── logger.py
    │       │   └── spark_session.py
    │       └── pipeline/
    │           └── runner.py
    ├── tests/
    │   ├── fixtures/
    │   ├── unit/
    │   ├── integration/
    │   └── conftest.py
    ├── .env.example
    ├── .gitignore
    ├── pyproject.toml
    ├── requirements.txt
    ├── requirements-dev.txt
    └── README.md

Codex may adjust the structure when technically necessary, but must document significant architectural changes.

Do not create unnecessary empty modules.

## 9. Data Ingestion Requirements

Implement a reusable StatsBomb ingestion client.

The ingestion pipeline must:

- Retrieve competition metadata.
- Select competitions and seasons from configuration.
- Retrieve all match metadata for the selected season.
- Extract match IDs.
- Download events and lineups for each match.
- Validate HTTP response status.
- Validate downloaded JSON.
- Retry temporary network failures with exponential backoff.
- Apply configurable request timeouts.
- Limit concurrent requests.
- Skip previously downloaded and verified files.
- Support forced refresh through CLI arguments.
- Write files atomically to avoid incomplete downloads.

### Ingestion Manifest

Maintain a manifest containing:

| Field | Description |
|---|---|
| source | Data provider |
| source_revision | Git commit or source revision |
| file_path | Local file location |
| source_url | Original source URL |
| checksum | SHA-256 file checksum |
| file_size | File size in bytes |
| downloaded_at | UTC ingestion timestamp |
| status | Download status |
| error_message | Failure details |

Pin ingestion to a consistent source revision where possible.

Failed downloads must be recorded and must not silently disappear from the pipeline.

## 10. Bronze Layer

The Bronze Layer stores original football data without destructive transformation.

### Storage Structure

    data/bronze/statsbomb/
    ├── competitions.json
    ├── matches/
    │   └── 43/
    │       └── 106.json
    ├── events/
    │   └── {match_id}.json
    └── lineups/
        └── {match_id}.json

### Requirements

- Preserve original nested JSON.
- Maintain source file integrity.
- Track ingestion metadata separately.
- Support reproducible reprocessing.
- Do not modify source field values.
- Do not manually clean raw files.
- Exclude generated datasets from Git.

Bronze data must be treated as the source of truth for downstream transformations.

## 11. Silver Layer

The Silver Layer contains cleaned, normalized, validated, and structured football data.

All primary transformations must use PySpark DataFrame APIs.

### Required Tables

| Table | Grain | Primary Key |
|---|---|---|
| competitions | One competition-season | competition_id, season_id |
| matches | One football match | match_id |
| teams | One football team | team_id |
| players | One football player | player_id |
| lineups | One player per team per match | match_id, team_id, player_id |
| player_positions | One player position interval | Composite interval key |
| events | One football event | event_id |
| passes | One passing event | event_id |
| shots | One shooting event | event_id |

### 11.1 Competitions Table

| Column | Type |
|---|---|
| competition_id | Integer |
| season_id | Integer |
| competition_name | String |
| season_name | String |
| country_name | String |
| competition_gender | String |
| competition_international | Boolean |
| competition_youth | Boolean |

### 11.2 Matches Table

| Column | Type |
|---|---|
| match_id | Long |
| competition_id | Integer |
| season_id | Integer |
| match_date | Date |
| kick_off | String |
| home_team_id | Integer |
| away_team_id | Integer |
| home_score | Integer |
| away_score | Integer |
| match_week | Integer |
| competition_stage | String |
| stadium_name | String |
| referee_name | String |

Optional source attributes must remain nullable.

### 11.3 Teams Table

| Column | Type |
|---|---|
| team_id | Integer |
| team_name | String |
| country_name | String |
| team_gender | String |

Resolve duplicate team records deterministically.

### 11.4 Players Table

| Column | Type |
|---|---|
| player_id | Long |
| player_name | String |
| player_nickname | String |
| country_name | String |

Do not store a player's current club as a permanent player attribute. Team membership must be represented through match lineups or future historical membership tables.

### 11.5 Lineups Table

| Column | Type |
|---|---|
| match_id | Long |
| team_id | Integer |
| player_id | Long |
| jersey_number | Integer |

Preserve the relationship between players, teams, and matches.

### 11.6 Player Positions Table

| Column | Type |
|---|---|
| match_id | Long |
| team_id | Integer |
| player_id | Long |
| position_id | Integer |
| position_name | String |
| from_time | String |
| to_time | String |
| from_period | Integer |
| to_period | Integer |
| start_reason | String |
| end_reason | String |

Preserve multiple position intervals for the same player.

This table will support playing-time calculations and position-based scouting in Phase 2.

Do not assume that every lineup player participated in the match.

### 11.7 Events Table

This is the central event-level fact table.

| Column | Type |
|---|---|
| event_id | String |
| match_id | Long |
| event_index | Integer |
| period | Integer |
| event_timestamp | String |
| minute | Integer |
| second | Integer |
| event_type_id | Integer |
| event_type | String |
| possession | Integer |
| possession_team_id | Integer |
| play_pattern | String |
| team_id | Integer |
| player_id | Long |
| position_id | Integer |
| position_name | String |
| location_x | Double |
| location_y | Double |
| duration | Double |
| under_pressure | Boolean |
| competition_id | Integer |
| season_id | Integer |

Extract match_id from source file metadata because event records may not contain this field.

Preserve event_index to maintain chronological ordering within each match.

Keep player_id and location fields nullable because some event types are not associated with individual players or pitch locations.

### 11.8 Passes Table

| Column | Type |
|---|---|
| event_id | String |
| match_id | Long |
| player_id | Long |
| recipient_id | Long |
| team_id | Integer |
| start_x | Double |
| start_y | Double |
| end_x | Double |
| end_y | Double |
| pass_length | Double |
| pass_angle | Double |
| pass_height | String |
| pass_type | String |
| pass_outcome | String |
| is_completed | Boolean |
| is_cross | Boolean |
| is_shot_assist | Boolean |
| is_goal_assist | Boolean |
| assisted_shot_id | String |

Derive pass completion according to the StatsBomb specification.

Do not assume that a null outcome indicates missing data. In StatsBomb pass events, the absence of a pass outcome normally represents a completed pass.

### 11.9 Shots Table

| Column | Type |
|---|---|
| event_id | String |
| match_id | Long |
| player_id | Long |
| team_id | Integer |
| location_x | Double |
| location_y | Double |
| end_x | Double |
| end_y | Double |
| end_z | Double |
| xg | Double |
| shot_type | String |
| shot_outcome | String |
| body_part | String |
| technique | String |
| is_goal | Boolean |
| key_pass_id | String |

Extract expected goals directly from the source field `shot.statsbomb_xg`.

Do not generate artificial xG values.

Derive is_goal from the documented shot outcome.

Do not confuse shot goals with penalty shootout goals or own-goal events when developing future match metrics.

## 12. Data Transformation Rules

Implement transformations using native PySpark functions where possible.

Required techniques:

- Explicit StructType schemas
- Nested struct extraction
- Array flattening
- explode_outer
- withColumn
- select
- filter
- when
- coalesce
- join
- dropDuplicates
- Window functions where needed
- Date and timestamp parsing

### Transformation Requirements

- Convert column names to snake_case.
- Extract nested identifiers and names.
- Normalize numeric and boolean data types.
- Preserve meaningful null values.
- Handle missing optional attributes.
- Remove exact duplicate records.
- Detect conflicting records with identical primary keys.
- Resolve duplicates deterministically when appropriate.
- Preserve source lineage.
- Validate join cardinality.
- Prevent accidental row multiplication.

Do not use Pandas as the primary processing engine.

Avoid Python UDFs, collect(), and toPandas() on large datasets unless explicitly justified.

Do not replace every null numeric value with zero.

Document domain-specific assumptions.

## 13. Spark Configuration

Create a reusable SparkSession factory.

Default configuration:

| Setting | Default |
|---|---|
| Application name | PitchIQ |
| Master | local[*] |
| Driver memory | 2g |
| Shuffle partitions | 8 |
| Adaptive execution | Enabled |
| Session timezone | UTC |
| Log level | WARN |

All relevant settings must be configurable.

Do not hardcode memory requirements that prevent execution on consumer laptops.

Ensure the Spark session is stopped correctly after execution.

## 14. Data Quality Framework

Implement reusable validators with PySpark.

### Quality Rules

| Rule | Validation |
|---|---|
| Primary key completeness | Required keys cannot be null |
| Primary key uniqueness | No duplicate primary keys |
| Referential integrity | Foreign keys reference valid records |
| Data types | Match expected schemas |
| Match scores | Non-negative when available |
| Event minute | Non-negative |
| Event second | Between 0 and 59 |
| Expected goals | Between 0 and 1 when available |
| Pitch X coordinate | Between 0 and 120 when applicable |
| Pitch Y coordinate | Between 0 and 80 when applicable |
| Match teams | Home and away teams must differ |
| Event relationship | Pass and shot events must reference existing events |

Validate conditional fields according to event type and source documentation.

Do not reject otherwise valid events solely because optional attributes are absent.

### Severity Levels

- CRITICAL: Stop pipeline publication.
- WARNING: Record issue and continue when safe.
- INFO: Report profiling statistics.

### Quarantine

Invalid records must be stored separately with:

- Original record
- Source file
- Validation rule
- Failure reason
- Pipeline run ID
- Detection timestamp

### Data Quality Report

Generate a machine-readable report for every pipeline execution.

Required metrics:

- Total input records
- Total output records
- Exact duplicate records
- Conflicting duplicate records
- Invalid records
- Null values by column
- Failed quality rules
- Warning count
- Referential integrity results
- Validation duration
- Overall status

Quality metrics must be computed from actual execution results.

Never hardcode successful validation results.

## 15. Storage and Partitioning

Use Apache Parquet with Snappy compression.

Expected structure:

    data/silver/
    ├── competitions/
    ├── matches/
    ├── teams/
    ├── players/
    ├── lineups/
    ├── player_positions/
    ├── events/
    │   └── competition_id=43/
    │       └── season_id=106/
    ├── passes/
    └── shots/

Partition large event-level datasets by competition and season when appropriate.

Avoid partitioning small dimension tables.

Prevent excessive small files.

### Idempotency

Running the same pipeline twice against the same source revision and configuration must produce logically equivalent results without duplicate records.

For Phase 1, prefer a staged full rebuild of the configured dataset scope over unsafe append operations.

Validate staged datasets before publishing them to the Silver Layer.

A failed validation must not replace a previously valid dataset.

Document local filesystem publication limitations and recovery behavior.

## 16. Configuration

Create config/pipeline.yaml.

Default configuration should contain:

    project:
      name: PitchIQ
      environment: development

    spark:
      master: "local[*]"
      driver_memory: "2g"
      shuffle_partitions: 8
      adaptive_execution: true
      timezone: UTC

    ingestion:
      provider: statsbomb
      request_timeout: 30
      max_retries: 3
      concurrency: 4

    competitions:
      - competition_id: 43
        season_id: 106

    storage:
      bronze_path: data/bronze
      silver_path: data/silver
      quarantine_path: data/quarantine
      format: parquet
      compression: snappy

    quality:
      fail_on_critical: true

    logging:
      level: INFO
      directory: logs

Support configuration validation and clear error messages.

## 17. Pipeline CLI

Provide a single command-line entry point.

Required commands:

    python -m pitchiq.pipeline.runner ingest
    python -m pitchiq.pipeline.runner transform
    python -m pitchiq.pipeline.runner validate
    python -m pitchiq.pipeline.runner run
    python -m pitchiq.pipeline.runner status

Support arguments:

- --config
- --competition-id
- --season-id
- --match-limit
- --force-refresh
- --dry-run

### Example Execution

    python -m pitchiq.pipeline.runner run \
      --competition-id 43 \
      --season-id 106

### Smoke Test

    python -m pitchiq.pipeline.runner run \
      --competition-id 43 \
      --season-id 106 \
      --match-limit 3

A limited smoke test must use an isolated output scope so it cannot overwrite a complete dataset.

Provide Windows PowerShell-compatible command examples in the documentation.

### Execution Order

1. Load configuration.
2. Validate runtime dependencies.
3. Initialize pipeline run metadata.
4. Download missing source files.
5. Validate Bronze completeness.
6. Initialize Spark.
7. Process Silver tables.
8. Execute data quality checks.
9. Publish validated datasets.
10. Generate execution reports.
11. Stop Spark.
12. Return an appropriate exit code.

## 18. Logging and Observability

Use Python's logging module.

Each pipeline execution must have a unique run ID.

Logs must include:

- UTC timestamp
- Run ID
- Pipeline stage
- Logging level
- Processing duration
- Records processed
- Download status
- Validation results
- Error details

Generate execution reports under:

    reports/
    ├── pipeline/
    ├── data_quality/
    └── benchmark/

Do not log credentials or unnecessary personal information.

Example console output format:

    [INFO] Starting PitchIQ pipeline
    [INFO] Loading competition metadata
    [INFO] Downloading match events
    [INFO] Processing Bronze datasets
    [INFO] Building Silver tables
    [INFO] Running data quality checks
    [INFO] Publishing validated datasets
    [INFO] Pipeline completed

Actual record counts and durations must be calculated dynamically.

## 19. Testing Requirements

Use Pytest.

### Unit Tests

- Configuration loading
- Configuration validation
- JSON schema extraction
- File checksum generation
- Duplicate detection
- Pass completion derivation
- Shot outcome classification
- Missing optional attributes
- Coordinate validation
- Primary key validation
- Timestamp handling

### Integration Tests

- Ingestion with mocked HTTP responses
- Bronze-to-Silver transformation
- Reading nested JSON with Spark
- Match ID extraction from filenames
- Player and team normalization
- Parquet write and read
- Referential integrity validation
- Quarantine generation
- Complete pipeline smoke test

### Regression Tests

- Repeated pipeline execution
- Conflicting primary keys
- Missing event files
- Corrupted JSON files
- Schema changes
- Optional fields appearing or disappearing
- Validation failure preserving previous valid output

Automated tests must not require downloading the complete StatsBomb repository.

Use small deterministic fixtures for CI.

A separate real-data smoke test must verify the actual dataset.

## 20. Performance Benchmark

Implement a reproducible benchmark for core PySpark transformations.

Record:

- Dataset scope
- Number of matches
- Number of input events
- Number of output records
- Raw dataset size
- Parquet dataset size
- Transformation duration
- Validation duration
- Total processing time
- Approximate throughput
- Hardware and Spark configuration

Where practical, compare JSON and Parquet query performance using equivalent queries.

Run repeated measurements and distinguish cold and warm executions.

Do not fabricate benchmark results.

Do not claim distributed cluster performance when running Spark locally.

The purpose is to demonstrate engineering decisions, not to prove that PySpark is always faster than other tools.

## 21. Environment Setup

Provide installation instructions for Windows, Linux, and macOS.

Required environment:

- Python 3.11
- Java 17
- Git
- Internet connection for initial ingestion

Recommended setup:

    python -m venv .venv

Windows PowerShell:

    .venv\Scripts\Activate.ps1

Linux/macOS:

    source .venv/bin/activate

Install dependencies:

    python -m pip install --upgrade pip
    pip install -r requirements.txt
    pip install -r requirements-dev.txt
    pip install -e .

Validate environment:

    python --version
    java -version

Run tests:

    python -m pytest

Run linting:

    ruff check .
    ruff format --check .

Ensure JAVA_HOME is correctly configured.

If native Windows Spark execution causes environment-specific issues, document a reproducible WSL2 alternative.

## 22. Git and Repository Hygiene

The repository must not contain:

- Downloaded raw datasets
- Generated Parquet datasets
- Pipeline logs
- Local virtual environments
- Credentials
- IDE-specific configuration
- Temporary Spark files
- Large generated binaries

Configure .gitignore accordingly.

Small deterministic test fixtures may be committed.

Use meaningful commit messages when commits are requested.

Do not push changes to a remote repository without user authorization.

## 23. Continuous Integration

Create a GitHub Actions workflow that:

- Runs on pull requests and pushes.
- Installs Python and Java.
- Installs project dependencies.
- Executes Ruff checks.
- Executes Pytest.
- Runs a small local Spark integration test.
- Reports failures clearly.

CI must not require paid services or private API keys.

## 24. Documentation Deliverables

### architecture.md

Explain:

- System architecture
- Data flow
- Bronze and Silver layers
- Component responsibilities
- Design decisions
- Known limitations

### data_dictionary.md

Document:

- All table schemas
- Column descriptions
- Data types
- Primary keys
- Foreign keys
- Nullability
- Source field mappings

### data_quality.md

Document:

- Validation rules
- Severity levels
- Quarantine behavior
- Quality report structure
- Known source-specific exceptions

### phase1_report.md

Include actual implementation results:

- Implemented components
- Dataset coverage
- Record counts
- Test results
- Benchmark results
- Known issues
- Technical decisions
- Recommendations for Phase 2

Do not report unexecuted tests as passed.

## 25. Implementation Milestones

### Milestone 1 — Environment and Foundation

- [ ] Initialize project structure
- [ ] Configure dependencies
- [ ] Configure SparkSession
- [ ] Implement configuration loader
- [ ] Implement structured logging
- [ ] Verify local Spark execution

### Milestone 2 — Data Ingestion

- [ ] Implement StatsBomb client
- [ ] Retrieve competitions
- [ ] Retrieve matches
- [ ] Download match events
- [ ] Download lineups
- [ ] Implement ingestion manifest
- [ ] Implement retries and checksum validation

### Milestone 3 — Bronze and Silver Processing

- [ ] Define explicit source schemas
- [ ] Implement competition transformation
- [ ] Implement match transformation
- [ ] Implement team normalization
- [ ] Implement player normalization
- [ ] Implement lineup transformation
- [ ] Implement position interval transformation
- [ ] Implement event flattening
- [ ] Implement pass transformation
- [ ] Implement shot transformation
- [ ] Implement Parquet storage

### Milestone 4 — Data Quality

- [ ] Implement schema validation
- [ ] Implement primary key validation
- [ ] Implement duplicate detection
- [ ] Implement foreign key validation
- [ ] Implement domain-specific rules
- [ ] Implement quarantine storage
- [ ] Implement data quality reporting

### Milestone 5 — Pipeline Integration

- [ ] Implement CLI
- [ ] Integrate all pipeline stages
- [ ] Implement safe dataset publication
- [ ] Verify idempotency
- [ ] Generate execution reports
- [ ] Run real-data smoke test
- [ ] Run complete initial competition

### Milestone 6 — Testing and Documentation

- [ ] Complete unit tests
- [ ] Complete integration tests
- [ ] Configure GitHub Actions
- [ ] Run performance benchmark
- [ ] Complete architecture documentation
- [ ] Complete data dictionary
- [ ] Complete Phase 1 report

## 26. Acceptance Criteria

| ID | Acceptance Criteria |
|---|---|
| AC-01 | The project installs successfully using documented instructions. |
| AC-02 | A local SparkSession initializes successfully. |
| AC-03 | The pipeline downloads real StatsBomb data. |
| AC-04 | Bronze files preserve their original JSON contents. |
| AC-05 | The ingestion manifest contains accurate file metadata. |
| AC-06 | All nine required Silver tables are generated. |
| AC-07 | Silver tables use explicit, documented schemas. |
| AC-08 | Nested football events are successfully transformed using PySpark. |
| AC-09 | Silver datasets are stored in readable Parquet format. |
| AC-10 | Published tables contain no null primary keys. |
| AC-11 | Published tables contain no duplicate primary keys. |
| AC-12 | Critical referential integrity checks pass. |
| AC-13 | Optional missing attributes do not cause unnecessary pipeline failures. |
| AC-14 | Invalid records are captured in quarantine. |
| AC-15 | Every execution produces a data quality report. |
| AC-16 | Repeated executions do not create duplicate records. |
| AC-17 | The pipeline supports competition and season configuration. |
| AC-18 | Failed downloads and transformations are logged. |
| AC-19 | Critical validation failures return a non-zero exit code. |
| AC-20 | Failed runs do not replace previously valid published data. |
| AC-21 | The automated test suite passes. |
| AC-22 | Ruff linting and formatting checks pass. |
| AC-23 | GitHub Actions workflow is configured. |
| AC-24 | The real-data smoke test completes successfully. |
| AC-25 | The full configured World Cup 2022 dataset is processed successfully. |
| AC-26 | Actual performance benchmark results are documented. |
| AC-27 | Data source attribution is included. |
| AC-28 | All required technical documentation is completed. |
| AC-29 | Generated datasets and secrets are excluded from Git. |
| AC-30 | Silver datasets are ready for future player, team, and match analytics. |

## 27. Definition of Done

Phase 1 is considered complete only when:

- All mandatory acceptance criteria are satisfied.
- The pipeline executes successfully using real football data.
- All required Silver tables exist and are queryable.
- Automated tests pass.
- Critical data quality checks pass.
- Pipeline execution is reproducible.
- Documentation accurately reflects the implemented system.
- No fabricated metrics or placeholder production data remain.

If an acceptance criterion cannot be completed due to environmental restrictions, document it as BLOCKED with the exact reason and reproduction steps.

Do not mark blocked or unverified criteria as completed.

## 28. Future Development Roadmap

| Phase | Scope |
|---|---|
| Phase 1 | Data Engineering Foundation |
| Phase 2 | Gold Layer & Football Analytics |
| Phase 3 | PostgreSQL Data Warehouse & FastAPI |
| Phase 4 | Football Intelligence Dashboard |
| Phase 5 | Scouting & Player Comparison |
| Phase 6 | Airflow, Docker & Production Infrastructure |
| Phase 7 | Advanced Analytics & Machine Learning |

## 29. Final Instructions for Codex

Implement Phase 1 only.

Prioritize:

1. Data correctness
2. Reproducibility
3. Maintainability
4. Data quality
5. Performance
6. Documentation

Do not prioritize frontend development or unnecessary infrastructure.

After implementation, provide a final engineering report containing:

- Summary of implemented components
- Created and modified files
- Architecture decisions
- Actual processed record counts
- Actual test execution results
- Data quality results
- Performance benchmark results
- Acceptance criteria status
- Known limitations
- Commands required to reproduce the pipeline
- Recommended next steps for Phase 2

Begin by inspecting the repository, creating the implementation plan, and implementing Milestone 1.

Continue through all Phase 1 milestones until the implementation is complete or a genuine technical blocker is encountered.

---

**PitchIQ**

Turning raw football data into actionable football intelligence.
