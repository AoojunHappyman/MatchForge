# MatchForge Phase 1 engineering report

Execution date: **6 December 2026 (Asia/Bangkok)**. Implementation is confined to
Phase 1. Source: StatsBomb Open Data, revision
`4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`.

## Outcome

The complete World Cup 2022 scope was ingested and processed with **real PySpark**.
All nine Silver tables were published, read back, checked for schema and multiset
equivalence, and inspected through their Parquet footers. No Pandas or mock data
is used by the production pipeline. Synthetic data is confined to tests.

Repeated complete publications were compared with Spark `exceptAll` in both directions:
**zero business-record differences in every table**. All published primary keys
are complete and unique. All 18 configured foreign-key checks pass. The only real
source quality issues are seven player attribute conflicts, handled as documented
warnings, with all 14 alternative records retained in quarantine.

## Repository and environment

The initial local directory contained only README.md and had no Git metadata.
The referenced GitHub repository was empty when inspected. A local Git repository
and origin URL were initialized; **no commit or push was performed**. The original
README specification is retained with a short implementation-documentation link.
The repository is MatchForge; the specified CLI package remains `pitchiq`.

| Component | Observed runtime |
|---|---|
| Python | 3.11.14, isolated .venv |
| Java | Temurin OpenJDK 17.0.21.1 |
| Spark | 3.5.7 |
| OS | Windows build 10.0.26300 |
| CPU | AMD64 Family 25 Model 68, 16 logical processors |
| Physical RAM | 16,989,728,768 bytes |
| Full-data execution | local[2], driver 768m, 4 shuffle partitions, AQE on, UTC |
| Intermediate persistence | Spark DISK_ONLY on D: |
| Default shipped config | local[*], 2g, 8 shuffle partitions |

The existing default Python 3.13/Java 21 were unsuitable. C: had **zero free bytes**;
D: had about 195 GB free. Dependencies, Java, Python, temporary files and caches
were provisioned on D: without modifying machine-wide environment settings.
PySpark's downloaded archive SHA-256 was checked against PyPI:
`80e36514e0c5c126d35a26adf4f405cd4a69de96a8ea8a3c1e9a65fce2fb4eaa`.
Native Hadoop helpers are documented in [setup.md](setup.md).

The documented dependency installation command was executed successfully, and
`pip check` reported **No broken requirements found**. A separate Spark environment
probe wrote/read five real Parquet records successfully.

## Implemented components and files

| Location | Implementation |
|---|---|
| `config/` | Validated pipeline defaults, pinned provider revision, tested low-memory profile |
| `src/pitchiq/ingestion/` | Retrying HTTP client, bounded concurrency, checksum manifest, atomic raw writes, verified cache and completeness checks |
| `src/pitchiq/schemas/` | Explicit nested source schemas and all nine Silver contracts |
| `src/pitchiq/processing/` | Native Spark normalization, arrays, joins, clocks/dates, pass/shot semantics and source lineage |
| `src/pitchiq/quality/` | Type/key/conflict/domain/FK checks, null profiles, quarantine and execution-derived metrics |
| `src/pitchiq/storage/` | Snappy Parquet, event partitions, staged publication, rollback/recovery and writer lock |
| `src/pitchiq/pipeline/runner.py` | All five CLI commands, overrides, isolated smoke scope, reports and exit codes |
| `src/pitchiq/utils/` | Config validation, JSON logging/atomic reports, runtime/Spark lifecycle |
| `scripts/` | Environment probe, local PowerShell setup, Parquet inspection, baseline comparison and repeated queries |
| `tests/` | Deterministic fixtures, unit, integration and regression cases |
| `.github/workflows/ci.yml` | Python/Java setup, Ruff, Pytest and local Spark integration on pushes/PRs |
| Root packaging files | Installable src-layout project, pinned dependencies, Git exclusions and environment example |
| `docs/` | Architecture, setup, dictionary, quality rules, implementation checklist and this report |

Related schema and transformation modules are consolidated to avoid trivial empty
files. This is the only significant departure from the suggested file-per-table
layout. Component responsibilities remain separated.

## Dataset coverage and actual counts

The source competition identity was verified against competitions.json:
FIFA World Cup / 2022 / competition 43 / season 106. The manifest contains **130
successful files**: one competition catalogue, one match list, 64 event files and
64 lineup files. Full manifest re-audit found **zero size/checksum mismatches**.
A fresh remote retrieval of events/3857254.json matched local Bronze byte-for-byte.

