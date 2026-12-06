# MatchForge Phase 1 implementation checklist

Status: **Implemented and verified**. Detailed evidence and all AC-01–AC-30
assessments are in [phase1_report.md](phase1_report.md). Phase 2 is excluded.

## Inspection
- [x] Read the original README completely (all 29 sections).
- [x] Inspect local repository and remote; initially README only, no Git metadata, empty remote.
- [x] Inspect Python/Java/storage/WSL/Docker availability.
- [x] Create this checklist before implementation.
- [x] Inspect real competitions, matches, events and lineups before defining schemas.
- [x] Verify World Cup 2022 identity: competition 43, season 106, 64 matches.

## Milestone 1 — Environment and foundation
- [x] Initialize project structure and local Git metadata, preserving original README.
- [x] Pin compatible dependencies and configure editable installation.
- [x] Provision Python 3.11 / Java 17 without changing global runtime installations.
- [x] Implement configurable SparkSession and strict runtime verification.
- [x] Implement configuration loading and validation.
- [x] Implement JSON structured logging with UTC/run ID/stage.
- [x] Verify local Spark 3.5.7 and five-row Parquet roundtrip.

## Milestone 2 — Data ingestion
- [x] Implement reusable StatsBomb HTTP client.
- [x] Retrieve and verify competition identity.
- [x] Retrieve all selected-season match metadata.
- [x] Download real event files for all 64 matches.
- [x] Download real lineup files for all 64 matches.
- [x] Implement manifest with source revision, URL, SHA-256, size, UTC/status/errors.
- [x] Implement retry/backoff/timeouts and bounded concurrency.
- [x] Implement atomic byte-preserving writes, verified cache and force refresh.
- [x] Re-audit all 130 files; zero checksum/size errors; fresh remote sample bytes match.

## Milestone 3 — Bronze and Silver processing
- [x] Define explicit source schemas after inspecting actual JSON.
- [x] Transform competition metadata.
- [x] Transform match metadata, including nullable optional attributes and parsed dates.
- [x] Normalize teams deterministically.
- [x] Normalize players deterministically without a permanent club attribute.
- [x] Preserve player-team-match lineup relationships, including unused substitutes.
- [x] Preserve multiple player-position intervals and nullable endpoints.
- [x] Flatten events and derive match IDs from filenames, preserving event order.
- [x] Transform passes using StatsBomb completion semantics.
- [x] Transform shots using source xG and outcome classifications.
- [x] Preserve source lineage and unknown additive fields.
- [x] Write readable Snappy Parquet with competition/season event partitions.

## Milestone 4 — Data quality
- [x] Validate explicit schemas; quarantine incompatible typed source records.
- [x] Check primary key completeness and uniqueness.
- [x] Detect exact versus conflicting duplicates; report deterministic dimension resolution.
- [x] Validate 18 FK relationships, event subtype coverage and join cardinality.
- [x] Validate dates/clocks, scores, periods, coordinates, duration and xG conditionally.
- [x] Store invalid/warning records in run-specific quarantine with required context.
- [x] Generate actual counts, null profiles, severities, rules and quality timings.

## Milestone 5 — Pipeline integration
- [x] Implement ingest, transform, validate, run and status commands.
- [x] Implement all requested CLI overrides, force refresh and dry run.
- [x] Integrate dependency validation, ingestion, Bronze completeness and Spark lifecycle.
- [x] Isolate match-limit smoke outputs from full publication.
- [x] Stage full rebuilds, verify Parquet read-back and publish with rollback/recovery.
- [x] Verify critical failure exits nonzero and preserves prior valid output.
- [x] Generate execution and quality reports, including dead-JVM cleanup failure cases.
- [x] Run real three-match smoke successfully.
- [x] Process the complete 64-match initial competition successfully.
- [x] Repeat complete publication and prove zero multiset differences for all nine tables.
- [x] Run independent published-dataset validation and physical Parquet footer inspection.

## Milestone 6 — Tests and documentation
- [x] Complete and execute unit tests with mocked HTTP responses.
- [x] Complete and execute Spark integration/regression tests with deterministic fixtures.
- [x] Verify 29 tests pass, Ruff lint/format pass, and pip check passes.
- [x] Configure GitHub Actions (remote execution intentionally not claimed).
- [x] Record actual full-run measurements and three repeated JSON/Parquet queries.
- [x] Distinguish fresh-process / first-query / warm-cache observations accurately.
- [x] Complete architecture and runtime/setup documentation for Windows/Linux/macOS/WSL.
- [x] Complete all-table dictionary, source mappings, keys and nullable semantics.
- [x] Complete data-quality documentation and known source exceptions.
- [x] Complete engineering report with counts, tests, benchmarks and AC-01–AC-30 evidence.
- [x] Include StatsBomb attribution and verify generated-data/secret Git exclusions.

## Resolved environment issues and retained limitations

C: initially had zero free bytes. Target runtimes/cache/temp were provisioned on D:.
Concurrent JVMs encountered Windows paging-file error 1455; sequential execution,
local[2]/768m and DISK_ONLY persistence resolved the full-data run. The original
2g/local[*] defaults remain available. Native Windows helpers are documented.

No mandatory criterion is BLOCKED. Linux/macOS/WSL and remote GitHub Actions have
not been executed here. Local filesystem publication is not a multi-reader
transaction; lock/backup recovery and the brief rename gap are documented.
Seven source player attribute conflicts remain explicit warnings, not hidden fixes.
No remote push, Phase 2 implementation, Pandas processing or production mock data.
