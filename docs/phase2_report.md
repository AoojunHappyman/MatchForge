# Phase 2 implementation and verification

Specification: user-provided `docs/phase2.md` (the requested `PHASE_2.md` path does
not exist; this is the matching Phase 2 specification). No Phase 3 work.

## Checklist
- [x] Inspect Phase 1 code, publication metadata and actual nine Silver schemas.
- [x] Verify source outcome/clock conventions against StatsBomb specification.
- [x] Implement playing time, metric definitions and edge-case tests.
- [x] Build four Gold tables, integrate CLI and ten SQL queries.
- [x] Validate real data, staged publication, repeatability and regressions.
- [x] Record results, acceptance status, files, reproduction and limitations.

## Inspection findings
Silver has all required identifiers, events.period/event_timestamp, source-record
lineage, interval boundaries, pass assist flags and linked shot xG. No Silver schema
extension is necessary: card/substitution details remain available in original_record.
Real final-match position records contain overlapping open intervals extending beyond
substitution; interval union alone is insufficient. Terminal substitutions/red cards
must cap all of a player's position intervals.

## Verified execution — 2026-12-07

Implemented with native PySpark and existing configuration, Spark session,
logging, quality and atomic Parquet publication utilities. The package remains
pitchiq. Gold reads published Silver without rewriting Bronze/Silver.
Synthetic fixtures are confined to tests. No Phase 3 functionality was added.

Input: all 64 World Cup 2022 matches, competition 43 / season 106,
StatsBomb revision `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`.
Silver publication: `edeec1b2d6eb427abdb8891fda2b0f18`.
Actual Silver counts: competitions 1, matches 64, teams 32, players 829,
lineups 3,244, player_positions 2,958, events 234,637, passes 68,515,
shots 1,494. Schema inspection: `reports/phase2-inspection.json`.

Runtime: Windows, Python 3.11.14, PySpark 3.5.7, Java 17.0.21.1.
Used local-low-memory.yaml: local[1], 512 MB driver, two shuffle partitions,
SerialGC and bounded JIT settings.

| Run | ID | Wall time | Result |
|---|---|---:|---|
| Full Gold | f747a0fc84844e9196d26beecdb50516 | 74.271 s | SUCCESS / quality PASS |
| Full repeat | 2c65eaa7f6a8408fbcd02e2c4dc639e4 | 76.400 s | SUCCESS / quality PASS |
| Three-match scope | c3b3fbf2fe88425c9c7f3db9e9fe5de6 | 44.455 s | SUCCESS / quality PASS |

Development run `07472a7930d747a9b8e8eaa61f0feb43` failed with JVM heap
exhaustion from large analytical query plans. Reliable disk checkpoints now
truncate plans at materialization boundaries; both successful full runs use this fix.

## Physical Parquet inspection and repeatability

| Table | Rows | Files | File bytes | Null / duplicate keys | Repeat differences |
|---|---:|---:|---:|---|---:|
| player_match_stats | 1,995 | 1 | 109,912 | 0 / 0 | 0 |
| team_match_stats | 128 | 1 | 15,219 | 0 / 0 | 0 |
| player_tournament_stats | 680 | 1 | 66,684 | 0 / 0 | 0 |
| team_tournament_stats | 32 | 1 | 11,597 | 0 / 0 | 0 |

All physical columns use Snappy; footer row counts match Spark counts.
The repeat was compared by primary key and every column against the first
publication, using exact discrete values, null-safe equality and absolute
tolerance 1e-7 for doubles.

Evidence: `reports/gold/inspection-b8984f364aaf46239a60ed161e4b1a48.json`.
Baseline: `reports/gold/baseline/`.
Run/quality evidence: `reports/pipeline/<run_id>.json` and
`reports/data_quality/<run_id>.json`.

Scoped CLI execution produced 94 / 6 / 94 / 6 rows respectively in
`data/smoke/43-106-first-3/gold`. Full Gold and Silver publication IDs
remained unchanged.

## Actual metrics and queries

| Metric | Value |
|---|---:|
| Authoritative team goals | 172 |
| Player shot goals | 169 |
| Own goals | 3 |
| Shots excluding shootouts | 1,453 |
| Excluded shootout shots | 41 |
| Shots on target | 508 |
| xG | 155.89854193019994 |
| Pass attempts | 68,515 |
| Assists | 110 |
| xA | 95.2616590638999 |
| Chances created | 1,039 |
| Key passes | 929 |

Team goals reconcile to shot goals plus opponent own goals. Mirrored Own Goal
For events are not counted twice. xGA equals opponent xG, and tournament totals
reconcile to match rows. Missing xG remains distinct from zero; zero-denominator
ratios return null.

The final has Argentina/France at 3–3, regulation_result D/D, match_result W/L,
and shootout_result W/L. Tournament W/D/L records a draw for this match and
tracks the shootout win/loss separately.

All ten SQL queries executed against staged real Gold before publication.
Evidence: `reports/gold/<run_id>-queries.json`. Examples, rounded only here:

| Query | Observed result |
|---|---|
| Scorers | Mbappé 8, Messi 7 |
| Assists | Bruno Fernandes 3, Perišić 3 |
| Chances created | Griezmann 20, Messi 19 |
| xG/90, minimum 180 minutes | Lewandowski 0.691226 |
| xA/90, minimum 180 minutes | Oršić 0.528122 |
| Pass completion, minimum 100 attempts | Dendoncker 117/119 = 98.319328% |
| Team attack | Argentina xG 13.936943 |
| Team xG difference | Argentina 9.701167 |
| Goals versus xG | Messi 7 versus 6.031649 |
| Player match performance | Executed on real player-match rows |

