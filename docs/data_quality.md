# Phase 1 data quality contract

All rules are computed by PySpark against actual records. A critical violation
blocks publication of the whole configured scope; the previous dataset survives.

## Severities

- CRITICAL: incompatible output schema, null primary key, conflicting fact key,
  invalid domain values, broken foreign keys or pass/shot subtype mismatch.
- WARNING: conflicting team/player descriptive attributes, resolved deterministically.
- INFO: record counts, exact logical duplicates, null counts, schema, durations.

Every required table has an explicit type contract and key in `pitchiq.schemas`.
The player position key is match, team, player, position, start period and start
time. End fields are deliberately excluded because a final interval may be open.

Quality rules check nonnegative available scores; distinct match teams; parsed
match dates; kickoff/event time formatting; event minute/second/period/index;
nonnegative available duration; xG in [0,1]; and available pitch coordinates.
NaN numeric values fail coordinate/xG rules. Optional null values remain null.

Foreign keys cover competition-season, matches, teams, players, lineups, position
intervals, possession teams, pass recipients, pass/shot event identity and assist
links. Composite event-to-lineup references ensure the player was on that team in
that match. Nullable references are checked only when all constituent fields are
present; required match/event context has separate completeness rules.
Passes and shots must exactly cover their respective event subtypes.

## StatsBomb semantics

- An absent pass outcome means completed. Absent sparse pass boolean flags mean
  false. Neither rule is applied indiscriminately to other nullable fields.
- A shot is a goal only if its outcome name is Goal. xG comes directly from
  `shot.statsbomb_xg`; no model or fabricated substitute is used.
- Shot endpoints can leave the pitch and may have only X/Y; end Z remains nullable.
  Pitch bounds are applied to shot starting positions, not off-target endpoints.
- Administrative events legitimately lack player, position and location.
- Unused substitutes have empty position arrays. Final position intervals often
  have null `to` and `to_period`. These are preserved, not imputed.
- Event timestamp is a period-relative clock, not a UTC wall-clock timestamp.
  Match date is parsed to Spark DateType; metadata/detection clocks use UTC.
- Event period is preserved, including penalty shootouts. No match-goal metrics
  or own-goal aggregations are calculated in Phase 1.

## Reports and quarantine

`reports/data_quality/<run_id>.json` includes status, per-table input/output counts,
exact duplicate rows, conflicting rows, invalid rows, null counts by column,
failed rule/severity/count, FK results, warnings and measured validation duration.
Input totals sum table transformation inputs, not distinct source entities across
all tables. Dimension repeated appearances count as logical exact duplicates.

Each nonzero rule writes `data/quarantine/<run_id>/<table>/<rule>/` Parquet with
original JSON, source file, table, rule, reason, severity, run ID and UTC detection
timestamp. A record can appear in several rule directories. Fact conflicts retain
every competing record. Warning conflicts retain alternatives for audit.
Incompatible typed source records are quarantined with their complete source object
and filename before transformation. Syntactically malformed files are retained
unchanged in Bronze, with checksum/preflight errors in logs; they are never published. HTTP failures are recorded in the manifest.

Schema expansion is explicit: unknown additive source fields stay in raw lineage
and Bronze; incompatible typed fields fail. Silver schema changes require code,
dictionary and tests to change together. Parquet is re-read before publication,
and schema plus multiset equality is checked in both directions.
