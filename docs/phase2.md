# MatchForge — Phase 2

## Gold Layer & Football Analytics

Status: Ready for implementation  
Prerequisite: Phase 1 completed  
Stack: Python, PySpark, Spark SQL, Parquet, Pytest

## 1. Objective

Transform validated Silver datasets into reliable football analytics tables.

Implement reusable football metrics, Gold aggregations, analytical queries, and automated correctness tests.

Preserve Phase 1 architecture and reuse existing configuration, Spark session, logging, storage, and quality utilities.

## 2. Scope

In scope:

- Football metric definitions
- Playing-time calculation
- Player and team statistics
- Gold Parquet tables
- Spark SQL analytical queries
- Data quality and reconciliation
- CLI integration
- Documentation and tests

Out of scope:

- Frontend
- REST API
- PostgreSQL
- Airflow
- Machine learning
- New data providers
- Unnecessary Phase 1 refactoring

## 3. Input and Output

Read existing Silver tables:

- competitions
- matches
- teams
- players
- lineups
- player_positions
- events
- passes
- shots

Inspect actual schemas before implementation. Do not assume undocumented fields exist.

Write Gold datasets to:

    data/gold/player_match_stats/
    data/gold/team_match_stats/
    data/gold/player_tournament_stats/
    data/gold/team_tournament_stats/

Use Parquet with Snappy compression. Preserve competition and season identifiers.

## 4. Football Metric Definitions

| Metric | Definition |
|---|---|
| Minutes played | Union of valid on-pitch position intervals, excluding shootouts and overlapping intervals |
| Appearances | Matches in which the player actually participated |
| Goals | Successful shot goals during normal or extra time |
| Assists | Pass events explicitly flagged as goal assists |
| Shots | Valid shot events excluding penalty shootouts |
| Shots on target | Shot outcomes Goal, Saved, and Saved to Post |
| xG | Sum of source-provided StatsBomb xG |
| xA | Sum of linked shot xG from valid assisted_shot_id relationships |
| Pass attempts | Count of valid pass events |
| Completed passes | Pass events classified as completed |
| Pass completion % | Completed passes / attempted passes × 100 |
| Chances created | Distinct valid shot-assist or goal-assist pass events |
| Key passes | Shot-assist passes excluding goal assists |
| Per 90 | Metric total × 90 / minutes played |

### Required Rules

- Exclude period 5 penalty shootouts from performance metrics.
- Include normal-time and extra-time penalties.
- Preserve own goals separately from player shot goals.
- Reconcile team goals using authoritative match scores and own-goal events.
- Verify source outcome definitions against StatsBomb documentation.
- Deduplicate overlapping assist flags.
- Ensure assisted shots belong to the same match and appropriate team.
- Prevent join fan-out when calculating xA.
- Return null for ratios with zero denominators.
- Calculate tournament ratios from total numerators and denominators, not averages of match percentages.
- Distinguish missing xG from actual zero xG.
- Do not invent missing statistics.

### Playing Time

Use player_positions and available match events to calculate participation intervals.

Handle:

- Starting players
- Substitute appearances
- Early substitutions
- Red cards
- Position changes
- Overlapping intervals
- Extra time
- Stoppage time
- Unused substitutes

Document the match clock convention.

Do not assume every starter plays 90 minutes.

If Silver data is insufficient, make the smallest backward-compatible schema extension and document it. Never fabricate playing time.

## 5. Gold Data Dictionary

### 5.1 player_match_stats

Grain: one participating player per team per match.

Primary key:

    match_id, team_id, player_id

Dimensions:

    competition_id
    season_id
    match_id
    match_date
    team_id
    opponent_team_id
    player_id
    player_name
    position_name
    is_home
    is_starter

Metrics:

    minutes_played
    goals
    assists
    own_goals
    shots
    shots_on_target
    xg
    xa
    passes_attempted
    passes_completed
    pass_completion_pct
    key_passes
    chances_created
    goals_per90
    assists_per90
    xg_per90
    xa_per90
    shots_per90
    chances_created_per90

Exclude unused substitutes from appearance statistics.

Derive primary position from the longest valid position interval.

### 5.2 team_match_stats

Grain: one team per match.

Primary key:

    match_id, team_id

Dimensions:

    competition_id
    season_id
    match_id
    match_date
    team_id
    team_name
    opponent_team_id
    is_home

Metrics:

    goals_for
    goals_against
    goal_difference
    own_goals
    shots
    shots_on_target
    xg
    xga
    xg_difference
    passes_attempted
    passes_completed
    pass_completion_pct
    key_passes
    chances_created
    clean_sheet
    regulation_result
    match_result
    shootout_result

Match result must distinguish normal or extra-time score outcomes from penalty shootout outcomes.

If regulation scores cannot be reliably reconstructed, leave regulation_result null and document the limitation.

### 5.3 player_tournament_stats

Grain: one player per team, competition, and season.

Primary key:

    competition_id, season_id, team_id, player_id

Dimensions:

    competition_id
    season_id
    team_id
    team_name
    player_id
    player_name
    primary_position

Metrics:

    appearances
    starts
    minutes_played
    goals
    assists
    own_goals
    shots
    shots_on_target
    xg
    xa
    passes_attempted
    passes_completed
    pass_completion_pct
    key_passes
    chances_created
    goals_per90
    assists_per90
    xg_per90
    xa_per90
    shots_per90
    chances_created_per90

Aggregate additive statistics from player_match_stats.

Recalculate all ratio and per-90 metrics from tournament totals.

Derive primary_position from cumulative position interval duration.

### 5.4 team_tournament_stats

Grain: one team per competition and season.

Primary key:

    competition_id, season_id, team_id