| Silver table | Published rows | Parquet files | Null PKs | Duplicate PK groups | Repeat differences |
|---|---:|---:|---:|---:|---:|
| competitions | 1 | 1 | 0 | 0 | 0 |
| matches | 64 | 1 | 0 | 0 | 0 |
| teams | 32 | 1 | 0 | 0 | 0 |
| players | 829 | 1 | 0 | 0 | 0 |
| lineups | 3,244 | 1 | 0 | 0 | 0 |
| player_positions | 2,958 | 1 | 0 | 0 | 0 |
| events | 234,637 | 2 | 0 | 0 | 0 |
| passes | 68,515 | 2 | 0 | 0 | 0 |
| shots | 1,494 | 1 | 0 | 0 | 0 |
| **Total** | **311,774** | **11** | **0** | **0** | **0** |

All physical Parquet footer row counts match Spark counts. Every column chunk
examined uses **SNAPPY**. Events are partitioned by `competition_id=43/season_id=106`.
Dimensions are not partitioned. All tables include source_file and original_record
lineage in addition to the specified business columns.

Bronze scope: **201,299,284 bytes**. Parquet payload: **100,183,178 bytes**.
Published directory including checksum/metadata files: **100,966,587 bytes**.
The payload retains raw-record lineage, so this is not a minimal analytical projection.

Final publication run `0fa997bdf8724973b8c25b768d4da1c8` also passed parsed-clock
validation and Parquet roundtrip checks. Its measured transformation was
**20.270 s**, quality validation **24.990 s**, and
processing before cleanup **60.610 s**.

## Data quality and domain decisions

Full transformation input rows across the nine table inputs: **314,285**. This
includes repeated dimension appearances and intentionally counts separate table
inputs; it is not a distinct count of source events.

- Critical failures: **0** in successful full publications.
- Invalid records: **0** in successful full publications.
- Foreign-key checks: **18/18 PASS**; subtype coverage checks also pass.
- Exact logical duplicates collapsed: teams **96**, players **2,408**, all other
  tables **0**. Lineage is excluded from logical-duplicate comparison.
- Conflicting player alternatives: **14 rows / 7 player IDs**, severity WARNING.
  Seven alternatives are removed by deterministic selection after exact deduplication.
- Nullable administrative-event player/location fields remain nullable.
- Unused substitutes remain in players and lineups but generate no position interval.
- Null final interval endpoints remain null. Two-dimensional shot endpoints retain
  null end_z. xG is taken directly from source, and absent pass outcome means completed.

The seven conflicting player IDs are 4354, 10603, 11184, 12352, 24475, 50494 and
131037. Differences include full-name spelling, absent/present nicknames and one
country difference (Belgium/Morocco). The pipeline does not claim to adjudicate a
player's current nationality. It chooses deterministically and preserves alternatives.
See the inspection JSON's `player_attribute_variants` for exact source values.

Quarantine evidence exists for real warnings as well as automated invalid-schema,
null-key, invalid-coordinate, invalid-clock, invalid-xG and relationship fixtures.
Fact conflicts block publication. Dimension conflicts are warnings by explicit policy.

## Automated verification

The executed suite contains **29 passing tests**, with **0 failures / 0 errors**, completing in **64.76 seconds**.
The JUnit artifact is `reports/tests.xml`; the final runtime transcript is
`.runtime/tests-final.log`. Ruff lint and formatting checks pass for all 24 Python
files. Dependency consistency passes `pip check`.

Coverage includes configuration, checksums, HTTP mocking, cache/force refresh,
failed download manifests, original byte preservation, invalid JSON, missing files,
optional fields, nested source schemas and incompatible schema changes, filename
match IDs, player/team normalization, dates/clocks, pass completion, shot outcome/xG,
coordinates, null and conflicting keys, FKs, quarantine, full fixture smoke,
Parquet roundtrip, repeat publication, writer locks, rename rollback/recovery,
critical CLI exit status and preservation of prior output, and dead-JVM reporting.

GitHub Actions is **configured, not remotely executed**: the user did not authorize
a push. Local tests execute the corresponding Spark integration path. Linux/macOS/
WSL installation instructions are supplied, but those platforms were not exercised
on this Windows workstation.

## Real execution and benchmark evidence

| Execution | Run ID | Result | Wall time including cleanup |
|---|---|---|---:|
| Real three-match smoke | `0aae7fd1aa9a4a9b9fa349a087114d2c` | PASS | 35.623 s |
| First successful full scope | `f6cba957953e4468a1c10f80a08c4f92` | PASS | 60.001 s |
| Repeated full scope | `92fe768bb3e8443f932f8008cc7e6e94` | PASS | 61.423 s |
| Final code publication | `0fa997bdf8724973b8c25b768d4da1c8` | PASS | 60.912 s |
| Independent published validation | `452ad8bb3d984215b9f8bee4a193f76b` | PASS | 38.435 s |

Smoke counts: 1 competition, 3 matches, 6 teams, 153 players, 153 lineups,
120 position intervals, 11,340 events, 3,375 passes and 68 shots. Smoke data lives
under its isolated `data/smoke/43-106-first-3/silver` scope and did not replace full data.

