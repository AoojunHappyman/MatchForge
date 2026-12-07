# Gold data dictionary and football conventions

Specification: [phase2.md](phase2.md). Explicit contracts live in
`pitchiq.analytics.contracts`. No Silver schema or package rename was required.
Storage is Snappy Parquet. IDs retain Silver types; counts are bigint, continuous
values double, flags boolean and match_date date. Values are not rounded in storage.

## Clock and participation

Lineup from_time/to_time are nominal match MM:SS: subtract 0, 45, 90 or 105 minutes
for periods 1–4. Event timestamps are period-relative HH:MM:SS.sss. Use the latest
observed Half End for each period, including stoppage time. Sum disjoint seconds
across periods; exclude breaks and shootouts. These minutes intentionally differ
from conventional capped 90/120-minute statistics.

Split intervals by period and clip to observed ends and earliest terminal
substitution or red/second-yellow card. Respect terminal lineup endpoints as well.
Temporarily off-pitch gaps recorded in intervals remain gaps. Resolve overlaps into
disjoint segments: latest interval start wins, then longest endpoint and lowest
position ID/interval hash. Count each segment once. This prevents stale open
intervals from extending beyond substitution. Documented zero-duration participation
is retained with null per-90 metrics; empty positions arrays are unused substitutes.

Invalid/reversed intervals are quarantined and excluded, never flipped or assigned
invented durations. Missing period ends block publication. Card details are read
natively from Silver original_record. Match position uses the longest retained
interval; tournament position uses cumulative segment duration, not votes over
match positions. Lineup boundaries have second precision; event half-end clocks
retain fractional seconds.

## Definitions and nulls