Thresholds: `gold.min_minutes` and `gold.min_passes`; player-match SQL also
accepts optional player_id. See [Gold data dictionary](gold_data_dictionary.md)
for all schemas, types, grains, formulas and StatsBomb clock references.

## Tests and acceptance criteria

**38 passed, 0 failed, 0 skipped in 189.33 s**: 29 existing Phase 1 cases and
9 Phase 2 cases. Evidence: `reports/phase2-all-tests.xml`.
Ruff check passed; formatting check: 37 files already formatted.
Git diff whitespace check passed (only line-ending conversion notices).

Tests cover substitutions, red cards, position overlaps/changes, extra and
stoppage time, unused substitutes, temporary gaps, zero-minute boundary
appearances, invalid intervals, absent period endings, own goals, shootouts,
dual assist flags, invalid/duplicate xA links, missing values, weighted ratios,
roundtrip and failed-publication preservation.

| AC | Status | Evidence |
|---|---|---|
| AC01 | PASS | Existing Phase 1 regression tests pass; Silver preserved |
| AC02 | PASS | Four physical Gold tables above |
| AC03 | PASS | Gold dictionary contains schemas and formulas |
| AC04 | PASS | Participation edge-case tests and real departure caps |
| AC05 | PASS | Unused fixture player excluded; participation-based grain |
| AC06 | PASS | Shootout/own-goal tests and real 169 + 3 = 172 reconciliation |
| AC07 | PASS | Real StatsBomb metrics and query results above |
| AC08 | PASS | Zero null/duplicate keys in physical output |
| AC09 | PASS | Source/team/opponent/tournament reconciliation passes |
| AC10 | PASS | Weighted-ratio test; ratios recomputed from totals |
| AC11 | PASS | Ten SQL queries executed before publication |
| AC12 | PASS | Two full runs; zero field differences within 1e-7 |
| AC13 | PASS | Invalid staged Gold rejected; prior marker preserved in integration test |
| AC14 | PASS | Full suite: 38 passed |
| AC15 | PASS | Actual results, artifacts and limitations recorded here |

## Changed files

- `src/pitchiq/analytics/__init__.py`, `contracts.py`, `playing_time.py`,
  `metrics.py`, `player_stats.py`, `team_stats.py`, `quality.py`,
  `gold_pipeline.py`: native transformations, contracts and orchestration.
- `src/pitchiq/pipeline/runner.py`: Gold command and scope isolation.
- `src/pitchiq/storage/parquet_writer.py`: optional table/column contracts,
  preserving existing Silver defaults.
- `config/pipeline.yaml`, `config/local-low-memory.yaml`: query thresholds.
- `queries/gold/*.sql`: ten runnable analytical queries.
- `scripts/inspect_gold.py`: footer inspection and baseline comparison.
- `tests/conftest.py`: optional low-memory test config.
- `tests/gold_fixtures.py`, `tests/integration/test_gold_pipeline.py`,
  `tests/unit/test_football_metrics.py`, `tests/unit/test_playing_time.py`.
- `README.md`, `docs/gold_data_dictionary.md`, `docs/phase2_report.md`.
- Supplied `docs/phase2.md` content was preserved.

## Reproduction

Run from the repository root with the provisioned runtime and validated Silver:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
. ./scripts/environment.ps1
python -m pitchiq.pipeline.runner gold --config config/local-low-memory.yaml
$env:PITCHIQ_TEST_CONFIG = 'config/local-low-memory.yaml'
python -m pytest -q --junitxml=reports/phase2-all-tests.xml
python -m ruff check .
python -m ruff format --check .
git diff --check
python scripts/inspect_gold.py --config config/local-low-memory.yaml --compare-baseline
python -m pitchiq.pipeline.runner gold --config config/local-low-memory.yaml --competition-id 43 --season-id 106 --match-limit 3
```

The scoped command requires matching scoped Silver; if absent, run the existing
Phase 1 `run` command with the same scope first.
For a fresh baseline, use inspect_gold.py `--save-baseline` after the first
publication, rerun Gold and use `--compare-baseline`. Saving refuses to
overwrite an existing baseline. Generated data, reports and logs are local
ignored artifacts.

## Limitations

- **20 invalid/reversed source position intervals** are quarantined as warnings
  and excluded, not reversed or assigned invented minutes. Quality PASS means
  critical checks passed, not absence of warnings. Missing valid source coverage
  can understate a player's minutes.
- Minutes include observed stoppage time and may exceed conventional 90/120-minute
  totals. Per-90 follows that documented convention and can differ from providers
  that cap stoppage time. Overlaps are unioned and all intervals capped at terminal
  substitution/red-card departures.
- Missing required period endings or irreconcilable scores fail publication.
  Missing numeric components propagate null instead of fabricated zero.
- Real-data validation covers this World Cup snapshot and its three-match scope,
  not every StatsBomb competition.
- Timings are local observations with uncontrolled filesystem cache.
  Checkpoints require temporary disk space; no production-scale benchmark claim.
- SQL resolution was validated in the repository's editable installation,
  not a separately distributed wheel.