| Full-data measurement | First successful run | Repeat |
|---|---:|---:|
| Materialized transformation | 17.591 s | 20.793 s |
| Quality validation | 25.886 s | 24.777 s |
| Processing before final cleanup | 59.492 s | 60.975 s |
| Approx. input events / transformation second | 13,338 | 11,285 |

The repeat also includes explicit source-schema rejection scans added after the
first full run. These are real engineering-run observations, not a controlled
microbenchmark or evidence of a performance regression. Both runs start a fresh
Spark process; filesystem caches were not flushed. Pipeline wall time includes
startup, integrity checks, writes and read-back verification. Throughput is only for
the measured transformation interval and is not an end-to-end or cluster claim.

The repeatable query benchmark runs the equivalent count-by-event-type query on all
234,637 events. Results were equal on every iteration. JSON timing includes explicit
source-schema validation; Parquet reads already validated typed columns.

| Query iteration | JSON | Parquet | Cache interpretation |
|---|---:|---:|---|
| 1 | 6.939 s | 0.175 s | First query in this benchmark; OS cache uncontrolled |
| 2 | 5.217 s | 0.136 s | Warm filesystem/JVM |
| 3 | 5.185 s | 0.102 s | Warm filesystem/JVM |

There is **no claim of a true cold-disk measurement**: inspection had already read
Parquet and operating-system caches were not purged. This measures this local
workload, not distributed Spark performance or a universal JSON/Parquet speed ratio.

Machine-readable evidence:

- `reports/pipeline/<run_id>.json`: lifecycle, config, runtime and measured duration.
- `reports/data_quality/<run_id>.json`: actual counts, nulls, rules and relationships.
- `reports/benchmark/<run_id>.json`: scope, sizes, timing, throughput and hardware.
- `reports/benchmark/inspection-6837b29cab0c4f50a80d04524731702b.json`: footer checks,
  exact baseline comparisons, player variants and repeated query measurements.
- `reports/manifest-audit.json`: independent file-integrity re-audit.
- `reports/tests.xml`: actual Pytest results.

The final inspection repeated the baseline comparison against the final code
publication and again found zero differences, zero null/duplicate keys, and Snappy
compression throughout.

These generated artifacts remain local and Git-ignored. This report preserves the
key execution results in versionable documentation.

## Problems found and resolved

1. **Runtime mismatch and C: full:** installed isolated target runtimes and redirected
   caches/temp to D:. A stalled dependency download was replaced with a resumed,
   checksum-verified archive download. Final standard dependency installation passes.
2. **Multiline JSON reader option:** the first smoke run failed because `.text()`
   overrides the reader's wholetext option. Passing `wholetext=True` to `.text()`
   corrected it. The failed smoke has an ERROR quality report and no publication.
3. **Windows commit-memory limit:** simultaneous full-data/test JVMs failed with
   Windows error 1455, paging file too small. Sequential Spark, the low-memory config
   and disk persistence enabled successful complete processing. No global paging
   settings or other applications were changed.
4. **Dead-JVM cleanup obscured reports:** the first memory-failed run's cleanup also
   raised, so that exploratory run has its log/crash dump but no completed JSON
   report. Cleanup is now guarded; an automated regression confirms failures still
   return nonzero and write pipeline/quality reports even when stop() raises.
5. **Windows Parquet footer URI escaping:** Python file URIs percent-encoded partition
   equals signs; passing the absolute POSIX-style filesystem path to Hadoop fixed
   inspection. All footer and baseline checks subsequently passed.

No unresolved blocker remains for the mandatory Phase 1 acceptance criteria.

## Acceptance criteria assessment