Verified against the [StatsBomb Open Data specification v1.1](https://raw.githubusercontent.com/statsbomb/open-data/master/doc/StatsBomb%20Open%20Data%20Specification%20v1.1.pdf),
general event attributes and Shot/Half End/Own Goal Against definitions. Actual source
outcome spelling is Saved to Post. Saved Off Target is a distinct outcome. Period 5
is used only for shootout results; extra-time and ordinary penalties remain included.
Own Goal For mirrors are not counted twice. No league points or standings are generated.

An unknown relevant xG/xA component makes its aggregate null. No relevant attempts
means a true zero. Tournament ratios and per-90/per-match values are recomputed from
total numerators/denominators, never averaged from match ratios. Zero denominators
yield null. Keys are required; other fields permit null for unavailable source
information or undefined ratios.

Dimension fields come from Silver matches/teams/players. Home/away orientation
determines team and opponent. Each match table references Silver matches and teams;
player match rows also reference Silver lineups. Tournament tables reference their
match-level Gold source and Silver competition/season, team and player entities.

## player_match_stats

Primary key: `match_id, team_id, player_id`.

| Column | Spark type | Required | Meaning / derivation |
|---|---|---|---|
| competition_id | int | No | competition id from validated Silver dimensions. |
| season_id | int | No | season id from validated Silver dimensions. |
| match_id | bigint | Yes | match id from validated Silver dimensions. |
| match_date | date | No | match date from validated Silver dimensions. |
| team_id | int | Yes | team id from validated Silver dimensions. |
| opponent_team_id | int | No | opponent team id from validated Silver dimensions. |
| is_home | boolean | No | is home from validated Silver dimensions. |
| player_id | bigint | Yes | player id from validated Silver dimensions. |
| player_name | string | No | player name from validated Silver dimensions. |
| position_name | string | No | Position of longest retained interval after overlap resolution; stable ID tie-break. |
| is_starter | boolean | No | Valid Starting XI interval at 00:00 in period 1. |
| minutes_played | double | No | Union of validated, departure-capped position segments / 60, including observed stoppage time. |
| goals | bigint | No | Shot outcome Goal in periods 1–4; excludes own goals and shootout kicks. |
| assists | bigint | No | Distinct non-shootout passes explicitly flagged as goal assists. |
| own_goals | bigint | No | Own Goal Against events for the responsible player/team; excludes mirrored Own Goal For. |
| shots | bigint | No | Count of shot events in periods 1–4. |
| shots_on_target | bigint | No | Shot outcomes Goal, Saved, Saved to Post; excludes Saved Off Target. |
| passes_attempted | bigint | No | Count of non-shootout pass events. |
| passes_completed | bigint | No | Count of non-shootout passes classified completed. |
| key_passes | bigint | No | Distinct shot-assist passes excluding goal assists. |
| chances_created | bigint | No | Distinct passes with shot-assist OR goal-assist; dual flags count once. |
| xg | double | No | Strict sum of source shot xG; null if any relevant xG is missing, zero if no shots. |
| xa | double | No | Strict sum of linked later-shot xG for the same match/team; at most one pass per shot. Missing flagged link/xG gives null. |
| pass_completion_pct | double | No | 100 × total completed / total attempted; null at zero attempts. |
| goals_per90 | double | No | goals × 90 / minutes_played; null at zero minutes. |
| assists_per90 | double | No | assists × 90 / minutes_played; null at zero minutes. |
| xg_per90 | double | No | xg × 90 / minutes_played; null at zero minutes. |
| xa_per90 | double | No | xa × 90 / minutes_played; null at zero minutes. |
| shots_per90 | double | No | shots × 90 / minutes_played; null at zero minutes. |
| chances_created_per90 | double | No | chances_created × 90 / minutes_played; null at zero minutes. |

## team_match_stats

Primary key: `match_id, team_id`.

| Column | Spark type | Required | Meaning / derivation |
|---|---|---|---|
| competition_id | int | No | competition id from validated Silver dimensions. |
| season_id | int | No | season id from validated Silver dimensions. |
| match_id | bigint | Yes | match id from validated Silver dimensions. |
| match_date | date | No | match date from validated Silver dimensions. |
| team_id | int | Yes | team id from validated Silver dimensions. |
| opponent_team_id | int | No | opponent team id from validated Silver dimensions. |
| is_home | boolean | No | is home from validated Silver dimensions. |
| team_name | string | No | team name from validated Silver dimensions. |
| goals_for | bigint | No | Authoritative home/away score, reconciled with shot goals plus opponent own goals. |
| goals_against | bigint | No | Authoritative opponent score. |
| goal_difference | bigint | No | goals_for − goals_against. |
| own_goals | bigint | No | Own Goal Against events for the responsible player/team; excludes mirrored Own Goal For. |
| shots | bigint | No | Count of shot events in periods 1–4. |
| shots_on_target | bigint | No | Shot outcomes Goal, Saved, Saved to Post; excludes Saved Off Target. |
| passes_attempted | bigint | No | Count of non-shootout pass events. |
| passes_completed | bigint | No | Count of non-shootout passes classified completed. |
| key_passes | bigint | No | Distinct shot-assist passes excluding goal assists. |
| chances_created | bigint | No | Distinct passes with shot-assist OR goal-assist; dual flags count once. |
| xg | double | No | Strict sum of source shot xG; null if any relevant xG is missing, zero if no shots. |
| xga | double | No | Opponent xG; missing values remain unknown. |
| xg_difference | double | No | xg − xga. |
| pass_completion_pct | double | No | 100 × total completed / total attempted; null at zero attempts. |
| clean_sheet | boolean | No | goals_against = 0; null for unknown scores. |
| regulation_result | string | No | W/D/L using period 1–2 shot goals plus opponent own goals, with complete score reconciliation. |
| match_result | string | No | W/D/L after normal/extra time, resolved to W/L by a completed shootout where applicable. |
| shootout_result | string | No | Independent W/L from period-5 shot goals; null without shootout. Unresolved shootouts block publication. |

## player_tournament_stats

Primary key: `competition_id, season_id, team_id, player_id`.

| Column | Spark type | Required | Meaning / derivation |
|---|---|---|---|
| competition_id | int | Yes | competition id from validated Silver dimensions. |
| season_id | int | Yes | season id from validated Silver dimensions. |
| team_id | int | Yes | team id from validated Silver dimensions. |
| team_name | string | No | team name from validated Silver dimensions. |
| player_id | bigint | Yes | player id from validated Silver dimensions. |
| player_name | string | No | player name from validated Silver dimensions. |
| primary_position | string | No | Position with largest cumulative disjoint segment duration; stable ID tie-break. |
| appearances | bigint | No | Count of participating matches; unused substitutes excluded, documented zero-duration entrants retained. |
| starts | bigint | No | Sum of is_starter. |
| minutes_played | double | No | Union of validated, departure-capped position segments / 60, including observed stoppage time. |
| goals | bigint | No | Shot outcome Goal in periods 1–4; excludes own goals and shootout kicks. |
| assists | bigint | No | Distinct non-shootout passes explicitly flagged as goal assists. |
| own_goals | bigint | No | Own Goal Against events for the responsible player/team; excludes mirrored Own Goal For. |
| shots | bigint | No | Count of shot events in periods 1–4. |
| shots_on_target | bigint | No | Shot outcomes Goal, Saved, Saved to Post; excludes Saved Off Target. |
| passes_attempted | bigint | No | Count of non-shootout pass events. |
| passes_completed | bigint | No | Count of non-shootout passes classified completed. |
| key_passes | bigint | No | Distinct shot-assist passes excluding goal assists. |
| chances_created | bigint | No | Distinct passes with shot-assist OR goal-assist; dual flags count once. |
| xg | double | No | Strict sum of source shot xG; null if any relevant xG is missing, zero if no shots. |
| xa | double | No | Strict sum of linked later-shot xG for the same match/team; at most one pass per shot. Missing flagged link/xG gives null. |
| pass_completion_pct | double | No | 100 × total completed / total attempted; null at zero attempts. |
| goals_per90 | double | No | goals × 90 / minutes_played; null at zero minutes. |
| assists_per90 | double | No | assists × 90 / minutes_played; null at zero minutes. |
| xg_per90 | double | No | xg × 90 / minutes_played; null at zero minutes. |
| xa_per90 | double | No | xa × 90 / minutes_played; null at zero minutes. |
| shots_per90 | double | No | shots × 90 / minutes_played; null at zero minutes. |
| chances_created_per90 | double | No | chances_created × 90 / minutes_played; null at zero minutes. |

## team_tournament_stats

Primary key: `competition_id, season_id, team_id`.

| Column | Spark type | Required | Meaning / derivation |
|---|---|---|---|
| competition_id | int | Yes | competition id from validated Silver dimensions. |
| season_id | int | Yes | season id from validated Silver dimensions. |
| team_id | int | Yes | team id from validated Silver dimensions. |
| team_name | string | No | team name from validated Silver dimensions. |
| matches_played | bigint | No | Count of team match rows. |
| wins | bigint | No | Normal/extra-time goals_for > goals_against; excludes shootout wins. |
| draws | bigint | No | Normal/extra-time goals_for = goals_against, including shootout-decided matches. |
| losses | bigint | No | Normal/extra-time goals_for < goals_against. |
| shootout_wins | bigint | No | Count of shootout_result=W. |
| shootout_losses | bigint | No | Count of shootout_result=L. |
| clean_sheets | bigint | No | Sum of clean_sheet. |
| goals_for | bigint | No | Authoritative home/away score, reconciled with shot goals plus opponent own goals. |
| goals_against | bigint | No | Authoritative opponent score. |
| goal_difference | bigint | No | goals_for − goals_against. |
| own_goals | bigint | No | Own Goal Against events for the responsible player/team; excludes mirrored Own Goal For. |
| shots | bigint | No | Count of shot events in periods 1–4. |
| shots_on_target | bigint | No | Shot outcomes Goal, Saved, Saved to Post; excludes Saved Off Target. |
| passes_attempted | bigint | No | Count of non-shootout pass events. |
| passes_completed | bigint | No | Count of non-shootout passes classified completed. |
| key_passes | bigint | No | Distinct shot-assist passes excluding goal assists. |
| chances_created | bigint | No | Distinct passes with shot-assist OR goal-assist; dual flags count once. |
| xg | double | No | Strict sum of source shot xG; null if any relevant xG is missing, zero if no shots. |
| xga | double | No | Opponent xG; missing values remain unknown. |
| xg_difference | double | No | xg − xga. |
| pass_completion_pct | double | No | 100 × total completed / total attempted; null at zero attempts. |
| goals_per_match | double | No | Total goals_for / matches_played. |
| xg_per_match | double | No | Total xg / matches_played. |
| xga_per_match | double | No | Total xga / matches_played. |