Metrics:

    matches_played
    wins
    draws
    losses
    shootout_wins
    shootout_losses
    goals_for
    goals_against
    goal_difference
    own_goals
    clean_sheets
    shots
    shots_on_target
    xg
    xga
    xg_difference
    passes_attempted
    passes_completed
    pass_completion_pct
    key_passes
    chances_created
    goals_per_match
    xg_per_match
    xga_per_match

Define wins/draws/losses using normal and extra-time scores, excluding shootout goals.

Track shootout results independently.

Do not calculate league points or standings for knockout tournaments.

### Data Types

- IDs: compatible with existing Silver schemas
- Counts: LongType
- Minutes and continuous metrics: DoubleType
- Percentages and per-90 metrics: DoubleType
- Flags: BooleanType
- Dates: DateType
- Names and results: StringType

Preserve calculation precision. Round only for presentation.

## 6. Suggested Implementation Structure

Extend the existing repository minimally:

    src/
      {existing_package}/
        analytics/
          playing_time.py
          metrics.py
          player_stats.py
          team_stats.py
          gold_pipeline.py

    queries/
      gold/
        top_scorers.sql
        top_playmakers.sql
        xg_per90.sql
        team_attack.sql
        team_defense.sql

    tests/
      unit/
        test_playing_time.py
        test_football_metrics.py
      integration/
        test_gold_pipeline.py
        test_gold_reconciliation.py

    docs/
      PHASE_2.md
      gold_data_dictionary.md
      phase2_report.md

Reuse existing package names and utilities. Adapt filenames when necessary.

Do not rename the Python package merely because the project brand changed to MatchForge.

## 7. Analytical Queries

Implement runnable Spark SQL examples:

1. Top 10 goalscorers
2. Top 10 players by assists
3. Top 10 players by chances created
4. Highest xG per 90, minimum 180 minutes
5. Highest xA per 90, minimum 180 minutes
6. Highest pass completion, minimum 100 attempted passes
7. Teams ranked by total xG
8. Teams ranked by xG difference
9. Goals versus xG by player
10. Player performance by match

Minimum-minute and pass thresholds must be configurable.

Register Gold tables as Spark SQL views.

Use actual Gold data, not mock analytical results.

## 8. Pipeline Integration

Add a Gold processing command to the existing CLI.

Expected interface:

    python -m {existing_package}.pipeline.runner gold

Support existing competition, season, configuration, and dataset scope options.

Preserve existing Phase 1 commands.

Read validated Silver data.

Validate staged Gold output before publication.

Failed Gold processing must not corrupt Silver or previously valid Gold datasets.

Repeated runs must produce logically equivalent datasets.

## 9. Data Quality and Tests

Required checks:

- Primary keys are non-null and unique.
- All Gold records reference valid Silver entities.
- Minutes played are non-negative.
- Completed passes do not exceed attempted passes.
- Shots on target do not exceed shots.
- Pass completion is within 0–100.
- Individual shot xG is within 0–1.
- Aggregated xG may exceed 1.
- No penalty shootout events enter performance metrics.
- No duplicated xA attribution.
- Unused substitutes do not count as appearances.
- Each complete match has exactly two team rows.
- Team goals reconcile with authoritative match scores.
- Team xGA equals opponent xG when coverage is complete.
- Tournament totals reconcile with match-level totals.
- Ratios are recalculated using aggregate denominators.

Use floating-point tolerance for numeric reconciliation.

Test substitution, red card, position changes, extra time, own goals, penalty shootouts, missing values, and zero denominators.

Reuse existing fixtures and create small deterministic fixtures only when needed.

Run existing Phase 1 regression tests.

## 10. Implementation Plan

### Step 1 — Inspect

- Inspect repository, Silver schemas, and Phase 1 reports.
- Confirm available fields and metric feasibility.
- Identify minimal required schema changes.

### Step 2 — Metrics

- Implement playing-time calculation.
- Implement reusable metric definitions.
- Handle football-specific edge cases.
- Add unit tests.

### Step 3 — Gold Tables

- Build player_match_stats.
- Build team_match_stats.
- Build player_tournament_stats.
- Build team_tournament_stats.
- Write validated Parquet output.

### Step 4 — Integration

- Integrate Gold CLI.
- Add SQL examples.
- Implement reconciliation and quality checks.
- Verify idempotency.

### Step 5 — Verification

- Run real-data pipeline.
- Run automated tests and lint checks.
- Verify actual analytical results.
- Update documentation.
- Produce concise Phase 2 report.

## 11. Acceptance Criteria

- [ ] AC01: Existing Phase 1 functionality remains operational.
- [ ] AC02: Four required Gold tables are generated.
- [ ] AC03: Gold schemas and metric formulas are documented.
- [ ] AC04: Playing time handles required participation edge cases.
- [ ] AC05: Unused substitutes are excluded from appearances.
- [ ] AC06: Shootouts and own goals are handled correctly.
- [ ] AC07: Goals, assists, passing metrics, xG, and xA are calculated from real data.
- [ ] AC08: All Gold primary keys are valid and unique.
- [ ] AC09: Match and tournament totals reconcile.
- [ ] AC10: Tournament ratio calculations use total denominators.
- [ ] AC11: All ten analytical queries execute.
- [ ] AC12: Gold processing supports repeated execution without duplicates.
- [ ] AC13: Failed validation preserves previously valid output.
- [ ] AC14: Phase 1 and Phase 2 automated tests pass.
- [ ] AC15: Real-data results and limitations are documented.

## 12. Definition of Done

Phase 2 is complete when all mandatory acceptance criteria are verified using real StatsBomb data.

Report actual results only.

If required information is unavailable, mark the affected metric or criterion as BLOCKED and explain why.

Do not implement Phase 3.