| ID | Status | Evidence |
|---|---|---|
| AC-01 | PASS | Documented pip install completed; pip check clean |
| AC-02 | PASS | Spark 3.5.7 startup and five-row Parquet probe |
| AC-03 | PASS | 130 real StatsBomb source files |
| AC-04 | PASS | Byte-preserving client test and fresh remote-byte comparison |
| AC-05 | PASS | All 130 manifest sizes/SHA-256 values reverified |
| AC-06 | PASS | Nine published tables, counts above |
| AC-07 | PASS | Explicit source/Silver contracts and complete data dictionary |
| AC-08 | PASS | 234,637 actual events transformed using native PySpark |
| AC-09 | PASS | Spark reads, full roundtrips and Parquet footer checks |
| AC-10 | PASS | Zero null PKs in all published tables |
| AC-11 | PASS | Zero duplicate PK groups in all published tables |
| AC-12 | PASS | 18 FK checks and subtype checks pass |
| AC-13 | PASS | Real optional nulls plus deterministic missing-field tests |
| AC-14 | PASS | Actual warning quarantine and automated invalid-record quarantine |
| AC-15 | PASS | Final CLI reports each execution; dead-JVM regression passes |
| AC-16 | PASS | Full repeated publication, zero bidirectional exceptAll differences |
| AC-17 | PASS | Config list, paired CLI overrides, validated selection and smoke isolation |
| AC-18 | PASS | Failed HTTP manifests and structured exception logs tested/observed |
| AC-19 | PASS | Real critical-gate fixture through runner returns 1 |
| AC-20 | PASS | Prior-generation preservation, staged publication and rollback tests |
| AC-21 | PASS | 29 automated tests pass |
| AC-22 | PASS | Ruff check and format check pass |
| AC-23 | PASS | GitHub Actions configured; remote execution not claimed |
| AC-24 | PASS | Real 3-match smoke completed |
| AC-25 | PASS | All 64 World Cup 2022 matches processed |
| AC-26 | PASS | Actual pipeline measurements and repeated equivalent-query benchmark |
| AC-27 | PASS | StatsBomb attribution, official source/license/media links |
| AC-28 | PASS | Architecture, dictionary, quality, setup, plan and engineering report |
| AC-29 | PASS | git check-ignore verified data, reports, logs, .venv, .runtime and .env |
| AC-30 | PASS | Typed, related, event-ordered Silver tables ready for future analytics |

## Reproduction

From this provisioned workspace in PowerShell:

```powershell
. ./scripts/environment.ps1
python -m pip install -r requirements-dev.txt -e .
python scripts/setup_environment.py
python -m pitchiq.pipeline.runner run --config config/local-low-memory.yaml --match-limit 3
python -m pitchiq.pipeline.runner run --config config/local-low-memory.yaml
python -m pitchiq.pipeline.runner validate --config config/local-low-memory.yaml
python scripts/inspect_dataset.py --config config/local-low-memory.yaml --compare-baseline
python -m pytest -q --junitxml=reports/tests.xml
ruff check .
ruff format --check .
```

On a fresh checkout, use `--save-baseline` after the first full run, rerun the same
full scope, then use `--compare-baseline`. An existing baseline is intentionally not
silently replaced. See [setup.md](setup.md) for new-machine and Linux/macOS/WSL setup.

## Limitations and Phase 2 recommendations

The local publication rename sequence has a short reader visibility gap and does
not provide database snapshot isolation. A hard process kill may leave a lock/stage;
recovery is documented in [architecture.md](architecture.md). Concurrent CLI writers
are unsupported. Keep the tested low-memory profile on this workstation while C:
and Windows commit-memory limits remain constrained.

Only World Cup 2022 has been fully exercised with real data. Additional competition
seasons are configurable but may expose new source semantics; validate them before
use. Large single-file JSON arrays remain bounded by per-file executor memory.
Dimension conflict resolution is reproducible, not an assertion of latest truth.

For Phase 2, design historical player-country/team attributes, playing-time semantics
for open intervals and extra time, and Gold metrics that explicitly distinguish
shootout goals and own goals. Define analytics contracts against these Silver keys
before adding aggregations. **No Phase 2 functionality has been implemented.**

Data attribution: **StatsBomb Open Data / Hudl**,
[official source](https://github.com/hudl/open-data). Follow the source attribution
and license requirements described in [setup.md](setup.md). Raw datasets are not
redistributed through Git.


## Post-publication Windows memory recovery — 6 December 2026

User run `5f6164398ed14047b3269a098dd5fdc2` failed even with the previous
768m/local[2] profile. `hs_err_pid15464.log` identifies native malloc exhaustion
inside C2 CompilerThread0, not an HTTP/network outage. Windows available commit
memory was constrained despite available physical RAM. Py4J reset/refused errors
were secondary symptoms of the terminated JVM.

The current `config/local-low-memory.yaml` now uses local[1], 512m heap, two shuffle
partitions, SerialGC, one active processor, C1-only compilation and a 64m code cache.
Default pipeline.yaml remains unchanged. Earlier benchmarks in this report describe
the earlier profile and must not be attributed to this new configuration.

Actual recovery run `0eb726e785524782b8c4936bed8ba2c4` processed all 64 matches and published all nine tables
successfully in **125.986 seconds**. Quality status PASS,
zero invalid records, the same 14 documented source-warning alternatives, and
bidirectional staged Parquet roundtrip equality PASS. Counts remain unchanged.
Ruff lint and formatting checks passed. This config-only change was verified with
the complete real-data pipeline; the unchanged Python test suite was not rerun.

This reduces JVM memory demand, but no local configuration guarantees execution
when unrelated workloads exhaust Windows commit capacity. No global pagefile
settings were changed and no other applications were terminated.
